from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class ApplicationHealth(Base):
    """
    SQLAlchemy ApplicationHealth Model.
    Tracks the periodic health status of a deployed application.
    """
    __tablename__ = "application_health"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="UNKNOWN",
        server_default="UNKNOWN",
        comment="HEALTHY, DEGRADED, UNHEALTHY"
    )
    http_status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_container_running: Mapped[bool] = mapped_column(Boolean, default=False)
    
    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )
    last_successful_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    application = relationship("Application")
