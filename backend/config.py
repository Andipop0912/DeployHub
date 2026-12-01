import os
from dotenv import load_dotenv

# Resolve the directory of config.py and load .env file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(dotenv_path=os.path.join(BASE_DIR, ".env"))

class Config:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./deployhub.db")
    DEPLOYHUB_BACKEND_URL = os.getenv("DEPLOYHUB_BACKEND_URL", "http://127.0.0.1:5000")
    SECRET_KEY = os.getenv("SECRET_KEY", "GENERATE_A_LONG_RANDOM_SECRET_HERE")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # AWS Credentials
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

    # EC2 Instance Launch Configuration
    AMI_ID = os.getenv("AMI_ID", "ami-0f8a61b66d1accaee")
    KEY_PAIR = os.getenv("KEY_PAIR", "deployhub-key")
    SECURITY_GROUP_ID = os.getenv("SECURITY_GROUP_ID", "sg-05494585e1de36e63")
    SUBNET_ID = os.getenv("SUBNET_ID", "subnet-07d08a12601c479c4")
    AWS_EC2_INSTANCE_PROFILE_NAME = os.getenv("AWS_EC2_INSTANCE_PROFILE_NAME", "DeployHub-EC2-Role")

    # SSH key configuration
    SSH_KEY_PATH = os.getenv("SSH_KEY_PATH", r"C:\Users\Priyanka\OneDrive\Desktop\Keys\deployhub-key.pem")

    # AWS Lambda Configuration
    AWS_LAMBDA_FUNCTION_NAME = os.getenv("AWS_LAMBDA_FUNCTION_NAME", "deployhub-executor")
    AWS_LAMBDA_INVOCATION_TYPE = os.getenv("AWS_LAMBDA_INVOCATION_TYPE", "RequestResponse")
    AWS_LAMBDA_TIMEOUT = int(os.getenv("AWS_LAMBDA_TIMEOUT", "30"))

    # Server Configuration
    PORT = int(os.getenv("PORT", 5000))
