from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class EnvironmentVariable(Base):
    """
    SQLAlchemy EnvironmentVariable Model for DeployHub V2.
    Stores runtime environment variables associated with an Application.
    """
    __tablename__ = "environment_variables"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the environment variable"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )

    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    is_secret: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    is_required: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    
    category: Mapped[str] = mapped_column(String(30), default="custom", server_default="custom")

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
