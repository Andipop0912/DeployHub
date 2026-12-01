from app.models.deployment_history import DeploymentHistory
from app.models.deployment import Deployment
import datetime

class DeploymentHistoryService:
    @staticmethod
    def snapshot_deployment(db, deployment: Deployment, status: str):
        """
        Creates an immutable historical record when a deployment completes.
        """
        duration = None
        if deployment.created_at:
            now = datetime.datetime.now(datetime.timezone.utc)
            created_at = deployment.created_at
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=datetime.timezone.utc)
            duration = int((now - created_at).total_seconds())

        history = DeploymentHistory(
            deployment_id=deployment.id,
            application_id=deployment.application_id,
            deployment_number=deployment.deployment_number,
            status=status,
            duration_seconds=duration,
            jenkins_build_number=deployment.jenkins_build_number,
            docker_image=deployment.docker_image,
            container_name=deployment.container_name,
            container_port=deployment.container_port,
            triggered_by=deployment.triggered_by,
            started_at=deployment.created_at,
            completed_at=datetime.datetime.now(datetime.timezone.utc)
        )
        db.add(history)
        db.commit()
        return history
