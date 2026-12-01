import re
from schemas.auth import ValidationError

class BuildConfigurationUpdateRequest:
    """
    Validates request payload for updating or overriding Build Configuration.
    """
    def __init__(self, data: dict):
        self.runtime = data.get("runtime")
        self.runtime_version = data.get("runtime_version")
        self.build_command = data.get("build_command")
        self.run_command = data.get("run_command")
        self.install_command = data.get("install_command")
        self.dockerfile_path = data.get("dockerfile_path")
        self.root_directory = data.get("root_directory")
        self.healthcheck_path = data.get("healthcheck_path")
        self.healthcheck_port = data.get("healthcheck_port")
        self.exposed_port = data.get("exposed_port")
        self.environment = data.get("environment")

    def validate(self):
        errors = {}
        
        # Numeric checks
        if self.exposed_port is not None:
            try:
                port = int(self.exposed_port)
                if port < 1 or port > 65535:
                    errors["exposed_port"] = "Port must be between 1 and 65535"
            except ValueError:
                errors["exposed_port"] = "Port must be an integer"

        if self.healthcheck_port is not None:
            try:
                port = int(self.healthcheck_port)
                if port < 1 or port > 65535:
                    errors["healthcheck_port"] = "Port must be between 1 and 65535"
            except ValueError:
                errors["healthcheck_port"] = "Port must be an integer"

        # Path formats check
        if self.healthcheck_path is not None:
            self.healthcheck_path = str(self.healthcheck_path).strip()
            if not self.healthcheck_path.startswith("/"):
                errors["healthcheck_path"] = "Healthcheck path must start with '/'"

        if errors:
            raise ValidationError(errors)

class BuildConfigurationResponse:
    """
    Formats the BuildConfiguration details for API responses, including computed readiness.
    """
    @staticmethod
    def serialize(config, repo=None) -> dict:
        # Computed repository readiness
        repo_ready = bool(
            repo is not None and
            repo.is_connected and
            repo.health == "healthy" and
            repo.current_branch is not None
        )
        
        # Computed build configuration readiness
        framework_supported = bool(config.framework in {"flask", "react", "node", "fastapi", "springboot", "docker", "custom"})
        runtime_known = bool(config.runtime is not None)
        run_command_available = bool(config.run_command is not None)
        healthcheck_available = bool(config.healthcheck_path is not None)

        build_readiness = bool(
            repo_ready and
            framework_supported and
            runtime_known and
            run_command_available and
            healthcheck_available
        )

        return {
            "id": config.id,
            "application_id": config.application_id,
            "runtime": config.runtime,
            "runtime_version": config.runtime_version,
            "framework": config.framework,
            "language": config.language,
            "build_system": config.build_system,
            "package_manager": config.package_manager,
            "build_command": config.build_command,
            "run_command": config.run_command,
            "install_command": config.install_command,
            "dockerfile_path": config.dockerfile_path,
            "root_directory": config.root_directory,
            "healthcheck_path": config.healthcheck_path,
            "healthcheck_port": config.healthcheck_port,
            "exposed_port": config.exposed_port,
            "environment": config.environment or {},
            "auto_detected": config.auto_detected,
            "is_customized": config.is_customized,
            "status": config.status,
            "confidence_score": getattr(config, "confidence_score", 1.0),
            "scan_report": getattr(config, "scan_report", None),
            "build_readiness": build_readiness,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None
        }
