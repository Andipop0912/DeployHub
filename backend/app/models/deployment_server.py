from datetime import datetime, timezone
import uuid
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class DeploymentServer(Base):
    """
    SQLAlchemy DeploymentServer Model for DeployHub V2.
    Represents an EC2 instance or virtual machine hosting deployed applications.
    """
    __tablename__ = "deployment_servers"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the deployment server"
    )
    uuid: Mapped[str] = mapped_column(
        String(36),
        default=lambda: str(uuid.uuid4()),
        unique=True,
        index=True,
        nullable=False,
        comment="UUID identifier for API interactions"
    )
    
    # Cloud Account Link
    cloud_account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cloud_accounts.id"),
        nullable=False,
        comment="Reference ID of the CloudAccount this server belongs to"
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="User-defined name for the deployment server"
    )
    
    # AWS specifics
    ami_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="AWS AMI ID (e.g. ami-1234567890abcdef0)"
    )
    security_group_id: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="AWS Security Group ID"
    )
    key_pair_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="AWS EC2 Key Pair Name"
    )
    storage_size: Mapped[int | None] = mapped_column(
        Integer,
        default=20,
        server_default="20",
        nullable=True,
        comment="EBS Storage size in GB"
    )
    instance_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="AWS EC2 Instance ID (e.g. i-1234567890abcdef0)"
    )
    instance_type: Mapped[str] = mapped_column(
        String(50),
        default="t3.micro",
        server_default="t3.micro",
        nullable=False,
        comment="EC2 Instance Type (e.g. t3.micro, t3.small)"
    )
    region: Mapped[str] = mapped_column(
        String(50),
        default="us-east-1",
        server_default="us-east-1",
        nullable=False,
        comment="AWS Region where the server resides"
    )
    
    # Provisioning status details
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if provisioning fails"
    )
    
    # Network
    public_ip: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Public IPv4 address of the server"
    )
    private_ip: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Private IPv4 address of the server inside VPC"
    )

    # Status
    status: Mapped[str] = mapped_column(
        String(30),
        default="CREATING",
        server_default="CREATING",
        nullable=False,
        comment="Status: CREATING, BOOTSTRAPPING, READY, STOPPED, TERMINATED, FAILED"
    )

    # Server capabilities/software status
    docker_installed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
        comment="Indicates if Docker Engine is installed and running"
    )
    nginx_installed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
        comment="Indicates if Nginx reverse proxy is configured"
    )
    deployhub_agent_installed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
        comment="Indicates if the DeployHub agent is installed and running"
    )
    
    # Future-proof metadata for Agent registration
    agent_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Agent health/status (e.g. ONLINE, OFFLINE)"
    )
    agent_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Version of the installed DeployHub Agent"
    )
    docker_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Version of the installed Docker Engine"
    )
    bootstrap_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Version of the bootstrap script executed"
    )
    
    # Jenkins Integration
    jenkins_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Base URL for the Jenkins instance"
    )
    jenkins_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Jenkins Server Version"
    )
    jenkins_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Status of Jenkins integration (e.g. ONLINE, OFFLINE)"
    )
    jenkins_username: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Dedicated DeployHub service account username for Jenkins"
    )
    jenkins_api_token: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Encrypted Jenkins API Token for authentication"
    )
    last_jenkins_check: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of the last successful Jenkins health check"
    )
    
    # Heartbeat
    last_heartbeat: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of the last heartbeat received from the server agent"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the server was registered"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when the server metadata was last updated"
    )

    # Relationships
    cloud_account = relationship("CloudAccount", back_populates="deployment_servers")
    applications = relationship("Application", back_populates="deployment_server")
