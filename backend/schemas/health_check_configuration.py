from schemas.auth import ValidationError

class HealthCheckConfigurationUpdateRequest:
    """
    Validates request payload for updating Health Check Configuration.
    """
    def __init__(self, data: dict):
        self.enabled = data.get("enabled")
        self.endpoint = data.get("endpoint")
        self.method = data.get("method")
        self.expected_status = data.get("expected_status")
        self.interval_seconds = data.get("interval_seconds")
        self.timeout_seconds = data.get("timeout_seconds")
        self.retry_count = data.get("retry_count")
        self.success_threshold = data.get("success_threshold")
        self.failure_threshold = data.get("failure_threshold")

    def validate(self):
        errors = {}

        if self.enabled is not None and not isinstance(self.enabled, bool):
            errors["enabled"] = "Enabled must be a boolean"

        if self.endpoint is not None:
            self.endpoint = str(self.endpoint).strip()
            if not self.endpoint.startswith("/"):
                errors["endpoint"] = "Endpoint must start with '/'"

        if self.method is not None:
            self.method = str(self.method).upper().strip()
            if self.method not in ["GET", "HEAD"]:
                errors["method"] = "Method must be GET or HEAD"

        if self.expected_status is not None:
            try:
                status = int(self.expected_status)
                if status < 100 or status > 599:
                    errors["expected_status"] = "Expected status must be between 100 and 599"
            except (ValueError, TypeError):
                errors["expected_status"] = "Expected status must be an integer"

        if self.interval_seconds is not None:
            try:
                interval = int(self.interval_seconds)
                if interval <= 0:
                    errors["interval_seconds"] = "Interval must be greater than 0"
            except (ValueError, TypeError):
                errors["interval_seconds"] = "Interval must be an integer"

        if self.timeout_seconds is not None:
            try:
                timeout = int(self.timeout_seconds)
                if timeout <= 0:
                    errors["timeout_seconds"] = "Timeout must be greater than 0"
            except (ValueError, TypeError):
                errors["timeout_seconds"] = "Timeout must be an integer"

        # Compare Timeout and Interval if both are valid/available
        if self.interval_seconds is not None and self.timeout_seconds is not None:
            try:
                interval = int(self.interval_seconds)
                timeout = int(self.timeout_seconds)
                if interval > 0 and timeout > 0 and timeout >= interval:
                    errors["timeout_seconds"] = "Timeout must be less than Interval"
            except (ValueError, TypeError):
                pass

        if self.retry_count is not None:
            try:
                retries = int(self.retry_count)
                if retries < 0:
                    errors["retry_count"] = "Retry count must be greater than or equal to 0"
            except (ValueError, TypeError):
                errors["retry_count"] = "Retry count must be an integer"

        if self.success_threshold is not None:
            try:
                success = int(self.success_threshold)
                if success < 1:
                    errors["success_threshold"] = "Success threshold must be greater than or equal to 1"
            except (ValueError, TypeError):
                errors["success_threshold"] = "Success threshold must be an integer"

        if self.failure_threshold is not None:
            try:
                failure = int(self.failure_threshold)
                if failure < 1:
                    errors["failure_threshold"] = "Failure threshold must be greater than or equal to 1"
            except (ValueError, TypeError):
                errors["failure_threshold"] = "Failure threshold must be an integer"

        if errors:
            raise ValidationError(errors)

class HealthCheckConfigurationResponse:
    """
    Formats the HealthCheckConfiguration details for API responses, including computed readiness.
    """
    @staticmethod
    def serialize(config, readiness_report: dict) -> dict:
        return {
            "id": config.id,
            "application_id": config.application_id,
            "enabled": config.enabled,
            "endpoint": config.endpoint,
            "method": config.method,
            "expected_status": config.expected_status,
            "interval_seconds": config.interval_seconds,
            "timeout_seconds": config.timeout_seconds,
            "retry_count": config.retry_count,
            "success_threshold": config.success_threshold,
            "failure_threshold": config.failure_threshold,
            "health_ready": readiness_report.get("health_ready", False),
            "warnings": readiness_report.get("warnings", []),
            "errors": readiness_report.get("errors", []),
            "recommendations": readiness_report.get("recommendations", []),
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None
        }
