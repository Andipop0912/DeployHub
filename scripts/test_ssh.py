import os
import sys

# Add backend directory to sys.path to enable services imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from services.ssh_service import execute_command

HOST = "44.200.51.80"
USERNAME = "ubuntu"
KEY = r"C:\Users\Priyanka\OneDrive\Desktop\Keys\deployhub-key.pem"

commands = [
    "sudo apt update -y",
    "sudo apt install docker.io -y",
    "sudo systemctl enable docker",
    "sudo systemctl start docker",
    "docker --version"
]

if __name__ == "__main__":
    for cmd in commands:
        print("=" * 60)
        print("Running:", cmd)

        result = execute_command(
            host=HOST,
            username=USERNAME,
            key_path=KEY,
            command=cmd
        )

        print(result["output"])

        if result["error"]:
            print(result["error"])