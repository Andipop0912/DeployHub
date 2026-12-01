#!/bin/bash
# DeployHub EC2 Bootstrap Script
# This script is passed as UserData or run via SSM Run Command to provision the server.
# It is designed to be idempotent.

BOOTSTRAP_VERSION=1.1

set -e
set -x

# 1. Detect Package Manager / OS Type
if command -v yum &> /dev/null; then
    IS_YUM=true
else
    IS_YUM=false
fi

# 1. System Updates
echo "Starting system update..."
if [ "$IS_YUM" = true ]; then
    sudo yum update -y
else
    sudo apt-get update -y
fi

# 2. Install Git, Python, unzip, curl, jq
echo "Installing prerequisites..."
if [ "$IS_YUM" = true ]; then
    sudo yum install -y git python3 unzip curl jq
else
    sudo apt-get install -y git python3 unzip curl jq
fi

# 3. Install Docker
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    if [ "$IS_YUM" = true ]; then
        sudo yum install -y docker
    else
        sudo apt-get install -y docker.io
    fi
else
    echo "Docker is already installed."
fi

# Enable and start Docker service
sudo systemctl enable docker
sudo systemctl start docker

# Add ec2-user/ubuntu/root to docker group safely
if id "ec2-user" &>/dev/null; then
    sudo usermod -aG docker ec2-user
fi
if id "ubuntu" &>/dev/null; then
    sudo usermod -aG docker ubuntu
fi

# Verify Docker installation
docker --version

# 4. Install Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "Installing Docker Compose..."
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
else
    echo "Docker Compose is already installed."
fi

# 5. Install Nginx
if ! command -v nginx &> /dev/null; then
    echo "Installing Nginx..."
    if [ "$IS_YUM" = true ]; then
        sudo yum install -y nginx
    else
        sudo apt-get install -y nginx
    fi
else
    echo "Nginx is already installed."
fi

# Enable and start Nginx service
sudo systemctl enable nginx
sudo systemctl start nginx

# 6. Install Java 21 and Jenkins LTS
echo "Installing Java 21 and Jenkins..."
if [ "$IS_YUM" = true ]; then
    # Amazon Linux / RedHat
    sudo yum install -y java-21-amazon-corretto-headless
    sudo wget -O /etc/yum.repos.d/jenkins.repo https://pkg.jenkins.io/redhat-stable/jenkins.repo
    sudo rpm --import https://pkg.jenkins.io/redhat-stable/jenkins.io-2026.key
    sudo yum upgrade -y
    sudo yum install -y jenkins
else
    # Ubuntu/Debian
    sudo apt-get update -y
    sudo apt-get install -y openjdk-21-jdk fontconfig
    sudo wget -O /usr/share/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
    sudo chmod 644 /usr/share/keyrings/jenkins-keyring.asc
    echo "deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
    sudo apt-get update -y
    sudo apt-get install -y jenkins
fi

# 7. Configure Jenkins Groovy Init Script
# Disables setup wizard, configures credentials, disables controller executors, and creates an inbound agent
echo "Configuring Jenkins Init Script..."
sudo mkdir -p /var/lib/jenkins/init.groovy.d

cat << 'EOF' | sudo tee /var/lib/jenkins/init.groovy.d/setup_deployhub.groovy
import jenkins.model.*
import jenkins.install.*
import hudson.model.*
import hudson.security.*

def instance = Jenkins.get()

// Disable setup wizard idempotently
if (instance.getInstallState() != InstallState.INITIAL_SETUP_COMPLETED) {
    System.setProperty("jenkins.install.runSetupWizard", "false")
    instance.setInstallState(InstallState.INITIAL_SETUP_COMPLETED)
}

// Configure Security Realm idempotently
def realm = instance.getSecurityRealm()
if (!(realm instanceof HudsonPrivateSecurityRealm)) {
    realm = new HudsonPrivateSecurityRealm(false, false, null)
    instance.setSecurityRealm(realm)
}

// Create service account user if not exists
def user = User.getById("deployhub_service_account", false)
if (user == null) {
    realm.createAccount("deployhub_service_account", "DEPLOYHUB_JENKINS_PASSWORD_PLACEHOLDER")
}

