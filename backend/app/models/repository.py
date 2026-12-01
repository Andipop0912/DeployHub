from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class Repository(Base):
    """
    SQLAlchemy Repository Model for DeployHub V2.
    Represents the Git repository configuration associated with an Application.
    """
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the repository connection"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )

    # Provider & Basic Metadata
    provider: Mapped[str] = mapped_column(
        String(20),
        default="github",
        server_default="github",
        comment="Git provider name (e.g. github, gitlab)"
    )
    repository_owner: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Owner name/organization on the Git provider"
    )
    repository_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Name of the repository"
    )
    repository_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Web URL of the repository (e.g. https://github.com/owner/repo)"
    )
    clone_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Clone URL used for checkout operations"
    )

    # Branch Configurations
    default_branch: Mapped[str] = mapped_column(
        String(100),
        default="main",
        server_default="main",
        comment="Primary branch detected from the provider"
    )
    current_branch: Mapped[str] = mapped_column(
        String(100),
        default="main",
        server_default="main",
        comment="Currently selected branch for deployment configurations"
    )
    visibility: Mapped[str] = mapped_column(
        String(20),
        default="public",
        server_default="public",
        comment="Repository visibility (public, private)"
    )

    # Technical Stack Cache
    language: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Primary programming language detected"
    )
    framework: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Framework detected (e.g. flask, react)"
    )
    default_build_system: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Build system detected (e.g. npm, maven, pip)"
    )
    default_package_manager: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Package manager detected"
    )

    # Last Synced Commit Cache
    last_commit_hash: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Commit hash of the latest sync"
    )
    last_commit_message: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Message of the latest commit"
    )
    last_commit_author: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Author name of the latest commit"
    )
    last_commit_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of the latest commit"
    )

    # Connection States
    status: Mapped[str] = mapped_column(
        String(30),
        default="connected",
        server_default="connected",
        comment="Status (connected, disconnected, error, syncing)"
    )
    is_connected: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="1",
        comment="True if connection state is active"
    )
    health: Mapped[str] = mapped_column(
        String(30),
        default="healthy",
        server_default="healthy",
        comment="Health status of the repository connection"
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of the last metadata synchronization"
    )
    sync_strategy: Mapped[str] = mapped_column(
        String(20),
        default="manual",
        server_default="manual",
        comment="Sync strategy (manual, scheduled, webhook)"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Creation timestamp"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Last modification timestamp"
    )
