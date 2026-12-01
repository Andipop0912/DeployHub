from app.models.deployment import Deployment
from app.models.application import Application
from app.models.deployment_server import DeploymentServer
from app.models.deployment_history import DeploymentHistory
from app.models.application_health import ApplicationHealth

class DashboardService:
    @staticmethod
    def get_overview(db, user_id):
        total_apps = db.query(Application).filter_by(owner_id=user_id).count()
        total_servers = db.query(DeploymentServer).join(DeploymentServer.cloud_account).filter_by(owner_id=user_id).count()
        total_deployments = db.query(DeploymentHistory).join(DeploymentHistory.application).filter_by(owner_id=user_id).count()
        
        successful_deployments = db.query(DeploymentHistory).join(DeploymentHistory.application).filter(
            Application.owner_id == user_id, 
            DeploymentHistory.status == "SUCCESS"
        ).count()
        
        failed_deployments = db.query(DeploymentHistory).join(DeploymentHistory.application).filter(
            Application.owner_id == user_id, 
            DeploymentHistory.status == "FAILED"
        ).count()
        
        return {
            "applications": total_apps,
            "servers": total_servers,
            "deployments_total": total_deployments,
            "deployments_successful": successful_deployments,
            "deployments_failed": failed_deployments,
            "success_rate": round((successful_deployments / max(total_deployments, 1)) * 100, 2)
        }
