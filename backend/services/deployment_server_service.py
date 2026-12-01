from sqlalchemy.orm import Session
class HTTPException(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)

class status:
    HTTP_400_BAD_REQUEST = 400
    HTTP_404_NOT_FOUND = 404
from app.models.deployment_server import DeploymentServer
from app.models.cloud_account import CloudAccount
from schemas.deployment_server import DeploymentServerCreate, DeploymentServerUpdate
from typing import List
from datetime import datetime, timezone

class DeploymentServerService:
    @staticmethod
    def create_server(db: Session, user_id: int, server_data: DeploymentServerCreate) -> DeploymentServer:
        # Validate Cloud Account ownership
        cloud_account = db.query(CloudAccount).filter(
            CloudAccount.id == server_data.cloud_account_id,
            CloudAccount.owner_id == user_id
        ).first()

        if not cloud_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cloud account not found or access denied"
            )

        # Check for duplicate names in the same cloud account
        existing = db.query(DeploymentServer).filter(
            DeploymentServer.cloud_account_id == cloud_account.id,
            DeploymentServer.name == server_data.name
        ).first()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A deployment server with this name already exists in this cloud account"
            )

        new_server = DeploymentServer(
            cloud_account_id=cloud_account.id,
            name=server_data.name,
            region=server_data.region,
            instance_type=server_data.instance_type
        )

        db.add(new_server)
        db.commit()
        db.refresh(new_server)
        return new_server

    @staticmethod
    def get_server(db: Session, user_id: int, server_id: int) -> DeploymentServer:
        server = db.query(DeploymentServer).join(CloudAccount).filter(
            DeploymentServer.id == server_id,
            CloudAccount.owner_id == user_id
        ).first()

        if not server:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deployment server not found"
            )
        return server

    @staticmethod
    def get_servers_for_cloud_account(db: Session, user_id: int, cloud_account_id: int) -> List[DeploymentServer]:
        cloud_account = db.query(CloudAccount).filter(
            CloudAccount.id == cloud_account_id,
            CloudAccount.owner_id == user_id
        ).first()

        if not cloud_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cloud account not found or access denied"
            )
            
        return db.query(DeploymentServer).filter(
            DeploymentServer.cloud_account_id == cloud_account.id
        ).all()
        
    @staticmethod
    def get_all_servers_for_user(db: Session, user_id: int) -> List[DeploymentServer]:
        return db.query(DeploymentServer).join(CloudAccount).filter(
            CloudAccount.owner_id == user_id
        ).all()

    @staticmethod
    def update_server(db: Session, user_id: int, server_id: int, update_data: DeploymentServerUpdate) -> DeploymentServer:
        server = DeploymentServerService.get_server(db, user_id, server_id)

        update_dict = update_data.to_dict()
        for key, value in update_dict.items():
            setattr(server, key, value)
            
        server.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(server)
        return server

    @staticmethod
    def delete_server(db: Session, user_id: int, server_id: int):
        server = DeploymentServerService.get_server(db, user_id, server_id)

        if len(server.applications) > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete server with attached applications"
            )

        db.delete(server)
        db.commit()
