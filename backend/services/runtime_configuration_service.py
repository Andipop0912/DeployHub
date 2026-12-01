from sqlalchemy.orm import Session
from app.models import RuntimeConfiguration, BuildConfiguration, Repository, Application
from services.repository_service import RepositoryService
from services.build_configuration_service import BuildConfigurationService
from schemas.auth import ValidationError

RUNTIME_DEFAULTS = {
    "flask": {
        "runtime": "python",
        "runtime_version": "3.12",
        "port": 5000,
        "working_directory": "/app",
        "startup_file": "app.py",
        "startup_arguments": ""
    },
    "fastapi": {
        "runtime": "python",
        "runtime_version": "3.12",
        "port": 8000,
        "working_directory": "/app",
        "startup_file": "main.py",
        "startup_arguments": ""
    },
    "react": {
        "runtime": "node",
        "runtime_version": "20.x",
        "port": 3000,
        "working_directory": "/app",
        "startup_file": "serve",
        "startup_arguments": ""
    },
    "node": {
        "runtime": "node",
        "runtime_version": "20.x",
        "port": 3000,
        "working_directory": "/app",
        "startup_file": "server.js",
        "startup_arguments": ""
    },
    "springboot": {
        "runtime": "java",
        "runtime_version": "17",
        "port": 8080,
        "working_directory": "/app",
        "startup_file": "target/*.jar",
        "startup_arguments": ""
    },
    "docker": {
        "runtime": "docker",
        "runtime_version": None,
        "port": 80,
        "working_directory": "/app",
        "startup_file": "Dockerfile",
        "startup_arguments": ""
    },
    "custom": {
        "runtime": "custom",
        "runtime_version": None,
        "port": 8000,
        "working_directory": "/app",
        "startup_file": "app.py",
        "startup_arguments": ""
    }
}

SUPPORTED_RUNTIMES = {"python", "node", "java", "docker", "custom", "dotnet", "go", "php"}

class RuntimeConfigurationService:
    """
    Manages execution details, automatic defaults detection, customized overrides,
    and validation reports for the Application Runtime stage.
    """

    @staticmethod
    def get_runtime_config(db: Session, app_id: int, owner_id: int) -> tuple[RuntimeConfiguration, bool]:
        """
        Gets the existing RuntimeConfiguration or automatically triggers auto-detection.
        Returns the config and the build configuration readiness flag.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)
        
        # Check Build config readiness
        from services.build_configuration_service import BuildConfigurationService
        build_config, repo = BuildConfigurationService.get_build_config(db, app_id, owner_id)
        
        # Calculate build readiness
        from schemas.build_configuration import BuildConfigurationResponse
        serialized_build = BuildConfigurationResponse.serialize(build_config, repo)
        build_ready = serialized_build.get("build_readiness", False)

        config = db.query(RuntimeConfiguration).filter(RuntimeConfiguration.application_id == app_id).first()
        if not config:
            config = RuntimeConfigurationService.detect_runtime_config(db, app_id, owner_id)

        return config, build_ready

    @staticmethod
    def detect_runtime_config(db: Session, app_id: int, owner_id: int) -> RuntimeConfiguration:
        """
        Detects default runtime parameters based on the Build Configuration framework.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)
        
        # Fetch Build configuration (forces its auto-detect if missing)
        build_config, _ = BuildConfigurationService.get_build_config(db, app_id, owner_id)
        framework = build_config.framework or "custom"

        defaults = RUNTIME_DEFAULTS.get(framework, RUNTIME_DEFAULTS["custom"])

        config = db.query(RuntimeConfiguration).filter(RuntimeConfiguration.application_id == app_id).first()
        if not config:
            config = RuntimeConfiguration(application_id=app_id)
            db.add(config)

        # Apply detected default configurations
        config.runtime = defaults["runtime"]
        config.runtime_version = defaults["runtime_version"]
        
        # Reuse build config ports if set
        config.port = build_config.exposed_port or defaults["port"]
        
        config.host = "0.0.0.0"
        config.workers = 1
        config.startup_timeout = 60
        config.shutdown_timeout = 30
        config.working_directory = defaults["working_directory"]
        config.startup_file = defaults["startup_file"]
        config.startup_arguments = defaults["startup_arguments"]
        
        config.auto_detected = True
        config.is_customized = False

        db.commit()
        db.refresh(config)
        return config

    @staticmethod
    def update_runtime_config(db: Session, app_id: int, owner_id: int, data: dict) -> tuple[RuntimeConfiguration, bool]:
        """
        Updates the runtime config with custom overrides.
        """
        config, build_ready = RuntimeConfigurationService.get_runtime_config(db, app_id, owner_id)

        fields = [
            "port", "workers", "startup_timeout", "shutdown_timeout",
            "working_directory", "startup_file", "startup_arguments"
        ]

        updated_any = False
        for f in fields:
            if f in data:
                setattr(config, f, data[f])
                updated_any = True

        if updated_any:
            config.is_customized = True
            config.auto_detected = False

        db.commit()
        db.refresh(config)
        return config, build_ready

    @staticmethod
    def validate_runtime_config(db: Session, app_id: int, owner_id: int) -> dict:
        """
        Generates granular runtime configuration diagnostics.
        """
        config, build_ready = RuntimeConfigurationService.get_runtime_config(db, app_id, owner_id)

        report = {
            "checks": {
                "runtime_detected": False,
                "runtime_supported": False,
                "port_valid": False,
                "startup_file_configured": False,
                "working_directory_configured": False,
                "build_ready": build_ready,
                "runtime_ready": False
            },
            "warnings": [],
            "errors": [],
            "recommendations": []
        }

        # 1. Runtime checks
        if config.runtime:
            report["checks"]["runtime_detected"] = True
            if config.runtime in SUPPORTED_RUNTIMES:
                report["checks"]["runtime_supported"] = True
            else:
                report["errors"].append(f"Runtime '{config.runtime}' is not natively supported.")
        else:
            report["errors"].append("Runtime is missing.")
            report["recommendations"].append("Re-trigger auto-detection or configure your framework.")

        # 2. Port checks
        if config.port and 1 <= config.port <= 65535:
            report["checks"]["port_valid"] = True
        else:
            report["errors"].append(f"Port '{config.port}' is out of range.")

        # 3. Startup details
        if config.startup_file:
            report["checks"]["startup_file_configured"] = True
        else:
            report["errors"].append("Startup file is missing.")

        if config.working_directory:
            report["checks"]["working_directory_configured"] = True
        else:
            report["errors"].append("Working directory is missing.")

        # 4. Warnings and recommendations
        if config.workers and config.workers > 16:
            report["warnings"].append(f"High worker count ({config.workers}) requested.")
            report["recommendations"].append("Consider scaling horizontal server nodes rather than overloading a single instance.")

        if config.startup_timeout and config.startup_timeout > 300:
            report["warnings"].append("Startup timeout is set to more than 5 minutes.")

        # 5. Computed runtime readiness
        report["checks"]["runtime_ready"] = bool(
            report["checks"]["runtime_detected"] and
            report["checks"]["runtime_supported"] and
            report["checks"]["port_valid"] and
            report["checks"]["startup_file_configured"] and
            report["checks"]["working_directory_configured"] and
            build_ready
        )

        return report
