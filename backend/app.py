from flask import Flask  # type: ignore[import]
# from routes.deploy import deploy_bp
from routes.detect import detect_bp
from routes.build import build_bp
from routes.stop import stop_bp
from routes.status import status_bp
from routes.history import history_bp
from routes.logs import logs_bp
from routes.auth import auth_bp
from routes.application import applications_bp
from routes.repository import repository_bp
from routes.build_configuration import build_config_bp
from routes.runtime_configuration import runtime_config_bp
from routes.environment_variable import environment_bp
from routes.health_check_configuration import health_check_config_bp
from routes.deployment_preference import deployment_preference_bp
from routes.application_readiness import readiness_bp
from routes.deployment import deployments_bp

from routes.cloud_accounts import cloud_accounts_bp
from routes.application_cloud_account import application_cloud_account_bp
from routes.deployment_server import deployment_server_bp
from routes.dashboard import dashboard_bp
from routes.pipeline import pipeline_bp
from config import Config
from app.db.init_db import init_db
from jobs.sync_scheduler import start_scheduler

app = Flask(__name__)

# app.register_blueprint(deploy_bp)
app.register_blueprint(detect_bp)
app.register_blueprint(stop_bp)
app.register_blueprint(build_bp)
app.register_blueprint(status_bp)
app.register_blueprint(history_bp)
app.register_blueprint(logs_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(applications_bp)
app.register_blueprint(repository_bp)
app.register_blueprint(build_config_bp)
app.register_blueprint(runtime_config_bp)
app.register_blueprint(environment_bp)
app.register_blueprint(health_check_config_bp)
app.register_blueprint(deployment_preference_bp)
app.register_blueprint(readiness_bp)
app.register_blueprint(deployments_bp)
app.register_blueprint(pipeline_bp)

app.register_blueprint(cloud_accounts_bp)
app.register_blueprint(application_cloud_account_bp)
app.register_blueprint(deployment_server_bp)
app.register_blueprint(dashboard_bp)

@app.route("/health")
def health():
    return {
        "status": "success",
        "message": "DeployHub Backend is Running"
    }

if __name__ == "__main__":
    # Automatically initialize SQLite database on startup if it doesn't exist
    print("Initializing database...")
    init_db()

    # Start background metrics synchronization engine
    print("Starting background SyncScheduler...")
    start_scheduler()

    app.run(
        host="0.0.0.0",
        port=Config.PORT,
        debug=False,
        use_reloader=False
    )