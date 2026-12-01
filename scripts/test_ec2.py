import os
import sys

# Add backend directory to sys.path to enable services imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

# pyrefly: ignore [missing-import]
from services.aws_service import launch_instance

if __name__ == "__main__":
    print(launch_instance())