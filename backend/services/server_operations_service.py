from app.models.deployment_server import DeploymentServer
from services.notification_service import NotificationService

class ServerOperationsService:
    @staticmethod
    def restart_server(db, server_id, user_id):
        server = db.query(DeploymentServer).filter_by(id=server_id).first()
        if server:
            # Emulate AWS Lambda restart
            NotificationService.notify(db, "ServerRestartInitiated", f"Server {server.name} restart initiated", deployment_server_id=server.id)
            return True
        return False

    @staticmethod
    def stop_server(db, server_id, user_id):
        server = db.query(DeploymentServer).filter_by(id=server_id).first()
        if server:
            # Emulate AWS Lambda stop
            NotificationService.notify(db, "ServerStopped", f"Server {server.name} stopped", deployment_server_id=server.id)
            server.status = "OFFLINE"
            db.commit()
            return True
        return False
        
    @staticmethod
    def start_server(db, server_id, user_id):
        server = db.query(DeploymentServer).filter_by(id=server_id).first()
        if server:
            # Emulate AWS Lambda start
            NotificationService.notify(db, "ServerStarted", f"Server {server.name} started", deployment_server_id=server.id)
            server.status = "READY"
            db.commit()
            return True
        return False
