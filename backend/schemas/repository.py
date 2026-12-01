import re
from schemas.auth import ValidationError

VALID_PROVIDERS = {"github", "gitlab", "bitbucket", "azure"}

class RepositoryConnectRequest:
    """
    Validates request payload to connect a Git repository.
    """
    def __init__(self, data: dict):
        self.repository_url = data.get("repository_url")
        self.provider = data.get("provider", "github")
        self.default_branch = data.get("default_branch", "main")
        self.sync_strategy = data.get("sync_strategy", "manual")

    def validate(self):
        errors = {}
        if not self.repository_url:
            errors["repository_url"] = "Repository URL is required"
        else:
            self.repository_url = str(self.repository_url).strip()
            if self.provider == "github":
                is_valid = re.match(r"^(https://github\.com/|git@github\.com:)[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+(\.git)?$", self.repository_url)
                if not is_valid:
                    errors["repository_url"] = "Invalid GitHub repository URL format. Must match https://github.com/owner/repo"

        if self.provider not in VALID_PROVIDERS:
            errors["provider"] = f"Unsupported provider. Supported providers: {', '.join(VALID_PROVIDERS)}"
        elif self.provider != "github":
            errors["provider"] = "Only GitHub provider is currently supported"

        if self.sync_strategy not in {"manual", "scheduled", "webhook"}:
            errors["sync_strategy"] = "Sync strategy must be 'manual', 'scheduled', or 'webhook'"

        if errors:
            raise ValidationError(errors)

class RepositoryUpdateRequest:
    """
    Validates branch switching or state changes on a repository.
    """
    def __init__(self, data: dict):
        self.current_branch = data.get("current_branch")
        self.status = data.get("status")
        self.health = data.get("health")
        self.sync_strategy = data.get("sync_strategy")

    def validate(self):
        errors = {}
        if self.current_branch is not None:
            self.current_branch = str(self.current_branch).strip()
            if not re.match(r"^[a-zA-Z0-9_/.-]+$", self.current_branch):
                errors["current_branch"] = "Invalid branch name format"

        if self.health is not None:
            valid_healths = {"healthy", "unreachable", "authentication_failed", "repository_deleted", "rate_limited", "unknown"}
            if self.health not in valid_healths:
                errors["health"] = f"Invalid health status. Must be one of: {', '.join(valid_healths)}"

        if self.sync_strategy is not None:
            if self.sync_strategy not in {"manual", "scheduled", "webhook"}:
                errors["sync_strategy"] = "Sync strategy must be 'manual', 'scheduled', or 'webhook'"
                
        if errors:
            raise ValidationError(errors)

class RepositoryResponse:
    """
    Formats the Repository record for API responses.
    """
    @staticmethod
    def serialize(repo) -> dict:
        # Computed readiness: True only if connected, healthy, framework/language/commit metadata present
        deployment_ready = bool(
            repo.is_connected and
            repo.health == "healthy" and
            repo.framework is not None and
            repo.language is not None and
            repo.last_commit_hash is not None and
            repo.current_branch is not None
        )
        return {
            "id": repo.id,
            "application_id": repo.application_id,
            "provider": repo.provider,
            "repository_owner": repo.repository_owner,
            "repository_name": repo.repository_name,
            "repository_url": repo.repository_url,
            "clone_url": repo.clone_url,
            "default_branch": repo.default_branch,
            "current_branch": repo.current_branch,
            "visibility": repo.visibility,
            "language": repo.language,
            "framework": repo.framework,
            "default_build_system": repo.default_build_system,
            "default_package_manager": repo.default_package_manager,
            "last_commit_hash": repo.last_commit_hash,
            "last_commit_message": repo.last_commit_message,
            "last_commit_author": repo.last_commit_author,
            "last_commit_date": repo.last_commit_date.isoformat() if repo.last_commit_date else None,
            "status": repo.status,
            "health": repo.health,
            "is_connected": repo.is_connected,
            "last_synced_at": repo.last_synced_at.isoformat() if repo.last_synced_at else None,
            "sync_strategy": repo.sync_strategy,
            "deployment_ready": deployment_ready,
            "created_at": repo.created_at.isoformat() if repo.created_at else None,
            "updated_at": repo.updated_at.isoformat() if repo.updated_at else None
        }
