from app.db.base import Base
from app.db.database import engine
from app.db.migrations import run_migrations

from app.models.environment_variable import EnvironmentVariable
from app.models.health_check_configuration import HealthCheckConfiguration
from app.models.deployment_preference import DeploymentPreference

# Phase 5 Models
from app.models.deployment_history import DeploymentHistory
from app.models.application_health import ApplicationHealth
from app.models.server_metrics import ServerMetrics
from app.models.notification_event import NotificationEvent
from app.models.pipeline_run import PipelineRun
from app.models.pipeline_stage import PipelineStage

def init_db():
    run_migrations()
    Base.metadata.create_all(bind=engine)