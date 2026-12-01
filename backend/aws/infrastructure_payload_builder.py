import json
import base64
from sqlalchemy.orm import Session
from app.models.deployment_server import DeploymentServer
from config import Config

class InfrastructurePayloadBuilder:
    """
    Builder class responsible for serializing deployment server metadata into the
    frozen JSON payload contract required by the DeployHub V2 AWS Lambda executor 
    for infrastructure provisioning.
    """
    
    BOOTSTRAP_VERSION = "1.0"

    @staticmethod
    def build(db: Session, server: DeploymentServer, bootstrap_script: str, jenkins_setup_password: str = None) -> dict:
        """
        Structures the provisioning request into the payload format expected by the Lambda.
        """
        import datetime
        
        # Inject the setup password into the bootstrap script if provided
        if jenkins_setup_password:
            bootstrap_script = bootstrap_script.replace("${DEPLOYHUB_JENKINS_PASSWORD}", jenkins_setup_password)
            
        # Base64 encode the bootstrap script to safely pass it as UserData
        encoded_user_data = base64.b64encode(bootstrap_script.encode('utf-8')).decode('utf-8')
        
        payload = {
            "task_type": "PROVISION_DEPLOYMENT_SERVER",
            "deployment_server_id": server.id,
            "cloud_account_id": server.cloud_account_id,
            "server_name": server.name,
            "bootstrap_version": InfrastructurePayloadBuilder.BOOTSTRAP_VERSION,
            "request_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "infrastructure": {
                "region": server.region,
                "instance_type": server.instance_type,
                "ami_id": server.ami_id,
                "security_group_id": server.security_group_id,
                "key_pair_name": server.key_pair_name,
                "subnet_id": Config.SUBNET_ID,
                "storage_size": server.storage_size,
                "iam_instance_profile": Config.AWS_EC2_INSTANCE_PROFILE_NAME,
                "user_data_b64": encoded_user_data
            }
        }
        
        return payload
