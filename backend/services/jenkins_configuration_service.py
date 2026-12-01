import logging
import time
from sqlalchemy.orm import Session
from app.models.deployment_server import DeploymentServer
from services.jenkins_client import JenkinsClient
from services.credential_encryption_service import CredentialEncryptionService

logger = logging.getLogger(__name__)

class JenkinsConfigurationService:
    """
    Orchestrates the verification and setup of a Jenkins instance on a newly provisioned Deployment Server.
    """
    
    @staticmethod
    def verify_and_configure_jenkins(db: Session, server: DeploymentServer, temp_password: str) -> bool:
        """
        Connects to the newly provisioned Jenkins, fetches its version, generates a permanent API Token,
        and securely stores it in the database.
        Returns True if successful, False otherwise.
        """
        # Jenkins URL is typically http://<public_ip>:8080
        if not server.public_ip:
            logger.error(f"Cannot configure Jenkins for server {server.id}: No public IP.")
            return False
            
        jenkins_url = f"http://{server.public_ip}:8080"
        jenkins_username = "deployhub_service_account"
        
        # Phase 1: Wait until Jenkins is reachable (unauthenticated check)
        # We do not immediately authenticate or instantiate the client with credentials before reachability is confirmed.
        reachable_client = JenkinsClient(url=jenkins_url)
        logger.info(f"Waiting for Jenkins to become reachable on {jenkins_url} (unauthenticated)...")
        
        max_retries = 30
        retry_delay = 10
        is_reachable = False
        
        for i in range(max_retries):
            if reachable_client.is_reachable():
                is_reachable = True
                break
            time.sleep(retry_delay)
            
        if not is_reachable:
            logger.error(f"Jenkins failed to become reachable at {jenkins_url} after {max_retries * retry_delay} seconds.")
            server.jenkins_status = "OFFLINE"
            db.commit()
            return False
            
        logger.info(f"Jenkins is reachable. Initializing authenticated client and waiting for service account/initialization to be active...")
        
        # Phase 2: Authenticate with Jenkins & Retrieve system info
        # Now that Jenkins is reachable, we instantiate the client with temporary credentials
        client = JenkinsClient(url=jenkins_url, username=jenkins_username, api_token=temp_password)
        
        max_auth_retries = 12  # up to 2 minutes
        is_authenticated = False
        version = None
        
        for i in range(max_auth_retries):
            info = client.get_system_info()
            if info.get("reachable"):
                is_authenticated = True
                version = info.get("version")
                break
            time.sleep(retry_delay)
            
        if not is_authenticated:
            logger.error(f"Jenkins was reachable, but authentication failed or timed out at {jenkins_url}.")
            server.jenkins_status = "AUTHENTICATION_FAILED"
            db.commit()
            return False
            
        logger.info(f"Jenkins is reachable and authenticated. Version: {version}. Generating API token...")
        
        try:
            # Generate the permanent API token using the temporary password
            new_api_token = client.generate_api_token("DeployHub Integration Token")
            
            # Encrypt the token
            encrypted_token = CredentialEncryptionService.encrypt(new_api_token)
            
            # Persist to database
            server.jenkins_url = jenkins_url
            server.jenkins_version = version
            server.jenkins_username = jenkins_username
            server.jenkins_api_token = encrypted_token
            server.jenkins_status = "ONLINE"
            
            from datetime import datetime, timezone
            server.last_jenkins_check = datetime.now(timezone.utc)
            
            db.commit()
            logger.info(f"Jenkins successfully configured and authenticated for server {server.id}.")
            return True
            
        except Exception as e:
            logger.error(f"Failed to configure Jenkins API token for server {server.id}: {e}")
            server.jenkins_status = "CONFIG_FAILED"
            db.commit()
            return False
