from aws.lambda_client import logger
from datetime import datetime, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Application, Repository, Deployment, DeploymentEvent
from app.models.deployment_server import DeploymentServer
from app.models.server_metrics import ServerMetrics
from app.models.cloud_account import CloudAccount
from services.application_readiness_service import ApplicationReadinessService
from services.repository_service import RepositoryService
from schemas.auth import ValidationError

class DeploymentService:
    """
    Service Layer responsible for managing the deployment lifecycle,
    status transitions, event logging, and access controls.
    """

    VALID_TRANSITIONS = {
        "CREATED": ["QUEUED", "FAILED", "CANCELLED", "WAITING_FOR_EXECUTOR", "VALIDATING"],
        "QUEUED": ["PROVISIONING", "INSTALLING_DEPENDENCIES", "INSTALLING_DOCKER", "INSTALLING_AGENT", "BUILDING", "WAITING_FOR_EXECUTOR", "VALIDATING", "FAILED", "CANCELLED"],
        "VALIDATING": ["WAITING_FOR_EXECUTOR", "FAILED", "CANCELLED"],
        "WAITING_FOR_EXECUTOR": ["EXECUTION_ACCEPTED", "PROVISIONING", "INSTALLING_DEPENDENCIES", "INSTALLING_DOCKER", "INSTALLING_AGENT", "BUILDING", "FAILED", "CANCELLED"],
        "EXECUTION_ACCEPTED": ["PROVISIONING", "INSTALLING_DEPENDENCIES", "INSTALLING_DOCKER", "INSTALLING_AGENT", "BUILDING", "FAILED", "CANCELLED"],
        "PROVISIONING": ["INSTALLING_DEPENDENCIES", "FAILED", "CANCELLED"],
        "INSTALLING_DEPENDENCIES": ["INSTALLING_DOCKER", "FAILED", "CANCELLED"],
        "INSTALLING_DOCKER": ["INSTALLING_AGENT", "FAILED", "CANCELLED"],
        "INSTALLING_AGENT": ["BUILDING", "FAILED", "CANCELLED"],
        "BUILDING": ["TESTING", "FAILED", "CANCELLED"],
        "TESTING": ["DOCKER_BUILD", "FAILED", "CANCELLED"],
        "DOCKER_BUILD": ["DOCKER_PUSH", "FAILED", "CANCELLED"],
        "DOCKER_PUSH": ["DEPLOYING", "FAILED", "CANCELLED"],
        "DEPLOYING": ["HEALTH_CHECK", "FAILED", "CANCELLED"],
        "HEALTH_CHECK": ["RUNNING", "FAILED", "CANCELLED", "COMPLETED"],
        "RUNNING": ["COMPLETED", "FAILED", "CANCELLED", "ROLLED_BACK"],
        "COMPLETED": [],
        "FAILED": [],
        "CANCELLED": [],
        "ROLLED_BACK": []
    }

    TERMINAL_STATES = ["RUNNING", "COMPLETED", "FAILED", "CANCELLED", "ROLLED_BACK"]

    @staticmethod
    def verify_application_ownership(db: Session, app_id: int, owner_id: int) -> Application:
        """
        Helper method to verify application existence and ownership.
        """
        return RepositoryService.verify_ownership(db, app_id, owner_id)

    @staticmethod
    def create_deployment(db: Session, app_id: int, owner_id: int, data: dict) -> Deployment:
        """
        Initializes a new deployment for the specified Application.
        Verifies ownership and validates application readiness beforehand.
        """
        # 1. Verify existence and ownership
        app = DeploymentService.verify_application_ownership(db, app_id, owner_id)

        # 2. Verify application readiness
        readiness_report = ApplicationReadinessService.get_readiness_report(db, app_id, owner_id)
        if not readiness_report.get("overall_ready", False):
            raise ValidationError({
                "readiness": "Application is not ready for deployment.",
                "errors": readiness_report.get("errors", []),
                "missing_requirements": readiness_report.get("missing_requirements", [])
            })

        # Fetch repository details for metadata snapshotting
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()
        repo_url = repo.repository_url if repo else app.repository_url
        branch = data.get("branch") or (repo.current_branch if repo else app.default_branch)
        commit_hash = data.get("commit_hash") or (repo.last_commit_hash if repo else None)

        deployment_mode = data.get("deployment_mode", "auto")
        cloud_account_id = data.get("cloud_account_id")
        existing_server_id = data.get("existing_server_id")
        region = data.get("region", "us-east-1")
        instance_type = data.get("instance_type", "t3.micro")
        storage_size = data.get("storage_size", 20)

        # Auto Placement Engine
        if deployment_mode == "auto":
            existing_servers = db.query(DeploymentServer).all()
            selected_server = None
            for srv in existing_servers:
                metrics = db.query(ServerMetrics).filter_by(deployment_server_id=srv.id).first()
                cpu = metrics.cpu_usage_percent if metrics and metrics.cpu_usage_percent is not None else 100
                mem = metrics.memory_usage_percent if metrics and metrics.memory_usage_percent is not None else 100
                if srv.status == "READY" and cpu < 80 and mem < 80:
                    selected_server = srv
                    break
            
            if selected_server:
                deployment_mode = "existing"
                existing_server_id = selected_server.id
            else:
                deployment_mode = "dedicated"
                # Select first connected cloud account automatically
                first_account = db.query(CloudAccount).filter_by(owner_id=owner_id).first()
                if first_account:
                    cloud_account_id = first_account.id

        # 3. Generate sequential deployment number
        max_id = db.query(func.max(Deployment.id)).scalar() or 0
        deployment_number = f"DEP-{(max_id + 1):06d}"

        # 4. Create deployment record
        deployment = Deployment(
            deployment_number=deployment_number,
            application_id=app_id,
            status="CREATED",
            trigger_type=data.get("trigger_type", "manual"),
            environment=data.get("environment", "production"),
            commit_hash=commit_hash,
            branch=branch,
            repository_url=repo_url,
            triggered_by=owner_id,
            started_at=datetime.now(timezone.utc),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            
            deployment_mode=deployment_mode,
            cloud_account_id=cloud_account_id,
            existing_server_id=existing_server_id,
            region=region,
            instance_type=instance_type,
            storage_size=storage_size
        )
        db.add(deployment)
        db.commit()
        db.refresh(deployment)

        # 5. Log initial event
        DeploymentService.create_event(db, deployment.id, "CREATED", "Deployment initialized and registered.")

        # Create corresponding PipelineRun automatically
        try:
            from services.pipeline_service import PipelineService
            PipelineService.create_pipeline_run(
                db=db,
                deployment_id=deployment.id,
                application_id=app_id,
                trigger_type=data.get("trigger_type", "manual"),
                created_by=owner_id,
                data=data
            )
        except Exception as e:
            logger.error(f"Failed to auto-create PipelineRun for deployment: {e}")

        return deployment

    @staticmethod
    def create_event(db: Session, deployment_id: int, status: str, message: str) -> DeploymentEvent:
        """
        Creates a DeploymentEvent record documenting status transitions.
        """
        event = DeploymentEvent(
            deployment_id=deployment_id,
            status=status,
            message=message,
            created_at=datetime.now(timezone.utc)
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    @staticmethod
    def update_status(db: Session, deployment_id: int, owner_id: int, data: dict) -> Deployment:
        """
        Transitions the deployment's status if valid.
        Updates duration, completions, and logs events.
        """
        deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
        if not deployment:
            raise ValidationError({"deployment": "Deployment not found"})

        # Validate ownership of the parent application
        DeploymentService.verify_application_ownership(db, deployment.application_id, owner_id)

        new_status = data.get("status")
        if not new_status:
            raise ValidationError({"status": "New status is required"})

        new_status = new_status.upper().strip()

        # Check for self-transition bypass
        current_status = deployment.status
        if current_status == new_status:
            return deployment

        # Validate transition rules
        allowed = DeploymentService.VALID_TRANSITIONS.get(current_status, [])
        if new_status not in allowed:
            raise ValidationError({
                "status": f"Invalid transition from {current_status} to {new_status}."
            })

        # Update metadata if provided
        for key in [
            "container_name", "container_id", "docker_image", "docker_tag",
            "ec2_instance_id", "ec2_public_ip", "public_url", "health_check_url",
            "error_message"
        ]:
            if key in data:
                setattr(deployment, key, data[key])

        # Record start of run/validation sequence if transitioning from CREATED or QUEUED
        if current_status in ["CREATED", "QUEUED"] and new_status not in ["FAILED", "CANCELLED"]:
            deployment.started_at = datetime.now(timezone.utc)

        # Transition status
        deployment.status = new_status
        deployment.updated_at = datetime.now(timezone.utc)

        # Check for terminal state completion
        if new_status in DeploymentService.TERMINAL_STATES:
            deployment.completed_at = datetime.now(timezone.utc)
            if deployment.started_at:
                completed_naive = deployment.completed_at.replace(tzinfo=None) if deployment.completed_at.tzinfo else deployment.completed_at
                started_naive = deployment.started_at.replace(tzinfo=None) if deployment.started_at.tzinfo else deployment.started_at
                diff = completed_naive - started_naive
                deployment.duration_seconds = max(0, int(diff.total_seconds()))

        db.commit()
        db.refresh(deployment)

        # Log transition event
        message = data.get("message") or f"Deployment transitioned to {new_status}."
        DeploymentService.create_event(db, deployment.id, new_status, message)

        try:
            from services.pipeline_service import PipelineService
            PipelineService.transition_to_status(db, deployment.id, new_status, message)
        except Exception as pe:
            logger.error(f"Failed to transition PipelineRun status: {pe}")
        
        # Phase 5: Trigger immutable snapshot and operational notifications
        if new_status in ["SUCCESS", "FAILED", "CANCELLED"]:
            try:
                from services.deployment_history_service import DeploymentHistoryService
                from services.notification_service import NotificationService
                
                # Snapshot the terminal state
                DeploymentHistoryService.snapshot_deployment(db, deployment, new_status)
                
                # Push Notification Event
                event_name = f"Deployment{new_status.capitalize()}"
                NotificationService.notify(
                    db, 
                    event_type=event_name,
                    message=f"Deployment {deployment.deployment_number} finished with status {new_status}.",
                    application_id=deployment.application_id
                )
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Failed to snapshot deployment {deployment.id}: {str(e)}")

        return deployment

    @staticmethod
    def cancel_deployment(db: Session, deployment_id: int, owner_id: int) -> Deployment:
        """
        Transitions active deployment status to CANCELLED.
        """
        deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
        if not deployment:
            raise ValidationError({"deployment": "Deployment not found"})

        # Validate ownership
        DeploymentService.verify_application_ownership(db, deployment.application_id, owner_id)

        # Verify it's not already in terminal status
        if deployment.status in DeploymentService.TERMINAL_STATES:
            raise ValidationError({
                "deployment": f"Cannot cancel deployment in terminal state: {deployment.status}"
            })

        return DeploymentService.update_status(db, deployment_id, owner_id, {
            "status": "CANCELLED",
            "message": "Deployment was manually cancelled by the user."
        })

    @staticmethod
    def get_deployment_details(db: Session, deployment_id: int, owner_id: int) -> Deployment:
        """
        Retrieves deployment information if owner validation passes.
        """
        deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
        if not deployment:
            raise ValidationError({"deployment": "Deployment not found"})

        DeploymentService.verify_application_ownership(db, deployment.application_id, owner_id)
        return deployment

    @staticmethod
    def get_deployment_history(db: Session, app_id: int, owner_id: int) -> list:
        """
        Fetches the complete history of deployments for an application.
        """
        DeploymentService.verify_application_ownership(db, app_id, owner_id)
        return db.query(Deployment).filter(Deployment.application_id == app_id).order_by(Deployment.created_at.desc()).all()

    @staticmethod
    def create_deployment_record(db: Session, app_id: int, owner_id: int, data: dict) -> Deployment:
        """
        Creates a new deployment record and initial event in CREATED status without doing readiness validation.
        This is used as an isolated pipeline stage.
        """
        app = db.query(Application).filter(Application.id == app_id).first()
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()
        repo_url = repo.repository_url if repo else app.repository_url
        branch = data.get("branch") or (repo.current_branch if repo else app.default_branch)
        commit_hash = data.get("commit_hash") or (repo.last_commit_hash if repo else None)

        # Generate sequential deployment number
        max_id = db.query(func.max(Deployment.id)).scalar() or 0
        deployment_number = f"DEP-{(max_id + 1):06d}"

        # Create deployment record
        deployment = Deployment(
            deployment_number=deployment_number,
            application_id=app_id,
            status="CREATED",
            trigger_type=data.get("trigger_type", "manual"),
            environment=data.get("environment", "production"),
            commit_hash=commit_hash,
            branch=branch,
            repository_url=repo_url,
            triggered_by=owner_id,
            started_at=datetime.now(timezone.utc),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            
            deployment_mode=data.get("deployment_mode", "auto"),
            cloud_account_id=data.get("cloud_account_id"),
            existing_server_id=data.get("existing_server_id"),
            region=data.get("region", "us-east-1"),
            instance_type=data.get("instance_type", "t3.micro"),
            storage_size=data.get("storage_size", 20)
        )
        db.add(deployment)
        db.commit()
        db.refresh(deployment)

        # Log initial event
        DeploymentService.create_event(db, deployment.id, "CREATED", "Deployment initialized and registered.")

        # Create corresponding PipelineRun automatically
        try:
            from services.pipeline_service import PipelineService
            PipelineService.create_pipeline_run(
                db=db,
                deployment_id=deployment.id,
                application_id=app_id,
                trigger_type=data.get("trigger_type", "manual"),
                created_by=owner_id,
                data=data
            )
        except Exception as e:
            logger.error(f"Failed to auto-create PipelineRun for deployment: {e}")

        return deployment

    @staticmethod
    def get_deployment_stages(db: Session, deployment_id: int, owner_id: int) -> list:
        """
        Fetches the pipeline stages for the specified deployment.
        """
        # Verify ownership
        deployment = DeploymentService.get_deployment_details(db, deployment_id, owner_id)
        from app.models.pipeline_run import PipelineRun
        run = db.query(PipelineRun).filter(PipelineRun.deployment_id == deployment_id).order_by(PipelineRun.id.desc()).first()
        if not run:
            return []
        return run.stages

    @staticmethod
    def get_deployment_logs(db: Session, deployment_id: int, owner_id: int) -> str:
        """
        Fetches the aggregated pipeline execution logs for the specified deployment.
        """
        # Verify ownership
        deployment = DeploymentService.get_deployment_details(db, deployment_id, owner_id)
        from app.models.pipeline_run import PipelineRun
        run = db.query(PipelineRun).filter(PipelineRun.deployment_id == deployment_id).order_by(PipelineRun.id.desc()).first()
        if not run:
            return ""
        return run.logs or ""

    @staticmethod
    def redeploy_deployment(db: Session, deployment_id: int, owner_id: int) -> Deployment:
        """
        Creates a new deployment with identical configuration as the specified deployment.
        """
        # Fetch previous deployment details and verify ownership
        old_dep = DeploymentService.get_deployment_details(db, deployment_id, owner_id)
        
        # Extract configuration
        config_data = {
            "deployment_mode": old_dep.deployment_mode,
            "cloud_account_id": old_dep.cloud_account_id,
            "existing_server_id": old_dep.existing_server_id,
            "region": old_dep.region,
            "instance_type": old_dep.instance_type,
            "storage_size": old_dep.storage_size,
            "trigger_type": "manual",
            "environment": old_dep.environment,
            "branch": old_dep.branch,
            "commit_hash": old_dep.commit_hash
        }

        # Create new deployment
        new_dep = DeploymentService.create_deployment(
            db=db,
            app_id=old_dep.application_id,
            owner_id=owner_id,
            data=config_data
        )
        return new_dep

    @staticmethod
    def delete_deployment(db: Session, deployment_id: int, owner_id: int) -> None:
        """
        Deletes the specified deployment record and cascaded relations.
        """
        deployment = DeploymentService.get_deployment_details(db, deployment_id, owner_id)
        db.delete(deployment)
        db.commit()



