import re
from schemas.auth import ValidationError

class RuntimeConfigurationUpdateRequest:
    """
    Validates request payload for updating or overriding Runtime Configuration.
    """
    def __init__(self, data: dict):
        self.port = data.get("port")
        self.workers = data.get("workers")
        self.startup_timeout = data.get("startup_timeout")
        self.shutdown_timeout = data.get("shutdown_timeout")
        self.working_directory = data.get("working_directory")
        self.startup_file = data.get("startup_file")
        self.startup_arguments = data.get("startup_arguments")

    def validate(self):
        errors = {}

        if self.port is not None:
            try:
                p = int(self.port)
                if p < 1 or p > 65535:
                    errors["port"] = "Port must be between 1 and 65535"
            except ValueError:
                errors["port"] = "Port must be an integer"

        if self.workers is not None:
            try:
                w = int(self.workers)
                if w < 1:
                    errors["workers"] = "Workers must be greater than or equal to 1"
            except ValueError:
                errors["workers"] = "Workers must be an integer"

        if self.startup_timeout is not None:
            try:
                st = int(self.startup_timeout)
                if st <= 0:
                    errors["startup_timeout"] = "Startup timeout must be greater than 0"
            except ValueError:
                errors["startup_timeout"] = "Startup timeout must be an integer"

        if self.shutdown_timeout is not None:
            try:
                sd = int(self.shutdown_timeout)
                if sd <= 0:
                    errors["shutdown_timeout"] = "Shutdown timeout must be greater than 0"
            except ValueError:
                errors["shutdown_timeout"] = "Shutdown timeout must be an integer"

        if self.working_directory is not None:
            self.working_directory = str(self.working_directory).strip()
            # Simple format check (Linux style absolute path or standard folder format)
            if not (self.working_directory.startswith("/") or re.match(r"^[a-zA-Z]:\\", self.working_directory)):
                errors["working_directory"] = "Working directory must be an absolute path (e.g. /app or C:\\app)"

        if errors:
            raise ValidationError(errors)

class RuntimeConfigurationResponse:
    """
    Formats the RuntimeConfiguration details for API responses, including computed readiness.
    """
    @staticmethod
    def serialize(config, build_ready: bool = False) -> dict:
        # Computed runtime readiness
        runtime_ready = bool(
            config.runtime is not None and
            config.port is not None and config.port >= 1 and config.port <= 65535 and
            config.startup_file is not None and
            config.working_directory is not None and
            build_ready
        )

        return {
            "id": config.id,
            "application_id": config.application_id,
            "runtime": config.runtime,
            "runtime_version": config.runtime_version,
            "host": config.host,
            "port": config.port,
            "workers": config.workers,
            "startup_timeout": config.startup_timeout,
            "shutdown_timeout": config.shutdown_timeout,
            "working_directory": config.working_directory,
            "startup_file": config.startup_file,
            "startup_arguments": config.startup_arguments,
            "auto_detected": config.auto_detected,
            "is_customized": config.is_customized,
            "runtime_ready": runtime_ready,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None
        }
