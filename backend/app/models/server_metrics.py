from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class ServerMetrics(Base):
    """
    SQLAlchemy ServerMetrics Model.
    Stores the latest system performance metrics for a Deployment Server.
    """
    __tablename__ = "server_metrics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    deployment_server_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("deployment_servers.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    
    # OS Metrics
    cpu_usage_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    memory_usage_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    disk_usage_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    network_rx_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    network_tx_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    os_uptime_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Daemons
    docker_service_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    nginx_service_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    jenkins_service_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )

    deployment_server = relationship("DeploymentServer")
