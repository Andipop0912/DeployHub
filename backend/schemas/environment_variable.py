import re
from schemas.auth import ValidationError

VALID_CATEGORIES = {
    "database", "authentication", "api", "runtime",
    "storage", "cache", "messaging", "cloud", "custom"
}

class EnvironmentVariableCreateRequest:
    """
    Validates request payload for creating an Environment Variable.
    """
    def __init__(self, data: dict):
        self.key = data.get("key")
        self.value = data.get("value")
        self.description = data.get("description")
        self.is_secret = data.get("is_secret", False)
        self.is_required = data.get("is_required", False)
        self.category = data.get("category", "custom")

    def validate(self):
        errors = {}

        if not self.key:
            errors["key"] = "Environment variable key is required"
        else:
            self.key = str(self.key).strip()
            # Standard env var key format: uppercase, numbers, underscores, starting with letter
            if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", self.key):
                errors["key"] = "Key must only contain alphanumeric characters and underscores, and cannot start with a number"

        if self.category not in VALID_CATEGORIES:
            errors["category"] = f"Invalid category. Must be one of: {', '.join(VALID_CATEGORIES)}"

        if self.description and len(str(self.description)) > 255:
            errors["description"] = "Description must not exceed 255 characters"

        if not isinstance(self.is_secret, bool):
            errors["is_secret"] = "is_secret must be a boolean"

        if not isinstance(self.is_required, bool):
            errors["is_required"] = "is_required must be a boolean"

        if errors:
            raise ValidationError(errors)

class EnvironmentVariableUpdateRequest:
    """
    Validates request payload for updating an Environment Variable.
    """
    def __init__(self, data: dict):
        self.key = data.get("key")
        self.value = data.get("value")
        self.description = data.get("description")
        self.is_secret = data.get("is_secret")
        self.is_required = data.get("is_required")
        self.category = data.get("category")

    def validate(self):
        errors = {}

        if self.key is not None:
            self.key = str(self.key).strip()
            if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", self.key):
                errors["key"] = "Key must only contain alphanumeric characters and underscores, and cannot start with a number"

        if self.category is not None and self.category not in VALID_CATEGORIES:
            errors["category"] = f"Invalid category. Must be one of: {', '.join(VALID_CATEGORIES)}"

        if self.description is not None and len(str(self.description)) > 255:
            errors["description"] = "Description must not exceed 255 characters"

        if self.is_secret is not None and not isinstance(self.is_secret, bool):
            errors["is_secret"] = "is_secret must be a boolean"

        if self.is_required is not None and not isinstance(self.is_required, bool):
            errors["is_required"] = "is_required must be a boolean"

        if errors:
            raise ValidationError(errors)

class EnvironmentVariableResponse:
    """
    Formats the EnvironmentVariable record for API responses, enforcing secret masking.
    """
    @staticmethod
    def serialize(var, reveal_secrets: bool = False) -> dict:
        val = var.value
        if var.is_secret and not reveal_secrets and val is not None:
            val = "********"

        return {
            "id": var.id,
            "application_id": var.application_id,
            "key": var.key,
            "value": val,
            "description": var.description,
            "is_secret": var.is_secret,
            "is_required": var.is_required,
            "category": var.category,
            "created_at": var.created_at.isoformat() if var.created_at else None,
            "updated_at": var.updated_at.isoformat() if var.updated_at else None
        }
