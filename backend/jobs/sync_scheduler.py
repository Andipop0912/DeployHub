import logging
# pyrefly: ignore [missing-import]
from apscheduler.schedulers.background import BackgroundScheduler
from app.db.database import SessionLocal
from app.models.deployment_server import DeploymentServer
from app.models.application import Application
from services.deployment_server_monitoring_service import DeploymentServerMonitoringService
from services.docker_monitoring_service import DockerMonitoringService
import atexit

logger = logging.getLogger(__name__)

def sync_server_metrics():
    """Scheduled job to aggregate CPU/RAM/Disk metrics for all servers"""
    db = SessionLocal()
    try:
        servers = db.query(DeploymentServer).filter_by(status="READY").all()
        for server in servers:
            try:
                DeploymentServerMonitoringService.collect_metrics(db, server)
            except Exception as e:
                logger.error(f"Failed to sync metrics for server {server.id}: {str(e)}")
    finally:
        db.close()

def sync_docker_health():
    """Scheduled job to evaluate ApplicationHealth status for all containers"""
    db = SessionLocal()
    try:
        from app.models.application_health import ApplicationHealth
        import datetime
        
        apps = db.query(Application).all()
        for app in apps:
            if not app.deployment_server or app.deployment_server.status != "READY":
                continue
                
            try:
                metrics = DockerMonitoringService.get_container_metrics(db, app)
                health = db.query(ApplicationHealth).filter_by(application_id=app.id).first()
                if not health:
                    health = ApplicationHealth(application_id=app.id)
                    db.add(health)
                
                health.is_container_running = metrics.get("running", False)
                health.status = "HEALTHY" if health.is_container_running else "UNHEALTHY"
                health.last_checked_at = datetime.datetime.now(datetime.timezone.utc)
                if health.status == "HEALTHY":
                    health.last_successful_check_at = health.last_checked_at
                    
                db.commit()
            except Exception as e:
                logger.error(f"Failed to sync health for app {app.id}: {str(e)}")
    finally:
        db.close()


def start_scheduler():
    """Initializes the BackgroundScheduler for DeployHub"""
    scheduler = BackgroundScheduler()
    scheduler.add_job(func=sync_server_metrics, trigger="interval", minutes=5, id="sync_server_metrics", replace_existing=True)
    scheduler.add_job(func=sync_docker_health, trigger="interval", minutes=2, id="sync_docker_health", replace_existing=True)
    
    scheduler.start()
    logger.info("Background synchronization scheduler started.")
    
    # Shut down the scheduler when exiting the app
    atexit.register(lambda: scheduler.shutdown(wait=False))
