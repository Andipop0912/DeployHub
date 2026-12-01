from sqlalchemy.orm import Session
from app.models import EnvironmentVariable, Application, BuildConfiguration
from services.repository_service import RepositoryService
from services.build_configuration_service import BuildConfigurationService
from schemas.auth import ValidationError

class EnvironmentVariableService:
    """
    Service layer managing Environment Variables CRUD, secret masking extraction,
    auto defaults generation, and configuration readiness reports.
    """

    @staticmethod
    def create_variable(db: Session, app_id: int, owner_id: int, key: str, value: str | None = None,
                        description: str | None = None, is_secret: bool = False,
                        is_required: bool = False, category: str = "custom") -> EnvironmentVariable:
        """
        Creates a new environment variable after verifying ownership and checking duplicates.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)

        # Enforce key uniqueness within the same Application
        existing = db.query(EnvironmentVariable).filter(
            EnvironmentVariable.application_id == app_id,
            EnvironmentVariable.key == key
        ).first()
        if existing:
            raise ValidationError({"key": f"Environment variable with key '{key}' already exists"})

        var = EnvironmentVariable(
            application_id=app_id,
            key=key,
            value=value,
            description=description,
            is_secret=is_secret,
            is_required=is_required,
            category=category
        )
        db.add(var)
        db.commit()
        db.refresh(var)
        return var

    @staticmethod
    def get_variable(db: Session, app_id: int, owner_id: int, var_id: int) -> EnvironmentVariable:
        """
        Retrieves a single environment variable, verifying ownership.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)
        var = db.query(EnvironmentVariable).filter(
            EnvironmentVariable.id == var_id,
            EnvironmentVariable.application_id == app_id
        ).first()
        if not var:
            raise ValidationError({"variable": "Environment variable not found"})
        return var

    @staticmethod
    def update_variable(db: Session, app_id: int, owner_id: int, var_id: int, data: dict) -> EnvironmentVariable:
        """
        Updates an existing environment variable.
        """
        var = EnvironmentVariableService.get_variable(db, app_id, owner_id, var_id)

        new_key = data.get("key")
        if new_key and new_key != var.key:
            # Check duplicates for the new key
            existing = db.query(EnvironmentVariable).filter(
                EnvironmentVariable.application_id == app_id,
                EnvironmentVariable.key == new_key,
                EnvironmentVariable.id != var_id
            ).first()
            if existing:
                raise ValidationError({"key": f"Environment variable with key '{new_key}' already exists"})
            var.key = new_key

        fields = ["value", "description", "is_secret", "is_required", "category"]
        for f in fields:
            if f in data:
                setattr(var, f, data[f])

        db.commit()
        db.refresh(var)
        return var

    @staticmethod
    def delete_variable(db: Session, app_id: int, owner_id: int, var_id: int) -> bool:
        """
        Deletes an environment variable, returning True if succeeded.
        """
        var = EnvironmentVariableService.get_variable(db, app_id, owner_id, var_id)
        db.delete(var)
        db.commit()
        return True

    @staticmethod
    def list_variables(db: Session, app_id: int, owner_id: int) -> list[EnvironmentVariable]:
        """
        Lists all environment variables connected to an Application.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)
        return db.query(EnvironmentVariable).filter(EnvironmentVariable.application_id == app_id).all()

    @staticmethod
    def generate_defaults(db: Session, app_id: int, owner_id: int) -> list[EnvironmentVariable]:
        """
        Populates default placeholder environment variables based on the framework.
        """
        RepositoryService.verify_ownership(db, app_id, owner_id)
        
        # Determine framework via build configuration
        build_config, _ = BuildConfigurationService.get_build_config(db, app_id, owner_id)
        framework = build_config.framework or "custom"

        defaults = []
        if framework == "flask":
            defaults = [
                {"key": "SECRET_KEY", "value": None, "description": "Flask secret key for sessions", "is_secret": True, "is_required": True, "category": "authentication"},
                {"key": "PORT", "value": "5000", "description": "Application listening port", "is_secret": False, "is_required": False, "category": "runtime"}
            ]
        elif framework == "node":
            defaults = [
                {"key": "PORT", "value": "3000", "description": "Node server listening port", "is_secret": False, "is_required": False, "category": "runtime"},
                {"key": "NODE_ENV", "value": "production", "description": "Node execution environment", "is_secret": False, "is_required": False, "category": "runtime"}
            ]
        elif framework == "react":
            defaults = [
                {"key": "REACT_APP_API_URL", "value": None, "description": "Backend api endpoint", "is_secret": False, "is_required": True, "category": "api"}
            ]

        created = []
        for default in defaults:
            # Check duplicate before creating
            existing = db.query(EnvironmentVariable).filter(
                EnvironmentVariable.application_id == app_id,
                EnvironmentVariable.key == default["key"]
            ).first()
            if not existing:
                var = EnvironmentVariable(
                    application_id=app_id,
                    key=default["key"],
                    value=default["value"],
                    description=default["description"],
                    is_secret=default["is_secret"],
                    is_required=default["is_required"],
                    category=default["category"]
                )
                db.add(var)
                created.append(var)

        if created:
            db.commit()
            for var in created:
                db.refresh(var)

        # Return full variables list
        return db.query(EnvironmentVariable).filter(EnvironmentVariable.application_id == app_id).all()

    @staticmethod
    def validate_environment(db: Session, app_id: int, owner_id: int) -> dict:
        """
        Dynamically computes environment configuration readiness reports.
        """
        variables = EnvironmentVariableService.list_variables(db, app_id, owner_id)

        report = {
            "environment_ready": False,
            "missing_variables": [],
            "warnings": [],
            "errors": [],
            "recommendations": []
        }

        # Validate required fields
        for var in variables:
            if var.is_required and (var.value is None or str(var.value).strip() == ""):
                report["missing_variables"].append(var.key)
                report["errors"].append(f"Required variable '{var.key}' is missing a value.")
                report["recommendations"].append(f"Configure a value for key '{var.key}' in the environment panel.")

        # Check warnings
        secret_warnings = [v.key for v in variables if v.is_secret and (v.value is None or len(str(v.value)) < 8)]
        if secret_warnings:
            report["warnings"].append(f"Secrets keys {', '.join(secret_warnings)} have short or empty values.")

        # If no missing variables, environment is ready
        report["environment_ready"] = (len(report["missing_variables"]) == 0)

        return report
