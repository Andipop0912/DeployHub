from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class DeploymentHistory(Base):
    """
    SQLAlchemy DeploymentHistory Model.
    Immutable record of a completed deployment (success or failure).
    """
    __tablename__ = "deployment_history"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the historical record"
    )
    deployment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("deployments.id", ondelete="SET NULL"),
        nullable=True,
        comment="Reference to the original Deployment (nullable if original deleted)"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to the associated Application"
    )
    deployment_number: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    
    # Analytics
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    jenkins_build_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Snapshot Details
    docker_image: Mapped[str | None] = mapped_column(String(255), nullable=True)
    container_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    container_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Audit
    triggered_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    application = relationship("Application")
    initiator = relationship("User")
