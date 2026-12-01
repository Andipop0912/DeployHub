from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Application(Base):
    """
    SQLAlchemy Application Model for DeployHub V2.
    Serves as the central entity for application-centric operations.
    """
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the application"
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Human-readable application name"
    )
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        comment="URL-friendly identifier generated from the name"
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Optional detailed explanation of the application"
    )

    # Tech Stack
    framework: Mapped[str] = mapped_column(
        String(50),
        default="custom",
        server_default="custom",
        comment="Underlying framework (e.g. react, node, flask, custom)"
    )
    language: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Programming language detected or specified"
    )

    # Repository Details
    repository_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Git repository URL or local directory path"
    )
    default_branch: Mapped[str] = mapped_column(
        String(100),
        default="main",
        server_default="main",
        comment="Primary branch used for deployments (e.g. main, master)"
    )
    root_directory: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Subdirectory within repository where application code resides"
    )
    dockerfile_path: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Path to Dockerfile inside root_directory (e.g. Dockerfile)"
    )

    # Launch Commands
    build_command: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Command used to build/compile the application"
    )
    run_command: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Command used to launch the application"
    )

    # Lifecycle & Configuration
    status: Mapped[str] = mapped_column(
        String(30),
        default="draft",
        server_default="draft",
        comment="Lifecycle status (e.g. draft, running, stopped, archived)"
    )
    visibility: Mapped[str] = mapped_column(
        String(20),
        default="private",
        server_default="private",
        comment="Visibility controls (public, private)"
    )

    # Ownership Link
    owner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        comment="Reference ID of the User who owns this application"
    )

    # Cloud Account Link
    cloud_account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("cloud_accounts.id"),
        nullable=True,
        comment="Reference ID of the CloudAccount used by this application"
    )

    # Deployment Server Link
    deployment_server_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("deployment_servers.id"),
        nullable=True,
        comment="Reference ID of the DeploymentServer hosting this application"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the application was added"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the application metadata was last updated"
    )

    # Relationships
    cloud_account = relationship("CloudAccount", backref="applications")
    deployment_server = relationship("DeploymentServer", back_populates="applications")
    deployments = relationship("Deployment", back_populates="application", cascade="all, delete-orphan")
