import re
import os
from schemas.auth import ValidationError

VALID_FRAMEWORKS = {"react", "node", "flask", "django", "fastapi", "springboot", "laravel", "docker", "custom"}
VALID_VISIBILITIES = {"private", "public"}
VALID_STATUSES = {"draft", "configured", "building", "deploying", "running", "stopped", "failed", "archived"}

class ApplicationCreateRequest:
    """
    Validates payload for creating a new Application.
    """
    def __init__(self, data: dict):
        self.name = data.get("name")
        self.description = data.get("description")
        self.repository_url = data.get("repository_url")
        self.default_branch = data.get("default_branch", "main")
        self.root_directory = data.get("root_directory")
        self.dockerfile_path = data.get("dockerfile_path")
        self.build_command = data.get("build_command")
        self.run_command = data.get("run_command")
        self.visibility = data.get("visibility", "private")
        self.framework = data.get("framework", "custom")

    def validate(self):
        errors = {}
        if not self.name:
            errors["name"] = "Application name is required"
        else:
            self.name = str(self.name).strip()
            if len(self.name) < 3 or len(self.name) > 100:
                errors["name"] = "Application name must be between 3 and 100 characters"
            elif not re.match(r"^[a-zA-Z0-9\s_-]+$", self.name):
                errors["name"] = "Application name can only contain alphanumeric characters, spaces, underscores, and hyphens"

        if not self.repository_url:
            errors["repository_url"] = "Repository URL is required"
        else:
            self.repository_url = str(self.repository_url).strip()
            is_valid_url = re.match(r"^(https?|git|ssh)://", self.repository_url)
            is_valid_local_path = os.path.exists(self.repository_url) or re.match(r"^[a-zA-Z]:\\", self.repository_url) or self.repository_url.startswith("/") or self.repository_url.startswith(".")
            if not (is_valid_url or is_valid_local_path):
                errors["repository_url"] = "Invalid repository URL or local path format"

        if self.default_branch:
            self.default_branch = str(self.default_branch).strip()
            if not re.match(r"^[a-zA-Z0-9_/.-]+$", self.default_branch):
                errors["default_branch"] = "Invalid branch name format"

        if self.framework and self.framework not in VALID_FRAMEWORKS:
            errors["framework"] = f"Invalid framework. Must be one of: {', '.join(VALID_FRAMEWORKS)}"

        if self.visibility and self.visibility not in VALID_VISIBILITIES:
            errors["visibility"] = f"Invalid visibility. Must be one of: {', '.join(VALID_VISIBILITIES)}"

        if self.description and len(str(self.description)) > 500:
            errors["description"] = "Description must not exceed 500 characters"

        if errors:
            raise ValidationError(errors)

class ApplicationUpdateRequest:
    """
    Validates payload for updating an existing Application.
    """
    def __init__(self, data: dict):
        self.name = data.get("name")
        self.description = data.get("description")
        self.repository_url = data.get("repository_url")
        self.default_branch = data.get("default_branch")
        self.root_directory = data.get("root_directory")
        self.dockerfile_path = data.get("dockerfile_path")
        self.build_command = data.get("build_command")
        self.run_command = data.get("run_command")
        self.visibility = data.get("visibility")
        self.framework = data.get("framework")
        self.status = data.get("status")

    def validate(self):
        errors = {}
        if self.name is not None:
            self.name = str(self.name).strip()
            if len(self.name) < 3 or len(self.name) > 100:
                errors["name"] = "Application name must be between 3 and 100 characters"
            elif not re.match(r"^[a-zA-Z0-9\s_-]+$", self.name):
                errors["name"] = "Application name can only contain alphanumeric characters, spaces, underscores, and hyphens"

        if self.repository_url is not None:
            self.repository_url = str(self.repository_url).strip()
            is_valid_url = re.match(r"^(https?|git|ssh)://", self.repository_url)
            is_valid_local_path = os.path.exists(self.repository_url) or re.match(r"^[a-zA-Z]:\\", self.repository_url) or self.repository_url.startswith("/") or self.repository_url.startswith(".")
            if not (is_valid_url or is_valid_local_path):
                errors["repository_url"] = "Invalid repository URL or local path format"

        if self.default_branch is not None:
            self.default_branch = str(self.default_branch).strip()
            if not re.match(r"^[a-zA-Z0-9_/.-]+$", self.default_branch):
                errors["default_branch"] = "Invalid branch name format"

        if self.framework is not None and self.framework not in VALID_FRAMEWORKS:
            errors["framework"] = f"Invalid framework. Must be one of: {', '.join(VALID_FRAMEWORKS)}"

        if self.visibility is not None and self.visibility not in VALID_VISIBILITIES:
            errors["visibility"] = f"Invalid visibility. Must be one of: {', '.join(VALID_VISIBILITIES)}"

        if self.status is not None and self.status not in VALID_STATUSES:
            errors["status"] = f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}"

        if self.description is not None and len(str(self.description)) > 500:
            errors["description"] = "Description must not exceed 500 characters"

        if errors:
            raise ValidationError(errors)

class ApplicationResponse:
    """
    Serializes a database Application object.
    """
    @staticmethod
    def serialize(app) -> dict:
        return {
            "id": app.id,
            "name": app.name,
            "slug": app.slug,
            "description": app.description,
            "framework": app.framework,
            "language": app.language,
            "repository_url": app.repository_url,
            "default_branch": app.default_branch,
            "root_directory": app.root_directory,
            "dockerfile_path": app.dockerfile_path,
            "build_command": app.build_command,
            "run_command": app.run_command,
            "status": app.status,
            "visibility": app.visibility,
            "owner_id": app.owner_id,
            "created_at": app.created_at.isoformat() if app.created_at else None,
            "updated_at": app.updated_at.isoformat() if app.updated_at else None
        }
