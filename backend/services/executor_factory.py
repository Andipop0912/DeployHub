from app.models.deployment import Deployment
from services.deployment_executor import DeploymentExecutor, LambdaExecutor

class ExecutorFactory:
    """
    Factory class responsible for returning the appropriate DeploymentExecutor
    implementation based on the deployment parameters or application configurations.
    Currently always returns LambdaExecutor.
    """
    @staticmethod
    def get_executor(deployment: Deployment) -> DeploymentExecutor:
        # Default executor for DeployHub V2
        return LambdaExecutor()
