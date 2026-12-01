from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class HealthCheckConfiguration(Base):
    """
    SQLAlchemy HealthCheckConfiguration Model for DeployHub V2.
    Defines health check settings to verify application startup after deployment.
    """
    __tablename__ = "health_check_configurations"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the health check configuration"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    endpoint: Mapped[str] = mapped_column(String(255), default="/health", server_default="/health")
    method: Mapped[str] = mapped_column(String(10), default="GET", server_default="GET")
    expected_status: Mapped[int] = mapped_column(Integer, default=200, server_default="200")
    interval_seconds: Mapped[int] = mapped_column(Integer, default=30, server_default="30")
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=5, server_default="5")
    retry_count: Mapped[int] = mapped_column(Integer, default=3, server_default="3")
    success_threshold: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    failure_threshold: Mapped[int] = mapped_column(Integer, default=3, server_default="3")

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
