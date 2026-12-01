from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class NotificationEvent(Base):
    """
    SQLAlchemy NotificationEvent Model.
    Stores system notifications for events like deployments or server failures.
    """
    __tablename__ = "notification_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    event_type: Mapped[str] = mapped_column(
        String(50), 
        nullable=False,
        comment="E.g., DeploymentStarted, DeploymentSuccessful, ServerOffline"
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Optional links to context
    application_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    deployment_server_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )
