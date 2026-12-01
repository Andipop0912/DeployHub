from sqlalchemy.orm import Session
from app.models import HealthCheckConfiguration, Application, BuildConfiguration
from services.repository_service import RepositoryService
from schemas.auth import ValidationError

# Suggested endpoints based on frameworks
FRAMEWORK_ENDPOINTS = {
    "flask": "/health",
    "fastapi": "/health",
    "express": "/health",
    "django": "/health",
    "springboot": "/actuator/health",
    "laravel": "/up"
}

class HealthCheckConfigurationService:
    """
    Service layer for Health Check Configuration.
    Handles defaults generation, updates, validation, dynamic readiness, and ownership validation.
    """

    @staticmethod
    def get_or_create_config(db: Session, app_id: int, owner_id: int) -> HealthCheckConfiguration:
        """
        Retrieves the HealthCheckConfiguration for an Application. If it doesn't exist,
        creates one automatically using auto-detected default values.
        """
        # Verifies application exists and user owns it
        RepositoryService.verify_ownership(db, app_id, owner_id)

        config = db.query(HealthCheckConfiguration).filter(
            HealthCheckConfiguration.application_id == app_id
        ).first()

        if not config:
            config = HealthCheckConfigurationService.detect_config(db, app_id, owner_id)

        return config

    @staticmethod
    def detect_config(db: Session, app_id: int, owner_id: int) -> HealthCheckConfiguration:
        """
        Detects health check configuration defaults based on application framework.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)

        # Look up build configuration to see the framework
        build_config = db.query(BuildConfiguration).filter(
            BuildConfiguration.application_id == app_id
        ).first()

        framework_name = None
        if build_config and build_config.framework:
            framework_name = build_config.framework.lower().strip()
        else:
            # Fall back to application level framework
            app = db.query(Application).filter(Application.id == app_id).first()
            if app and app.framework:
                framework_name = app.framework.lower().strip()

        # Suggest endpoint based on framework, default to /health
        suggested_endpoint = "/health"
        if framework_name in FRAMEWORK_ENDPOINTS:
            suggested_endpoint = FRAMEWORK_ENDPOINTS[framework_name]

        config = db.query(HealthCheckConfiguration).filter(
            HealthCheckConfiguration.application_id == app_id
        ).first()

        if not config:
            config = HealthCheckConfiguration(
                application_id=app_id,
                enabled=True,
                endpoint=suggested_endpoint,
                method="GET",
                expected_status=200,
                interval_seconds=30,
                timeout_seconds=5,
                retry_count=3,
                success_threshold=1,
                failure_threshold=3
            )
            db.add(config)
        else:
            config.endpoint = suggested_endpoint
            config.method = "GET"
            config.expected_status = 200
            config.interval_seconds = 30
            config.timeout_seconds = 5
            config.retry_count = 3
            config.success_threshold = 1
            config.failure_threshold = 3

        db.commit()
        db.refresh(config)
        return config

    @staticmethod
    def update_config(db: Session, app_id: int, owner_id: int, data: dict) -> HealthCheckConfiguration:
        """
        Validates and updates the HealthCheckConfiguration for an Application.
        """
        config = HealthCheckConfigurationService.get_or_create_config(db, app_id, owner_id)

        fields = [
            "enabled", "endpoint", "method", "expected_status",
            "interval_seconds", "timeout_seconds", "retry_count",
            "success_threshold", "failure_threshold"
        ]

        # Apply update
        for field in fields:
            if field in data:
                val = data[field]
                if field == "endpoint" and val is not None:
                    val = str(val).strip()
                elif field == "method" and val is not None:
                    val = str(val).upper().strip()
                elif field in ["expected_status", "interval_seconds", "timeout_seconds", "retry_count", "success_threshold", "failure_threshold"] and val is not None:
                    val = int(val)
                setattr(config, field, val)

        db.commit()
        db.refresh(config)
        return config

    @staticmethod
    def compute_health_readiness(config: HealthCheckConfiguration) -> dict:
        """
        Computes the dynamic health readiness report.
        """
        errors = []
        warnings = []
        recommendations = []

        # Enabled check
        if not config.enabled:
            errors.append("Health check is disabled.")
            recommendations.append("Enable health checks to verify application start after deployment.")

        # Endpoint check
        if not config.endpoint or not config.endpoint.startswith("/"):
            errors.append("Health check endpoint must be configured and start with '/'.")
        
        # Method check
        if config.method not in ["GET", "HEAD"]:
            errors.append("HTTP method must be GET or HEAD.")

        # Expected status check
        if not config.expected_status or config.expected_status < 100 or config.expected_status > 599:
            errors.append("Expected status code must be between 100 and 599.")

        # Interval check
        if not config.interval_seconds or config.interval_seconds <= 0:
            errors.append("Interval must be greater than 0.")

        # Timeout check
        if not config.timeout_seconds or config.timeout_seconds <= 0:
            errors.append("Timeout must be greater than 0.")

        # Timeout < Interval check
        if config.interval_seconds and config.timeout_seconds:
            if config.timeout_seconds >= config.interval_seconds:
                errors.append("Timeout must be less than Interval.")

        # Retry count check
        if config.retry_count is None or config.retry_count < 0:
            errors.append("Retry count must be greater than or equal to 0.")

        # Success threshold check
        if not config.success_threshold or config.success_threshold < 1:
            errors.append("Success threshold must be greater than or equal to 1.")

        # Failure threshold check
        if not config.failure_threshold or config.failure_threshold < 1:
            errors.append("Failure threshold must be greater than or equal to 1.")

        # Recommendations and Warnings
        if config.interval_seconds and config.interval_seconds < 10:
            warnings.append("Interval is set to less than 10 seconds. This might load the application heavily.")
            recommendations.append("Increase interval to 10 seconds or more to reduce health check request frequency.")

        if config.retry_count and config.retry_count > 10:
            warnings.append("High retry count configured.")
            recommendations.append("Reduce retry count to avoid delayed deployment failure notifications.")

        health_ready = len(errors) == 0

        return {
            "health_ready": health_ready,
            "errors": errors,
            "warnings": warnings,
            "recommendations": recommendations
        }