// Configure Authorization Strategy idempotently
def strategy = instance.getAuthorizationStrategy()
if (!(strategy instanceof FullControlOnceLoggedInAuthorizationStrategy)) {
    strategy = new FullControlOnceLoggedInAuthorizationStrategy()
    strategy.setAllowAnonymousRead(false)
    instance.setAuthorizationStrategy(strategy)
}

// Set built-in node executors to 0 idempotently
if (instance.getNumExecutors() != 0) {
    instance.setNumExecutors(0)
}

instance.save()
EOF

# Inject the password securely
# The payload builder replaces DEPLOYHUB_JENKINS_PASSWORD inside the script text
sudo sed -i "s/DEPLOYHUB_JENKINS_PASSWORD_PLACEHOLDER/${DEPLOYHUB_JENKINS_PASSWORD}/g" /var/lib/jenkins/init.groovy.d/setup_deployhub.groovy
sudo chown -R jenkins:jenkins /var/lib/jenkins/init.groovy.d/

# Enable and start Jenkins
sudo systemctl enable jenkins
sudo systemctl start jenkins

# 8. Configure Nginx permissions for Jenkins Pipeline Deployments
echo "Configuring Jenkins Nginx permissions..."
sudo mkdir -p /etc/nginx/conf.d
sudo bash -c 'cat << "SUDOERS" > /etc/sudoers.d/jenkins_nginx
jenkins ALL=(ALL) NOPASSWD: /bin/systemctl reload nginx, /usr/bin/tee /etc/nginx/conf.d/*
SUDOERS'
sudo chmod 440 /etc/sudoers.d/jenkins_nginx

# 9. Prepare DeployHub Agent Directories
echo "Preparing DeployHub directories..."
sudo mkdir -p /opt/deployhub/agent
sudo mkdir -p /opt/deployhub/apps
sudo mkdir -p /opt/deployhub/jenkins
sudo mkdir -p /var/log/deployhub

sudo chown -R ec2-user:ec2-user /opt/deployhub || sudo chown -R ubuntu:ubuntu /opt/deployhub || true
sudo chown -R ec2-user:ec2-user /var/log/deployhub || sudo chown -R ubuntu:ubuntu /var/log/deployhub || true
sudo chmod -R 777 /opt/deployhub

# 10. Jenkins Agent Systemd Service & Script
echo "Creating Jenkins Agent script and systemd service..."

cat << 'EOF' | sudo tee /opt/deployhub/agent/start-jenkins-agent.sh
#!/bin/bash
set -e
echo "Waiting for Jenkins master to become reachable..."
until curl -s -f http://localhost:8080/login > /dev/null; do
    sleep 5
done

echo "Jenkins master is online. Fetching agent.jar..."
sudo wget -q http://localhost:8080/jnlpJars/agent.jar -O /opt/deployhub/jenkins/agent.jar || echo "Already exists or download failed"

JENKINS_PASSWORD="DEPLOYHUB_JENKINS_PASSWORD_PLACEHOLDER"
SECRET=""
while [ -z "$SECRET" ]; do
    SECRET=$(curl -u "deployhub_service_account:${JENKINS_PASSWORD}" -s http://localhost:8080/computer/deployhub-agent/slave-agent.jnlp | grep -o '[a-f0-9]\{64\}' | head -n 1 || true)
    if [ -z "$SECRET" ]; then
        echo "Waiting for inbound agent secret from Jenkins API..."
        sleep 5
    fi
done

echo "Starting Jenkins Agent..."
exec java -jar /opt/deployhub/jenkins/agent.jar -jnlpUrl http://localhost:8080/computer/deployhub-agent/jenkins-agent.jnlp -secret "$SECRET" -workDir "/opt/deployhub/jenkins"
EOF

sudo sed -i "s/DEPLOYHUB_JENKINS_PASSWORD_PLACEHOLDER/${DEPLOYHUB_JENKINS_PASSWORD}/g" /opt/deployhub/agent/start-jenkins-agent.sh
sudo chmod +x /opt/deployhub/agent/start-jenkins-agent.sh

cat << 'EOF' | sudo tee /etc/systemd/system/jenkins-agent.service
[Unit]
Description=Jenkins Inbound Agent
After=jenkins.service
Wants=jenkins.service

[Service]
Type=simple
User=root
ExecStart=/bin/bash /opt/deployhub/agent/start-jenkins-agent.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable jenkins-agent
sudo systemctl start jenkins-agent

# 11. DeployHub Agent Script & Systemd Service
echo "Creating DeployHub Agent script and systemd service..."

cat << 'EOF' | sudo tee /opt/deployhub/agent/deployhub_agent.py
import os
import time
import json
import urllib.request
import urllib.error
import subprocess

SERVER_ID = "DEPLOYHUB_SERVER_ID_PLACEHOLDER"
BACKEND_URL = "DEPLOYHUB_BACKEND_URL_PLACEHOLDER"

def get_cpu_usage():
    try:
        with open("/proc/stat", "r") as f:
            line = f.readline()
        parts = line.split()
        user, nice, system, idle = map(int, parts[1:5])
        total1 = user + nice + system + idle
        idle1 = idle
        
        time.sleep(1)
        
        with open("/proc/stat", "r") as f:
            line = f.readline()
        parts = line.split()
        user, nice, system, idle = map(int, parts[1:5])
        total2 = user + nice + system + idle
        idle2 = idle
        
        total_diff = total2 - total1
        idle_diff = idle2 - idle1
        
        if total_diff == 0:
            return 0.0
        return round(100.0 * (total_diff - idle_diff) / total_diff, 2)
    except Exception:
        return 0.0

def get_memory_usage():
    try:
        with open("/proc/meminfo", "r") as f:
            lines = f.readlines()
        meminfo = {}
        for line in lines:
            parts = line.split(":")
            if len(parts) == 2:
                meminfo[parts[0].strip()] = int(parts[1].split()[0])
        total = meminfo.get("MemTotal", 0)
        free = meminfo.get("MemFree", 0)
        cached = meminfo.get("Cached", 0)
        buffers = meminfo.get("Buffers", 0)
        used = total - free - cached - buffers
        if total == 0:
            return 0.0
        return round(100.0 * used / total, 2)
    except Exception:
        return 0.0

def get_disk_usage():
    try:
        stat = os.statvfs('/')
        total = stat.f_blocks * stat.f_frsize
        free = stat.f_bfree * stat.f_frsize
        used = total - free
        if total == 0:
            return 0.0
        return round(100.0 * used / total, 2)
    except Exception:
        return 0.0

def is_service_active(service_name):
    try:
        res = subprocess.run(["systemctl", "is-active", service_name], capture_output=True, text=True)
        return "active" if res.stdout.strip() == "active" else "inactive"
    except Exception:
        return "inactive"

def main():
    print(f"DeployHub Agent started for Server ID {SERVER_ID} connecting to {BACKEND_URL}")
    url = f"{BACKEND_URL}/deployment-servers/{SERVER_ID}/agent/heartbeat"
    
    while True:
        payload = {
            "cpu_usage_percent": get_cpu_usage(),
            "memory_usage_percent": get_memory_usage(),
            "disk_usage_percent": get_disk_usage(),
            "docker_service_status": is_service_active("docker"),
            "nginx_service_status": is_service_active("nginx"),
            "jenkins_service_status": is_service_active("jenkins")
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = json.loads(response.read().decode("utf-8"))
                print(f"Heartbeat sent. Server status: {res_body.get('server_status')}")
        except Exception as e:
            print(f"Failed to send heartbeat: {e}")
            
        time.sleep(15)

if __name__ == "__main__":
    main()
EOF

# Placeholders will be replaced by SSM executor before run
sudo sed -i "s|DEPLOYHUB_SERVER_ID_PLACEHOLDER|${DEPLOYHUB_SERVER_ID}|g" /opt/deployhub/agent/deployhub_agent.py
sudo sed -i "s|DEPLOYHUB_BACKEND_URL_PLACEHOLDER|${DEPLOYHUB_BACKEND_URL}|g" /opt/deployhub/agent/deployhub_agent.py

cat << 'EOF' | sudo tee /etc/systemd/system/deployhub-agent.service
[Unit]
Description=DeployHub Agent
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/python3 /opt/deployhub/agent/deployhub_agent.py
Restart=always
RestartSec=15

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable deployhub-agent
sudo systemctl start deployhub-agent

echo "Bootstrap complete!"
