from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class BuildConfiguration(Base):
    """
    SQLAlchemy BuildConfiguration Model for DeployHub V2.
    Defines build, install, runtime, and healthcheck configurations for an Application.
    """
    __tablename__ = "build_configurations"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the build configuration"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )

    # Runtime & Metadata
    runtime: Mapped[str | None] = mapped_column(String(50), nullable=True)
    runtime_version: Mapped[str | None] = mapped_column(String(30), nullable=True)
    framework: Mapped[str | None] = mapped_column(String(50), nullable=True)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)
    build_system: Mapped[str | None] = mapped_column(String(50), nullable=True)
    package_manager: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Commands & Paths
    build_command: Mapped[str | None] = mapped_column(String(255), nullable=True)
    run_command: Mapped[str | None] = mapped_column(String(255), nullable=True)
    install_command: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dockerfile_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    root_directory: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Networking & Healthchecks
    healthcheck_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    healthcheck_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    exposed_port: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Environment overrides
    environment: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(nullable=True, comment="Framework detection confidence score")
    scan_report: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="Detailed JSON health and scan report")

    # State Flags
    auto_detected: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    is_customized: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    status: Mapped[str] = mapped_column(String(30), default="draft", server_default="draft")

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
