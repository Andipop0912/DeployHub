import datetime
import logging
from sqlalchemy.orm import Session
from app.models.pipeline_run import PipelineRun
from app.models.pipeline_stage import PipelineStage
from app.models.deployment import Deployment
from app.models.repository import Repository
from app.models.application import Application
from schemas.auth import ValidationError

logger = logging.getLogger(__name__)

PIPELINE_STAGES_LIST = [
    "Checkout Repository",
    "Install Dependencies",
    "Run Tests",
    "Build Docker Image",
    "Push Docker Image",
    "Provision Infrastructure",
    "Deploy Container",
    "Health Check"
]

STATUS_TO_STAGE_MAP = {
    "CREATED": "Checkout Repository",
    "QUEUED": "Checkout Repository",
    "VALIDATING": "Checkout Repository",
    "WAITING_FOR_EXECUTOR": "Checkout Repository",
    "EXECUTION_ACCEPTED": "Checkout Repository",
    "PROVISIONING": "Provision Infrastructure",
    "INSTALLING_DEPENDENCIES": "Install Dependencies",
    "INSTALLING_DOCKER": "Install Dependencies",
    "INSTALLING_AGENT": "Install Dependencies",
    "BUILDING": "Checkout Repository",
    "TESTING": "Run Tests",
    "DOCKER_BUILD": "Build Docker Image",
    "DOCKER_PUSH": "Push Docker Image",
    "DEPLOYING": "Deploy Container",
    "HEALTH_CHECK": "Health Check"
}

def calculate_duration(start, end):
    if not start or not end:
        return 0
    s_naive = start.replace(tzinfo=None) if start.tzinfo else start
    e_naive = end.replace(tzinfo=None) if end.tzinfo else end
    return max(0, int((e_naive - s_naive).total_seconds()))

