class NginxConfigurationService:
    """
    Generates Nginx reverse proxy configurations.
    Since DeployHub orchestrates deployments via a Jenkins Pipeline running natively
    on the target EC2 Deployment Server, this service generates the shell script block 
    that Jenkins will execute to configure Nginx.
    """

    @staticmethod
    def generate_pipeline_shell_command(app_slug: str, container_port: int, server_domain_or_ip: str = "localhost") -> str:
        """
        Generates the shell commands to inject an Nginx server block for the deployed application.
        """
        # The configuration routes traffic from /app_slug to the locally bound container_port.
        nginx_conf = f"""
location /{app_slug}/ {{
    proxy_pass http://localhost:{container_port}/;
    proxy_set_header Host \\$host;
    proxy_set_header X-Real-IP \\$remote_addr;
    proxy_set_header X-Forwarded-For \\$proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto \\$scheme;
}}
"""
        # We use a sub-shell and tee to write the file, followed by a reload
        command = f"""
sudo tee /etc/nginx/conf.d/{app_slug}.conf << 'EOF'
server {{
    listen 80;
    server_name _;
{nginx_conf}
}}
EOF
sudo systemctl reload nginx
"""
        return command.strip()
