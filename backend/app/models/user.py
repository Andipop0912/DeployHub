from datetime import datetime, timezone
from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class User(Base):
    """
    SQLAlchemy User Model for DeployHub V2.
    Stores user credentials, profile information, and roles.
    Designed for authentication, authorization, and audit logs.
    """
    __tablename__ = "users"

    # Primary Identifier
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the user"
    )

    # User Identity Details
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique username used for login"
    )
    email: Mapped[str] = mapped_column(
        String(120),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique email address for correspondence and identification"
    )
    full_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Display name of the user"
    )

    # Authentication
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Securely salted and hashed password"
    )

    # Role Management
    role: Mapped[str] = mapped_column(
        String(20),
        default="user",
        server_default="user",
        comment="User role for permission checks (e.g., user, admin)"
    )

    # Account Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="1",
        comment="Flags whether the user account is active"
    )

    # Timestamps (Timezone-aware)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the user account was created"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the user record was last modified"
    )