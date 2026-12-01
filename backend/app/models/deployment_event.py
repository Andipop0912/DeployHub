from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class DeploymentEvent(Base):
    """
    SQLAlchemy DeploymentEvent Model for DeployHub V2.
    Stores historical transitions and details of a single deployment.
    """
    __tablename__ = "deployment_events"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the deployment event"
    )
    deployment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("deployments.id", ondelete="CASCADE"),
        nullable=False,
        comment="Foreign key referencing the associated Deployment"
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        comment="Deployment status during this event transition"
    )
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Informational or error message describing the state change"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the event occurred"
    )

    # Relationships
    deployment = relationship("Deployment", back_populates="events")
