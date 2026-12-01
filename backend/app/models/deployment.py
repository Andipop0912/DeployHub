from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Deployment(Base):
    """
    SQLAlchemy Deployment Model for DeployHub V2.
    Tracks historical and active deployment statuses, durations, cloud instance details,
    logs metadata, and user invocation details.
    """
    __tablename__ = "deployments"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the deployment"
    )
    deployment_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False,
        comment="Human-readable sequential deployment identifier, e.g. DEP-000001"
    )
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        comment="Foreign key referencing the associated Application"
    )
    status: Mapped[str] = mapped_column(
        String(30),
        default="CREATED",
        server_default="CREATED",
        nullable=False,
        comment="Current lifecycle status of the deployment"
    )
    trigger_type: Mapped[str] = mapped_column(
        String(30),
        default="manual",
        server_default="manual",
        nullable=False,
        comment="How the deployment was triggered (e.g., manual, webhook)"
    )
    environment: Mapped[str] = mapped_column(
        String(50),
        default="production",
        server_default="production",
        nullable=False,
        comment="Target deployment environment (e.g. production, staging)"
    )
    deployment_mode: Mapped[str | None] = mapped_column(
        String(30),
        default="auto",
        server_default="auto",
        nullable=True,
        comment="Deployment mode: existing, dedicated, or auto"
    )
    cloud_account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("cloud_accounts.id", ondelete="SET NULL"),
        nullable=True,
        comment="Foreign key referencing the associated CloudAccount"
    )
    existing_server_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("deployment_servers.id", ondelete="SET NULL"),
        nullable=True,
        comment="Foreign key referencing the associated DeploymentServer"
    )
    region: Mapped[str | None] = mapped_column(
        String(50),
        default="us-east-1",
        server_default="us-east-1",
        nullable=True,
        comment="Target deployment region"
    )
    instance_type: Mapped[str | None] = mapped_column(
        String(50),
        default="t3.micro",
        server_default="t3.micro",
        nullable=True,
        comment="EC2 Instance type for dedicated deployments"
    )
    storage_size: Mapped[int | None] = mapped_column(
        Integer,
        default=20,
        server_default="20",
        nullable=True,
        comment="Storage size in GB"
    )
    commit_hash: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
        comment="Git commit SHA being deployed"
    )
    branch: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Git branch name being deployed"
    )
    repository_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Git repository URL deployed at the time of creation"
    )
    container_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Name of the Docker container on remote host"
    )
    container_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Docker container ID on the remote host"
    )
    container_port: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Allocated host port mapping to the container"
    )
    docker_image: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Docker image name used for deployment"
    )
    jenkins_job_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Name of the auto-generated Jenkins Job for this deployment"
    )
    jenkins_build_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="The specific build number assigned by Jenkins for this deployment"
    )
    docker_tag: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Docker image tag used for deployment"
    )
    ec2_instance_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="AWS EC2 Instance ID used for deployment"
    )
    ec2_public_ip: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Public IP address of the provisioned EC2 instance"
    )
    public_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Public access URL for the deployed application"
    )
    health_check_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="URL used by health checking engine"
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when execution logic started"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when execution reached a terminal state"
    )
    duration_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Total deployment duration in seconds"
    )
    logs_location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Path to file where build/run output logs are preserved"
    )
    logs: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed logs from the orchestration/build process"
    )
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Descriptive error message if deployment failed"
    )
    triggered_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="ID of the user who triggered the deployment"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when deployment metadata was created"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        comment="Timestamp when deployment metadata was last updated"
    )

    # Relationships
    application = relationship("Application", back_populates="deployments")
    events = relationship("DeploymentEvent", back_populates="deployment", cascade="all, delete-orphan")
