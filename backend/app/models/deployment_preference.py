from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class DeploymentPreference(Base):
    """
    SQLAlchemy DeploymentPreference Model for DeployHub V2.
    Defines preferences for application deployment policies.
    """
    __tablename__ = "deployment_preferences"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the deployment preferences"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )

    auto_deploy: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    deployment_strategy: Mapped[str] = mapped_column(String(50), default="recreate", server_default="recreate")
    restart_policy: Mapped[str] = mapped_column(String(50), default="always", server_default="always")
    rollback_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    graceful_shutdown_timeout: Mapped[int] = mapped_column(Integer, default=30, server_default="30")
    max_deployment_duration: Mapped[int] = mapped_column(Integer, default=600, server_default="600")
    deployment_timeout: Mapped[int] = mapped_column(Integer, default=300, server_default="300")
    cleanup_after_deploy: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    retain_previous_releases: Mapped[int] = mapped_column(Integer, default=3, server_default="3")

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
