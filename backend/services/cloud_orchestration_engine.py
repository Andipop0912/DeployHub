from sqlalchemy.orm import Session
from services.deployment_pipeline import DeploymentPipeline

class CloudOrchestrationEngine:
    """
    Central Coordinator for application deployments in DeployHub V2.
    Every deployment request must pass through this engine.
    """
    @staticmethod
    def orchestrate(db: Session, application_id: int, owner_id: int, data: dict) -> dict:
        """
        Coordinates the deployment request by running it through the deployment pipeline.
        Returns deployment summary information if successful.
        """
        pipeline = DeploymentPipeline(
            db=db,
            application_id=application_id,
            owner_id=owner_id,
            data=data
        )
        return pipeline.run()
