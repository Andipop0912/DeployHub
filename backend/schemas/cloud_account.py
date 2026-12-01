import json
from schemas.auth import ValidationError

class CloudAccountConnectRequest:
    """
    Validates cloud account connection payload.
    Supports ACCESS_KEY and ASSUME_ROLE methods dynamically.
    """
    def __init__(self, data: dict):
        self.provider = data.get("provider", "aws")
        self.account_name = data.get("account_name")
        self.authentication_method = data.get("authentication_method", "ACCESS_KEY")
        self.default_region = data.get("default_region", "ap-south-1")

        # Access Key Parameters
        self.aws_access_key_id = data.get("aws_access_key_id") or data.get("access_key")
        self.aws_secret_access_key = data.get("aws_secret_access_key") or data.get("secret_key")
        self.aws_session_token = data.get("aws_session_token") or data.get("session_token")

        # Assume Role Parameters
        self.role_arn = data.get("role_arn")
        self.external_id = data.get("external_id")
        self.role_session_name = data.get("role_session_name", "DeployHub-Session")

        # Generic metadata
        self.provider_metadata = data.get("provider_metadata", {})

    def validate(self):
        errors = {}

        if not self.account_name:
            errors["account_name"] = "Account name is required"
        else:
            self.account_name = str(self.account_name).strip()
            if len(self.account_name) < 3 or len(self.account_name) > 100:
                errors["account_name"] = "Account name must be between 3 and 100 characters"

        if self.authentication_method not in {"ACCESS_KEY", "ASSUME_ROLE"}:
            errors["authentication_method"] = "Invalid authentication method. Must be ACCESS_KEY or ASSUME_ROLE."

        # ACCESS_KEY validation
        if self.authentication_method == "ACCESS_KEY":
            if not self.aws_access_key_id:
                errors["aws_access_key_id"] = "AWS Access Key ID is required for ACCESS_KEY authentication method"
            if not self.aws_secret_access_key:
                errors["aws_secret_access_key"] = "AWS Secret Access Key is required for ACCESS_KEY authentication method"

        # ASSUME_ROLE validation
        if self.authentication_method == "ASSUME_ROLE":
            if not self.role_arn:
                errors["role_arn"] = "Role ARN is required for ASSUME_ROLE authentication method"

        if not self.default_region:
            errors["default_region"] = "Default region is required"

        if errors:
            raise ValidationError(errors)


class CloudAccountUpdateRequest:
    """
    Validates cloud account update payload.
    """
    def __init__(self, data: dict):
        self.account_name = data.get("account_name")
        self.default_region = data.get("default_region")
        self.provider_metadata = data.get("provider_metadata")

    def validate(self):
        errors = {}

        if self.account_name is not None:
            self.account_name = str(self.account_name).strip()
            if len(self.account_name) < 3 or len(self.account_name) > 100:
                errors["account_name"] = "Account name must be between 3 and 100 characters"

        if errors:
            raise ValidationError(errors)


class CloudAccountResponse:
    """
    Serializes a CloudAccount database object, omitting secret credentials.
    Includes metadata, authentication methods, rotation timestamps, and audit metrics.
    """
    @staticmethod
    def serialize(account) -> dict:
        metadata_dict = {}
        if account.provider_metadata:
            try:
                metadata_dict = json.loads(account.provider_metadata)
            except Exception:
                pass

        return {
            "id": account.id,
            "provider": account.provider,
            "account_name": account.account_name,
            "authentication_method": account.authentication_method,
            "aws_access_key_id": account.aws_access_key_id,
            "default_region": account.default_region,
            "is_default": getattr(account, "is_default", False),
            "account_id": account.account_id,
            "arn": account.arn,
            "identity_name": account.identity_name,
            "status": account.status,
            "credential_version": account.credential_version,
            "encryption_key_version": account.encryption_key_version,
            "provider_metadata": metadata_dict,
            "last_validated_at": account.last_validated_at.isoformat() if account.last_validated_at else None,
            "last_used_at": account.last_used_at.isoformat() if account.last_used_at else None,
            "rotated_at": account.rotated_at.isoformat() if account.rotated_at else None,
            "created_at": account.created_at.isoformat() if account.created_at else None,
            "updated_at": account.updated_at.isoformat() if account.updated_at else None
        }
