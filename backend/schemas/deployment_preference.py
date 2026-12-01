from schemas.auth import ValidationError

class DeploymentPreferenceUpdateRequest:
    """
    Validates request payload for updating Deployment Preferences.
    """
    def __init__(self, data: dict):
        self.auto_deploy = data.get("auto_deploy")
        self.deployment_strategy = data.get("deployment_strategy")
        self.restart_policy = data.get("restart_policy")
        self.rollback_enabled = data.get("rollback_enabled")
        self.graceful_shutdown_timeout = data.get("graceful_shutdown_timeout")
        self.max_deployment_duration = data.get("max_deployment_duration")
        self.deployment_timeout = data.get("deployment_timeout")
        self.cleanup_after_deploy = data.get("cleanup_after_deploy")
        self.retain_previous_releases = data.get("retain_previous_releases")

    def validate(self):
        errors = {}

        if self.auto_deploy is not None and not isinstance(self.auto_deploy, bool):
            errors["auto_deploy"] = "Auto Deploy must be a boolean"

        if self.deployment_strategy is not None:
            self.deployment_strategy = str(self.deployment_strategy).lower().strip()
            if self.deployment_strategy not in ["recreate", "rolling", "blue_green"]:
                errors["deployment_strategy"] = "Strategy must be recreate, rolling, or blue_green"

        if self.restart_policy is not None:
            self.restart_policy = str(self.restart_policy).lower().strip()
            if self.restart_policy not in ["always", "on_failure", "never"]:
                errors["restart_policy"] = "Restart policy must be always, on_failure, or never"

        if self.rollback_enabled is not None and not isinstance(self.rollback_enabled, bool):
            errors["rollback_enabled"] = "Rollback enabled must be a boolean"

        if self.graceful_shutdown_timeout is not None:
            try:
                val = int(self.graceful_shutdown_timeout)
                if val <= 0:
                    errors["graceful_shutdown_timeout"] = "Graceful shutdown timeout must be greater than 0"
            except (ValueError, TypeError):
                errors["graceful_shutdown_timeout"] = "Graceful shutdown timeout must be an integer"

        if self.deployment_timeout is not None:
            try:
                val = int(self.deployment_timeout)
                if val <= 0:
                    errors["deployment_timeout"] = "Deployment timeout must be greater than 0"
            except (ValueError, TypeError):
                errors["deployment_timeout"] = "Deployment timeout must be an integer"

        if self.max_deployment_duration is not None:
            try:
                val = int(self.max_deployment_duration)
                if val <= 0:
                    errors["max_deployment_duration"] = "Max deployment duration must be greater than 0"
            except (ValueError, TypeError):
                errors["max_deployment_duration"] = "Max deployment duration must be an integer"

        # Max deployment duration > deployment timeout check
        if self.max_deployment_duration is not None and self.deployment_timeout is not None:
            try:
                max_dur = int(self.max_deployment_duration)
                dep_timeout = int(self.deployment_timeout)
                if max_dur <= dep_timeout:
                    errors["max_deployment_duration"] = "Max deployment duration must be greater than deployment timeout"
            except (ValueError, TypeError):
                pass

        if self.cleanup_after_deploy is not None and not isinstance(self.cleanup_after_deploy, bool):
            errors["cleanup_after_deploy"] = "Cleanup after deploy must be a boolean"

        if self.retain_previous_releases is not None:
            try:
                val = int(self.retain_previous_releases)
                if val < 0:
                    errors["retain_previous_releases"] = "Retain previous releases must be greater than or equal to 0"
            except (ValueError, TypeError):
                errors["retain_previous_releases"] = "Retain previous releases must be an integer"

        if errors:
            raise ValidationError(errors)

class DeploymentPreferenceResponse:
    """
    Formats the DeploymentPreference details for API responses, including computed readiness.
    """
    @staticmethod
    def serialize(pref, readiness_report: dict) -> dict:
        return {
            "id": pref.id,
            "application_id": pref.application_id,
            "auto_deploy": pref.auto_deploy,
            "deployment_strategy": pref.deployment_strategy,
            "restart_policy": pref.restart_policy,
            "rollback_enabled": pref.rollback_enabled,
            "graceful_shutdown_timeout": pref.graceful_shutdown_timeout,
            "max_deployment_duration": pref.max_deployment_duration,
            "deployment_timeout": pref.deployment_timeout,
            "cleanup_after_deploy": pref.cleanup_after_deploy,
            "retain_previous_releases": pref.retain_previous_releases,
            "deployment_preference_ready": readiness_report.get("deployment_preference_ready", False),
            "warnings": readiness_report.get("warnings", []),
            "errors": readiness_report.get("errors", []),
            "recommendations": readiness_report.get("recommendations", []),
            "created_at": pref.created_at.isoformat() if pref.created_at else None,
            "updated_at": pref.updated_at.isoformat() if pref.updated_at else None
        }
