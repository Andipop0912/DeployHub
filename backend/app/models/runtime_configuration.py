from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class RuntimeConfiguration(Base):
    """
    SQLAlchemy RuntimeConfiguration Model for DeployHub V2.
    Defines host, port, workers, timeouts, and startup files/arguments for Application execution.
    """
    __tablename__ = "runtime_configurations"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the runtime configuration"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )

    # Runtime Details
    runtime: Mapped[str | None] = mapped_column(String(50), nullable=True)
    runtime_version: Mapped[str | None] = mapped_column(String(30), nullable=True)

    # Execution details
    host: Mapped[str] = mapped_column(String(50), default="0.0.0.0", server_default="0.0.0.0")
    port: Mapped[int] = mapped_column(Integer, default=8000, server_default="8000")
    workers: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    # Timeouts
    startup_timeout: Mapped[int] = mapped_column(Integer, default=60, server_default="60")
    shutdown_timeout: Mapped[int] = mapped_column(Integer, default=30, server_default="30")

    # Working dir and files
    working_directory: Mapped[str] = mapped_column(String(255), default="/app", server_default="/app")
    startup_file: Mapped[str | None] = mapped_column(String(255), nullable=True)
    startup_arguments: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # State Flags
    auto_detected: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    is_customized: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")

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