class PipelineService:
    @staticmethod
    def create_pipeline_run(db: Session, deployment_id: int | None, application_id: int, trigger_type: str = "manual", created_by: int | None = None, data: dict = None) -> PipelineRun:
        if data is None:
            data = {}
            
        app = db.query(Application).filter(Application.id == application_id).first()
        if not app:
            raise ValidationError({"application": "Application not found"})
            
        repo = db.query(Repository).filter(Repository.application_id == application_id).first()
        repo_id = repo.id if repo else None
        branch = data.get("branch") or (repo.current_branch if repo else app.default_branch)
        commit_sha = data.get("commit_hash") or (repo.last_commit_hash if repo else None)
        commit_message = getattr(repo, 'last_commit_message', None) if repo else None

        pipeline_run = PipelineRun(
            deployment_id=deployment_id,
            application_id=application_id,
            repository_id=repo_id,
            branch=branch,
            commit_sha=commit_sha,
            commit_message=commit_message,
            status="CREATED",
            current_stage=None,
            trigger_type=trigger_type,
            created_by=created_by,
            started_at=datetime.datetime.now(datetime.timezone.utc),
            logs=""
        )
        db.add(pipeline_run)
        db.commit()
        db.refresh(pipeline_run)

        # Create default stages in PENDING status
        for idx, stage_name in enumerate(PIPELINE_STAGES_LIST):
            stage = PipelineStage(
                pipeline_run_id=pipeline_run.id,
                stage=stage_name,
                status="PENDING",
                logs=""
            )
            db.add(stage)
        db.commit()
        db.refresh(pipeline_run)
        
        return pipeline_run

    @staticmethod
    def transition_to_status(db: Session, deployment_id: int, status: str, message: str):
        run = db.query(PipelineRun).filter(PipelineRun.deployment_id == deployment_id).first()
        if not run:
            return
            
        stage_name = STATUS_TO_STAGE_MAP.get(status)
        if not stage_name:
            if status in ["COMPLETED", "FAILED", "CANCELLED", "ROLLED_BACK"]:
                PipelineService.complete_pipeline_run(db, run.id, "COMPLETED" if status == "COMPLETED" else status)
            return

        # Start the run if it's not already running
        if run.status in ["CREATED", "QUEUED"]:
            run.status = "RUNNING"
            run.started_at = datetime.datetime.now(datetime.timezone.utc)

        # Transition stage
        run.current_stage = stage_name
        
        # Complete all stages prior to stage_name in PIPELINE_STAGES_LIST
        try:
            target_idx = PIPELINE_STAGES_LIST.index(stage_name)
            for idx in range(target_idx):
                prev_stage_name = PIPELINE_STAGES_LIST[idx]
                prev_stage = db.query(PipelineStage).filter(
                    PipelineStage.pipeline_run_id == run.id,
                    PipelineStage.stage == prev_stage_name
                ).first()
                if prev_stage and prev_stage.status in ["PENDING", "RUNNING"]:
                    prev_stage.status = "COMPLETED"
                    prev_stage.completed_at = datetime.datetime.now(datetime.timezone.utc)
                    prev_stage.duration = calculate_duration(prev_stage.started_at, prev_stage.completed_at)
        except ValueError:
            pass

        # Start the target stage
        stage = db.query(PipelineStage).filter(
            PipelineStage.pipeline_run_id == run.id,
            PipelineStage.stage == stage_name
        ).first()
        
        if stage:
            if stage.status == "PENDING":
                stage.status = "RUNNING"
                stage.started_at = datetime.datetime.now(datetime.timezone.utc)
                stage.logs = f"--- Starting Stage: {stage_name} ---\n"

            # Append logs/message
            log_line = f"[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] {message}\n"
            if not stage.logs:
                stage.logs = ""
            stage.logs += log_line
            
            if not run.logs:
                run.logs = ""
            run.logs += log_line

        db.commit()

    @staticmethod
    def start_stage(db: Session, run_id: int, stage_name: str):
        run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
        if not run:
            return
            
        run.status = "RUNNING"
        run.current_stage = stage_name
        if not run.started_at:
            run.started_at = datetime.datetime.now(datetime.timezone.utc)
            
        stage = db.query(PipelineStage).filter(
            PipelineStage.pipeline_run_id == run_id,
            PipelineStage.stage == stage_name
        ).first()
        
        if stage:
            stage.status = "RUNNING"
            stage.started_at = datetime.datetime.now(datetime.timezone.utc)
            stage.logs = f"--- Starting Stage: {stage_name} ---\n"
            
        db.commit()

    @staticmethod
    def update_stage_logs(db: Session, run_id: int, stage_name: str, log_chunk: str):
        stage = db.query(PipelineStage).filter(
            PipelineStage.pipeline_run_id == run_id,
            PipelineStage.stage == stage_name
        ).first()
        
        if stage:
            if not stage.logs:
                stage.logs = ""
            stage.logs += log_chunk
            
            run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
            if run:
                if not run.logs:
                    run.logs = ""
                run.logs += log_chunk
                
            db.commit()

    @staticmethod
    def complete_stage(db: Session, run_id: int, stage_name: str, status: str = "COMPLETED", logs: str = None):
        stage = db.query(PipelineStage).filter(
            PipelineStage.pipeline_run_id == run_id,
            PipelineStage.stage == stage_name
        ).first()
        
        if stage:
            stage.status = status
            stage.completed_at = datetime.datetime.now(datetime.timezone.utc)
            stage.duration = calculate_duration(stage.started_at, stage.completed_at)
            if logs:
                if not stage.logs:
                    stage.logs = ""
                stage.logs += logs
                
                run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
                if run:
                    if not run.logs:
                        run.logs = ""
                    run.logs += logs
                    
            db.commit()

    @staticmethod
    def complete_pipeline_run(db: Session, run_id: int, status: str = "COMPLETED"):
        run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
        if not run:
            return
            
        run.status = status
        run.completed_at = datetime.datetime.now(datetime.timezone.utc)
        run.duration = calculate_duration(run.started_at, run.completed_at)
            
        # If the run failed, mark all remaining PENDING stages as CANCELLED or FAILED
        if status in ["FAILED", "CANCELLED"]:
            pending_stages = db.query(PipelineStage).filter(
                PipelineStage.pipeline_run_id == run_id,
                PipelineStage.status.in_(["PENDING", "RUNNING"])
            ).all()
            for s in pending_stages:
                s.status = "CANCELLED" if status == "CANCELLED" else "FAILED"
                s.completed_at = datetime.datetime.now(datetime.timezone.utc)
                s.duration = calculate_duration(s.started_at, s.completed_at)
                    
        db.commit()

    @staticmethod
    def get_pipeline_details(db: Session, run_id: int, user_id: int) -> PipelineRun:
        # Check permissions through application ownership
        run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
        if not run:
            raise ValidationError({"pipeline": "Pipeline run not found"})
            
        # Verify user has access to application
        from services.application_service import ApplicationService
        app = ApplicationService.get_application(db, run.application_id, user_id)
        if not app:
            raise ValidationError({"pipeline": "Access denied"})
            
        return run

    @staticmethod
    def get_pipelines(db: Session, user_id: int, filters: dict = None) -> list:
        if filters is None:
            filters = {}
            
        # Get all application IDs owned by the user
        from app.models.application import Application
        user_apps = db.query(Application.id).filter(Application.owner_id == user_id).all()
        app_ids = [row[0] for row in user_apps]
        
        query = db.query(PipelineRun).filter(PipelineRun.application_id.in_(app_ids))
        
        # Apply filters
        if filters.get("status"):
            query = query.filter(PipelineRun.status == filters["status"])
        if filters.get("application_id"):
            query = query.filter(PipelineRun.application_id == int(filters["application_id"]))
        if filters.get("branch"):
            query = query.filter(PipelineRun.branch == filters["branch"])
        if filters.get("search"):
            search = f"%{filters['search']}%"
            query = query.filter(
                (PipelineRun.commit_message.like(search)) |
                (PipelineRun.branch.like(search)) |
                (PipelineRun.commit_sha.like(search))
            )
            
        # Sort and limit
        query = query.order_by(PipelineRun.created_at.desc())
        
        limit = filters.get("limit", 50)
        offset = filters.get("offset", 0)
        return query.limit(limit).offset(offset).all()

    @staticmethod
    def retry_pipeline(db: Session, run_id: int, user_id: int) -> PipelineRun:
        run = PipelineService.get_pipeline_details(db, run_id, user_id)
        
        # Create a new pipeline run for the same configuration
        new_run = PipelineService.create_pipeline_run(
            db=db,
            deployment_id=run.deployment_id,
            application_id=run.application_id,
            trigger_type="manual",
            created_by=user_id,
            data={
                "branch": run.branch,
                "commit_hash": run.commit_sha
            }
        )
        
        # Trigger deployment run asynchronously if associated with a deployment
        if new_run.deployment_id:
            from services.deployment_execution_service import DeploymentExecutionService
            DeploymentExecutionService.execute_deployment_async(db, new_run.deployment_id)
            
        return new_run

    @staticmethod
    def cancel_pipeline(db: Session, run_id: int, user_id: int) -> PipelineRun:
        run = PipelineService.get_pipeline_details(db, run_id, user_id)
        if run.status in ["COMPLETED", "FAILED", "CANCELLED"]:
            raise ValidationError({"pipeline": "Pipeline run is already in a terminal state"})
            
        PipelineService.complete_pipeline_run(db, run_id, "CANCELLED")
        
        # Also cancel the associated deployment if it exists
        if run.deployment_id:
            try:
                from services.deployment_service import DeploymentService
                DeploymentService.cancel_deployment(db, run.deployment_id, user_id)
            except Exception:
                pass
                
        return run
