from sqlalchemy.orm import Session
from app.models import DeploymentPreference, Application
from services.repository_service import RepositoryService
from schemas.auth import ValidationError

class DeploymentPreferenceService:
    """
    Service layer for Application Deployment Preferences.
    Handles defaults generation, updates, validation, dynamic readiness, and ownership validation.
    """

    @staticmethod
    def get_or_create_preference(db: Session, app_id: int, owner_id: int) -> DeploymentPreference:
        """
        Retrieves the DeploymentPreference for an Application. If it doesn't exist,
        creates one automatically using auto-detected default values.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)

        pref = db.query(DeploymentPreference).filter(
            DeploymentPreference.application_id == app_id
        ).first()

        if not pref:
            pref = DeploymentPreferenceService.detect_preference(db, app_id, owner_id)

        return pref

    @staticmethod
    def detect_preference(db: Session, app_id: int, owner_id: int) -> DeploymentPreference:
        """
        Generates default deployment preferences.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)

        pref = db.query(DeploymentPreference).filter(
            DeploymentPreference.application_id == app_id
        ).first()

        if not pref:
            pref = DeploymentPreference(
                application_id=app_id,
                auto_deploy=False,
                deployment_strategy="recreate",
                restart_policy="always",
                rollback_enabled=True,
                graceful_shutdown_timeout=30,
                max_deployment_duration=600,
                deployment_timeout=300,
                cleanup_after_deploy=True,
                retain_previous_releases=3
            )
            db.add(pref)
        else:
            pref.auto_deploy = False
            pref.deployment_strategy = "recreate"
            pref.restart_policy = "always"
            pref.rollback_enabled = True
            pref.graceful_shutdown_timeout = 30
            pref.max_deployment_duration = 600
            pref.deployment_timeout = 300
            pref.cleanup_after_deploy = True
            pref.retain_previous_releases = 3

        db.commit()
        db.refresh(pref)
        return pref

    @staticmethod
    def update_preference(db: Session, app_id: int, owner_id: int, data: dict) -> DeploymentPreference:
        """
        Updates the DeploymentPreference for an Application.
        """
        pref = DeploymentPreferenceService.get_or_create_preference(db, app_id, owner_id)

        fields = [
            "auto_deploy", "deployment_strategy", "restart_policy", "rollback_enabled",
            "graceful_shutdown_timeout", "max_deployment_duration", "deployment_timeout",
            "cleanup_after_deploy", "retain_previous_releases"
        ]

        for field in fields:
            if field in data:
                val = data[field]
                if field in ["deployment_strategy", "restart_policy"] and val is not None:
                    val = str(val).lower().strip()
                elif field in ["graceful_shutdown_timeout", "max_deployment_duration", "deployment_timeout", "retain_previous_releases"] and val is not None:
                    val = int(val)
                setattr(pref, field, val)

        db.commit()
        db.refresh(pref)
        return pref

    @staticmethod
    def compute_preference_readiness(pref: DeploymentPreference) -> dict:
        """
        Computes the deployment preference readiness report dynamically.
        """
        errors = []
        warnings = []
        recommendations = []

        # Strategy check
        if not pref.deployment_strategy or pref.deployment_strategy not in ["recreate", "rolling", "blue_green"]:
            errors.append("Invalid or unsupported deployment strategy.")

        # Restart policy check
        if not pref.restart_policy or pref.restart_policy not in ["always", "on_failure", "never"]:
            errors.append("Invalid or unsupported restart policy.")

        # Timeouts > 0 checks
        if pref.graceful_shutdown_timeout is None or pref.graceful_shutdown_timeout <= 0:
            errors.append("Graceful shutdown timeout must be greater than 0.")
        
        if pref.deployment_timeout is None or pref.deployment_timeout <= 0:
            errors.append("Deployment timeout must be greater than 0.")

        if pref.max_deployment_duration is None or pref.max_deployment_duration <= 0:
            errors.append("Max deployment duration must be greater than 0.")

        # Max deployment duration > deployment timeout check
        if pref.max_deployment_duration is not None and pref.deployment_timeout is not None:
            if pref.max_deployment_duration <= pref.deployment_timeout:
                errors.append("Max deployment duration must be greater than deployment timeout.")

        # Retain previous releases check
        if pref.retain_previous_releases is None or pref.retain_previous_releases < 0:
            errors.append("Retain previous releases must be greater than or equal to 0.")

        # Warnings & recommendations
        if pref.deployment_strategy == "blue_green":
            warnings.append("Blue/Green deployments require extra compute capacity.")
            recommendations.append("Ensure target environment has sufficient resources to run parallel application versions during rollout.")

        if pref.retain_previous_releases == 0:
            warnings.append("Retaining 0 previous releases disables instant rollback features.")
            recommendations.append("Set retain_previous_releases to 3 or more to keep historical rollouts for backup recovery.")

        deployment_preference_ready = len(errors) == 0

        return {
            "deployment_preference_ready": deployment_preference_ready,
            "errors": errors,
            "warnings": warnings,
            "recommendations": recommendations
        }
