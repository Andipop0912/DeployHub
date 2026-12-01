from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, backref
from sqlalchemy.sql import func
from app.db.base import Base

class CloudAccount(Base):
    """
    SQLAlchemy CloudAccount Model for DeployHub V2.
    Stores cloud provider connection credentials (encrypted) and validation state.
    Supports both legacy AWS Access Keys and production-grade AWS IAM AssumeRole.
    Designed to be provider-agnostic.
    """
    __tablename__ = "cloud_accounts"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the cloud account"
    )
    owner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        comment="Reference ID of the User who owns this cloud account"
    )
    provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="aws",
        server_default="aws",
        comment="Cloud provider name (e.g. aws, gcp, azure)"
    )
    account_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Human-readable label for the cloud account"
    )
    default_region: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="ap-south-1",
        server_default="ap-south-1",
        comment="Default region for deployment operations"
    )
    is_default: Mapped[bool] = mapped_column(
        nullable=False,
        default=False,
        server_default="0",
        comment="Is this the default cloud account for the owner"
    )

    # Provider-Agnostic Credentials & Metadata
    authentication_method: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="ACCESS_KEY",
        server_default="ACCESS_KEY",
        comment="Authentication method (e.g. ACCESS_KEY, ASSUME_ROLE)"
    )
    provider_credentials: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Encrypted JSON payload containing provider-specific credentials"
    )
    provider_metadata: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="JSON payload containing provider-specific metadata (non-sensitive)"
    )

    # Legacy/Fallback Credentials (kept for backwards compatibility)
    aws_access_key_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Legacy AWS Access Key ID"
    )
    aws_secret_access_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Legacy Encrypted AWS Secret Access Key"
    )
    aws_session_token: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Legacy Encrypted AWS Session Token"
    )

    # Automatically resolved validation metadata
    account_id: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Provider Account ID (e.g., AWS Account ID)"
    )
    arn: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Resolved caller identity/role ARN"
    )
    identity_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Caller user or role name"
    )
    
    # State & Audit Logs
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="unvalidated",
        server_default="unvalidated",
        comment="Status (e.g. unvalidated, connected, validation_failed)"
    )
    credential_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
        comment="Monotonically increasing version of the credentials payload"
    )
    encryption_key_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default="v1",
        server_default="v1",
        comment="Identifier of the key used to encrypt the credentials payload"
    )
    last_validated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when credentials were last validated"
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when credentials were last used in a deployment"
    )
    rotated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when credentials were last rotated"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the cloud account was created"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the cloud account was last modified"
    )

    # Relationships
    owner = relationship("User", backref="cloud_accounts")
    deployment_servers = relationship("DeploymentServer", back_populates="cloud_account", cascade="all, delete-orphan")


class CloudAccountAuditLog(Base):
    """
    SQLAlchemy CloudAccountAuditLog Model.
    Tracks all credential manipulations, rotations, and validation checks.
    """
    __tablename__ = "cloud_account_audit_logs"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the audit log entry"
    )
    cloud_account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
        nullable=False,
        comment="Linked Cloud Account ID"
    )
    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Action performed (e.g. CONNECT, ROTATE, VALIDATE, DEPLOY, DELETE)"
    )
    performed_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        comment="Reference ID of the User who executed the action"
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="SUCCESS",
        server_default="SUCCESS",
        comment="Execution result (e.g. SUCCESS, FAILED)"
    )
    message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed textual audit trail or validation failure messages"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the action was logged"
    )

    # Relationships
    cloud_account = relationship("CloudAccount", backref=backref("audit_logs", cascade="all, delete-orphan"))
    operator = relationship("User", backref="cloud_account_audit_logs")
