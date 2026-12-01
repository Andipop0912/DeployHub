from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.deployment import Deployment
from app.models.application import Application

class PortAllocationService:
    """
    Manages the deterministic allocation of host ports for container deployments
    on a specific Deployment Server.
    Range: 8000-8999
    """
    
    MIN_PORT = 8000
    MAX_PORT = 8999

    @staticmethod
    def allocate_port(db: Session, deployment_server_id: int) -> int:
        """
        Finds the highest currently allocated port for active deployments
        on the given deployment server and returns the next available port.
        """
        
        # Query for the maximum container_port across all deployments tied to applications 
        # that are hosted on this specific deployment server.
        result = db.query(func.max(Deployment.container_port)).join(
            Application, Deployment.application_id == Application.id
        ).filter(
            Application.deployment_server_id == deployment_server_id,
            Deployment.status.in_(["SUCCESS", "RUNNING", "QUEUED", "BUILDING", "DEPLOYING"])
        ).scalar()
        
        if result is None:
            return PortAllocationService.MIN_PORT
            
        next_port = result + 1
        
        if next_port > PortAllocationService.MAX_PORT:
            raise ValueError(f"Port allocation exhausted on server {deployment_server_id}. Maximum capacity reached.")
            
        return next_port
