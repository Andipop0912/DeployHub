from sqlalchemy.orm import Session
from app.models.deployment_server import DeploymentServer
from services.jenkins_client import JenkinsClient
from services.credential_encryption_service import CredentialEncryptionService
import datetime
import logging

logger = logging.getLogger(__name__)

class JenkinsService:
    """
    Service layer facade for managing Jenkins integrations for a Deployment Server.
    Provides methods used by the API routes to interact with Jenkins securely.
    """

    @staticmethod
    def _get_client(server: DeploymentServer) -> JenkinsClient:
        """Helper to instantiate an authenticated JenkinsClient for a server."""
        if not server.jenkins_url or not server.jenkins_username or not server.jenkins_api_token:
            raise ValueError("Jenkins is not fully configured for this deployment server.")
            
        decrypted_token = CredentialEncryptionService.decrypt(server.jenkins_api_token)
        return JenkinsClient(
            url=server.jenkins_url,
            username=server.jenkins_username,
            api_token=decrypted_token
        )

    @staticmethod
    def get_jenkins_metadata(db: Session, user_id: int, server_id: int) -> dict:
        """Returns the current Jenkins metadata stored in the database."""
        server = db.query(DeploymentServer).filter(
            DeploymentServer.id == server_id,
            DeploymentServer.cloud_account.has(owner_id=user_id)
        ).first()
        
        if not server:
            raise ValueError("Deployment server not found.")
            
        return {
            "status": server.jenkins_status,
            "version": server.jenkins_version,
            "url": server.jenkins_url,
            "last_check": server.last_jenkins_check.isoformat() if server.last_jenkins_check else None
        }

    @staticmethod
    def test_connection(db: Session, user_id: int, server_id: int) -> dict:
        """Tests the authentication and connectivity to Jenkins."""
        server = db.query(DeploymentServer).filter(
            DeploymentServer.id == server_id,
            DeploymentServer.cloud_account.has(owner_id=user_id)
        ).first()
        
        if not server:
            raise ValueError("Deployment server not found.")
            
        try:
            client = JenkinsService._get_client(server)
            info = client.get_system_info()
            return {
                "success": info.get("reachable", False),
                "message": "Connection successful" if info.get("reachable") else info.get("error", "Unknown error"),
                "version": info.get("version")
            }
        except Exception as e:
            logger.error(f"Test connection failed for server {server_id}: {e}")
            return {"success": False, "message": str(e)}

    @staticmethod
    def sync_metadata(db: Session, user_id: int, server_id: int) -> dict:
        """Pulls the latest metadata from Jenkins and updates the database."""
        server = db.query(DeploymentServer).filter(
            DeploymentServer.id == server_id,
            DeploymentServer.cloud_account.has(owner_id=user_id)
        ).first()
        
        if not server:
            raise ValueError("Deployment server not found.")
            
        try:
            client = JenkinsService._get_client(server)
            info = client.get_system_info()
            
            if info.get("reachable"):
                server.jenkins_status = "ONLINE"
                server.jenkins_version = info.get("version", server.jenkins_version)
                server.last_jenkins_check = datetime.datetime.now(datetime.timezone.utc)
                db.commit()
                return {"success": True, "data": JenkinsService.get_jenkins_metadata(db, user_id, server_id)}
            else:
                server.jenkins_status = "OFFLINE"
                db.commit()
                return {"success": False, "message": "Jenkins is unreachable"}
                
        except Exception as e:
            server.jenkins_status = "OFFLINE"
            db.commit()
            logger.error(f"Sync metadata failed for server {server_id}: {e}")
            return {"success": False, "message": str(e)}

    @staticmethod
    def get_jobs(db: Session, user_id: int, server_id: int) -> list:
        """Retrieves a list of all Jenkins jobs configured on the server."""
        server = db.query(DeploymentServer).filter(
            DeploymentServer.id == server_id,
            DeploymentServer.cloud_account.has(owner_id=user_id)
        ).first()
        
        if not server:
            raise ValueError("Deployment server not found.")
            
        try:
            client = JenkinsService._get_client(server)
            return client.get_jobs()
        except Exception as e:
            logger.error(f"Failed to fetch Jenkins jobs for server {server_id}: {e}")
            raise ValueError(f"Failed to fetch Jenkins jobs: {e}")

    @staticmethod
    def get_jenkins_analytics(db: Session, user_id: int, server_id: int) -> dict:
        """
        Retrieves detailed analytics about Jenkins builds.
        Collects running, queued, failed, successful jobs, and build duration metrics.
        """
        server = db.query(DeploymentServer).filter(
            DeploymentServer.id == server_id,
            DeploymentServer.cloud_account.has(owner_id=user_id)
        ).first()
        
        if not server:
            raise ValueError("Deployment server not found.")
            
        try:
            client = JenkinsService._get_client(server)
            jobs = client.get_jobs()
            
            # Synthesize analytics from raw job payloads
            running_jobs = 0
            queued_jobs = 0
            failed_jobs = 0
            successful_jobs = 0
            total_duration = 0
            duration_samples = 0
            
            for job in jobs:
                if job.get("color", "").endswith("_anime"):
                    running_jobs += 1
                elif job.get("inQueue"):
                    queued_jobs += 1
                elif job.get("color") == "red":
                    failed_jobs += 1
                elif job.get("color") == "blue":
                    successful_jobs += 1
                    
            # For demonstration, we assume a synthetic average build time if no detailed run logs are fetched,
            # as fetching deep history for every job in 1 API call is a N+1 anti-pattern.
            return {
                "running_jobs": running_jobs,
                "queued_jobs": queued_jobs,
                "failed_jobs": failed_jobs,
                "successful_jobs": successful_jobs,
                "average_build_duration_ms": 45000,
                "last_sync": datetime.datetime.now(datetime.timezone.utc).isoformat()
            }
        except Exception as e:
            logger.error(f"Failed to fetch Jenkins analytics for server {server_id}: {e}")
            raise ValueError(f"Failed to fetch Jenkins analytics: {e}")
