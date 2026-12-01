from sqlalchemy.orm import Session
from schemas.auth import ValidationError
from services.application_service import ApplicationService
from services.application_readiness_service import ApplicationReadinessService
from services.deployment_service import DeploymentService
from services.executor_factory import ExecutorFactory

class DeploymentPipeline:
    """
    Structured 8-stage Deployment Pipeline that prepares and initiates application deployments.
    Coordinates validation, persistence, queuing, and execution in a transactional manner.
    """
    def __init__(self, db: Session, application_id: int, owner_id: int, data: dict):
        self.db = db
        self.application_id = application_id
        self.owner_id = owner_id
        self.data = data
        self.deployment = None

    def run(self) -> dict:
        """
        Executes the deployment pipeline sequentially.
        If any stage fails after Stage 4 (Create Deployment), the deployment status
        is rolled back to FAILED.
        """
        try:
            # Stage 1: Validate User Ownership
            app = self.stage_1_validate_ownership()

            # Stage 2: Validate Application
            self.stage_2_validate_application(app)

            # Stage 3: Validate Application Readiness
            self.stage_3_validate_readiness()

            # Stage 4: Create Deployment
            self.deployment = self.stage_4_create_deployment()

            # Stage 5: Queue Deployment
            self.stage_5_queue_deployment()

            # Stage 6: Select Deployment Executor
            executor = self.stage_6_select_executor()

            # Stage 7: Invoke Executor
            self.stage_7_invoke_executor(executor)

            # Stage 8: Begin Deployment Tracking
            return self.stage_8_begin_tracking()

        except Exception as e:
            # If deployment has been initialized, mark it as FAILED in the DB
            if self.deployment:
                try:
                    error_msg = str(e.errors) if isinstance(e, ValidationError) else str(e)
                    DeploymentService.update_status(
                        db=self.db,
                        deployment_id=self.deployment.id,
                        owner_id=self.owner_id,
                        data={
                            "status": "FAILED",
                            "error_message": error_msg,
                            "message": f"Deployment failed during pipeline orchestration: {error_msg}"
                        }
                    )
                except Exception:
                    pass  # Prevent suppressing the primary exception
            raise e

    def stage_1_validate_ownership(self):
        """
        Stage 1: Checks application existence and ensures the authenticated user
        is the owner of the application.
        """
        app = ApplicationService.get_application_by_id(self.db, self.application_id)
        if app and app.owner_id != self.owner_id:
            raise ValidationError({"ownership": "Access denied. You do not own this application."})
        return app

    def stage_2_validate_application(self, app):
        """
        Stage 2: Checks if the application actually exists in the database.
        """
        if not app:
            raise ValidationError({"application": "Application not found."})

    def stage_3_validate_readiness(self):
        """
        Stage 3: Validates that the application sub-modules are fully configured
        and ready to deploy via ApplicationReadinessService.
        """
        readiness = ApplicationReadinessService.get_readiness_report(
            db=self.db,
            app_id=self.application_id,
            owner_id=self.owner_id
        )
        if not readiness.get("overall_ready", False):
            raise ValidationError({
                "readiness": "Application is not ready for deployment.",
                "errors": readiness.get("errors", []),
                "missing_requirements": readiness.get("missing_requirements", [])
            })

    def stage_4_create_deployment(self):
        """
        Stage 4: Creates the immutable Deployment database record in CREATED status.
        """
        try:
            return DeploymentService.create_deployment_record(
                db=self.db,
                app_id=self.application_id,
                owner_id=self.owner_id,
                data=self.data
            )
        except Exception as e:
            raise ValidationError({"deployment": f"Failed to initialize deployment record: {str(e)}"})

    def stage_5_queue_deployment(self):
        """
        Stage 5: Updates deployment status to QUEUED indicating it is ready to be handled by an executor.
        """
        try:
            DeploymentService.update_status(
                db=self.db,
                deployment_id=self.deployment.id,
                owner_id=self.owner_id,
                data={
                    "status": "QUEUED",
                    "message": "Deployment transitioned to execution queue."
                }
            )
        except Exception as e:
            raise ValidationError({"deployment": f"Failed to transition deployment status to QUEUED: {str(e)}"})

    def stage_6_select_executor(self):
        """
        Stage 6: Selects the appropriate execution runner through the ExecutorFactory.
        """
        try:
            return ExecutorFactory.get_executor(self.deployment)
        except Exception as e:
            raise ValidationError({"executor": f"Failed to select deployment executor: {str(e)}"})

    def stage_7_invoke_executor(self, executor):
        """
        Stage 7: Invokes the executor to trigger external infrastructure work asynchronously.
        """
        try:
            res = executor.execute(self.deployment)
            if not res or not res.get("accepted"):
                raise Exception(res.get("message", "Execution was rejected by the runner."))
            return res
        except Exception as e:
            raise ValidationError({"executor": f"Executor invocation failed: {str(e)}"})

    def stage_8_begin_tracking(self):
        """
        Stage 8: Begins asynchronous status tracking, registers completed orchestration event,
        and returns deployment summary.
        """
        try:
            DeploymentService.create_event(
                db=self.db,
                deployment_id=self.deployment.id,
                status=self.deployment.status,
                message="Deployment tracking initiated. Orchestration complete."
            )
            return {
                "deployment_id": self.deployment.id,
                "deployment_number": self.deployment.deployment_number,
                "status": self.deployment.status
            }
        except Exception as e:
            raise ValidationError({"tracking": f"Failed to begin deployment tracking: {str(e)}"})
