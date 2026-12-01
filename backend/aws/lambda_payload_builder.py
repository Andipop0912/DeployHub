import copy
from sqlalchemy.orm import Session
from app.models.deployment import Deployment
from app.models import (
    Application,
    Repository,
    BuildConfiguration,
    RuntimeConfiguration,
    EnvironmentVariable,
    HealthCheckConfiguration,
    DeploymentPreference
)

class LambdaPayloadBuilder:
    """
    Builder class responsible for serializing database models into the
    frozen JSON payload contract required by the DeployHub V2 AWS Lambda executor.
    """

    @staticmethod
    def build(db: Session, deployment: Deployment) -> dict:
        """
        Queries all associated configurations for the deployment's application
        and structures them into the frozen payload format.
        """
        app_id = deployment.application_id

        # Query all related configs
        app = db.query(Application).filter(Application.id == app_id).first()
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()
        build_cfg = db.query(BuildConfiguration).filter(BuildConfiguration.application_id == app_id).first()
        runtime_cfg = db.query(RuntimeConfiguration).filter(RuntimeConfiguration.application_id == app_id).first()
        env_vars = db.query(EnvironmentVariable).filter(EnvironmentVariable.application_id == app_id).all()
        hc_cfg = db.query(HealthCheckConfiguration).filter(HealthCheckConfiguration.application_id == app_id).first()
        pref_cfg = db.query(DeploymentPreference).filter(DeploymentPreference.application_id == app_id).first()

        # Build payload
        payload = {
            "deployment_id": deployment.id,
            "deployment_number": deployment.deployment_number,
            "application": {
                "id": app.id if app else app_id,
                "name": app.name if app else "Unknown"
            },
            "repository": {
                "url": deployment.repository_url or (repo.repository_url if repo else None),
                "branch": deployment.branch or (repo.current_branch if repo else None),
                "commit_hash": deployment.commit_hash or (repo.last_commit_hash if repo else None)
            },
            "runtime": {
                "runtime": runtime_cfg.runtime,
                "runtime_version": runtime_cfg.runtime_version,
                "host": runtime_cfg.host,
                "port": runtime_cfg.port,
                "workers": runtime_cfg.workers,
                "startup_timeout": runtime_cfg.startup_timeout,
                "shutdown_timeout": runtime_cfg.shutdown_timeout,
                "working_directory": runtime_cfg.working_directory,
                "startup_file": runtime_cfg.startup_file,
                "startup_arguments": runtime_cfg.startup_arguments
            } if runtime_cfg else {},
            "build": {
                "runtime": build_cfg.runtime,
                "runtime_version": build_cfg.runtime_version,
                "framework": build_cfg.framework,
                "language": build_cfg.language,
                "build_system": build_cfg.build_system,
                "package_manager": build_cfg.package_manager,
                "build_command": build_cfg.build_command,
                "run_command": build_cfg.run_command,
                "install_command": build_cfg.install_command,
                "dockerfile_path": build_cfg.dockerfile_path,
                "root_directory": build_cfg.root_directory,
                "healthcheck_path": build_cfg.healthcheck_path,
                "healthcheck_port": build_cfg.healthcheck_port,
                "exposed_port": build_cfg.exposed_port
            } if build_cfg else {},
            "environment": {ev.key: ev.value for ev in env_vars} if env_vars else {},
            "health_check": {
                "enabled": hc_cfg.enabled,
                "endpoint": hc_cfg.endpoint,
                "method": hc_cfg.method,
                "expected_status": hc_cfg.expected_status,
                "interval_seconds": hc_cfg.interval_seconds,
                "timeout_seconds": hc_cfg.timeout_seconds,
                "retry_count": hc_cfg.retry_count,
                "success_threshold": hc_cfg.success_threshold,
                "failure_threshold": hc_cfg.failure_threshold
            } if hc_cfg else {},
            "deployment_preferences": {
                "auto_deploy": pref_cfg.auto_deploy,
                "deployment_strategy": pref_cfg.deployment_strategy,
                "restart_policy": pref_cfg.restart_policy,
                "rollback_enabled": pref_cfg.rollback_enabled,
                "graceful_shutdown_timeout": pref_cfg.graceful_shutdown_timeout,
                "max_deployment_duration": pref_cfg.max_deployment_duration,
                "deployment_timeout": pref_cfg.deployment_timeout,
                "cleanup_after_deploy": pref_cfg.cleanup_after_deploy,
                "retain_previous_releases": pref_cfg.retain_previous_releases
            } if pref_cfg else {}
        }
        return payload

    @staticmethod
    def sanitize_payload(payload: dict, db: Session = None) -> dict:
        """
        Creates a copy of the payload with secret environment variables and credentials masked.
        Prevents raw secrets from leaking into application logs.
        """
        sanitized = copy.deepcopy(payload)
        env = sanitized.get("environment", {})
        if not env:
            return sanitized

        secret_keys = set()
        if db and "application" in payload and "id" in payload["application"]:
            app_id = payload["application"]["id"]
            secrets = db.query(EnvironmentVariable.key).filter(
                EnvironmentVariable.application_id == app_id,
                EnvironmentVariable.is_secret == True
            ).all()
            secret_keys = {s[0] for s in secrets}

        # Mask keys
        for key in list(env.keys()):
            # Mask if defined as secret in DB, or if key contains signature terms
            if key in secret_keys or any(term in key.lower() for term in ["secret", "password", "token", "key", "auth"]):
                env[key] = "********"

        return sanitized
