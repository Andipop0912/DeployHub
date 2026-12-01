from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the pipeline run"
    )
    deployment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("deployments.id", ondelete="SET NULL"),
        nullable=True,
        comment="Associated deployment ID"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        comment="Associated application ID"
    )
    repository_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("repositories.id", ondelete="SET NULL"),
        nullable=True,
        comment="Associated repository ID"
    )
    branch: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Repository branch name"
    )
    commit_sha: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
        comment="Repository commit SHA"
    )
    commit_message: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Repository commit message"
    )
    status: Mapped[str] = mapped_column(
        String(50),
        default="CREATED",
        server_default="CREATED",
        nullable=False,
        comment="Status of the pipeline execution"
    )
    current_stage: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Name of the currently running stage"
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when pipeline started running"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when pipeline execution finished"
    )
    duration: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Total duration in seconds"
    )
    logs: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Aggregated execution logs for this run"
    )
    trigger_type: Mapped[str] = mapped_column(
        String(50),
        default="manual",
        server_default="manual",
        nullable=False,
        comment="How the pipeline was triggered"
    )
    created_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="ID of user who initiated the run"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )

    # Relationships
    deployment = relationship("Deployment", backref="pipeline_runs")
    application = relationship("Application")
    stages = relationship("PipelineStage", back_populates="pipeline_run", cascade="all, delete-orphan")
