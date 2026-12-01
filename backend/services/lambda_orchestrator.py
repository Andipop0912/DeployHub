import time
import uuid
import logging
import boto3
import json
import os
import secrets
from datetime import datetime, timezone
from config import Config
from app.models.deployment_server import DeploymentServer
from app.models.server_metrics import ServerMetrics
from app.models.cloud_account import CloudAccount
from services.credential_encryption_service import CredentialEncryptionService
from aws.lambda_config import LambdaConfig
from aws.lambda_client import LambdaClient
from aws.infrastructure_payload_builder import InfrastructurePayloadBuilder
from services.cloud_account_services import CredentialDecryptionProvider
from services.cloud_provider import AWSProvider
from services.jenkins_configuration_service import JenkinsConfigurationService

logger = logging.getLogger(__name__)

class LambdaOrchestrator:
    """
    Simulates or executes the AWS Lambda orchestration flow for:
    - Provisioning new EC2 servers (in dedicated mode)
    - Bootstrapping via SSM (Installing Docker, Nginx, DeployHub Agent, Jenkins Agent)
    - Validating existing servers (in existing mode)
    """

    @staticmethod
    def orchestrate_deployment(db, deployment, event_callback=None):
        """
        Executes the orchestrated workflow and fires real-time progress callbacks.
        """
        def log_event(status, message):
            logger.info(f"[{deployment.deployment_number}] {status}: {message}")
            if event_callback:
                event_callback(status, message)

        try:
            # Load credentials if a CloudAccount is specified
            cloud_account = None
            if deployment.cloud_account_id:
                cloud_account = db.query(CloudAccount).filter_by(id=deployment.cloud_account_id).first()

            if deployment.deployment_mode == "dedicated":
                log_event("provisioning", "Creating dedicated deployment server record...")
                
                # 1. Register the Server Automatically in DB
                server_name = f"Dedicated Server {deployment.deployment_number}"
                server = DeploymentServer(
                    cloud_account_id=deployment.cloud_account_id,
                    name=server_name,
                    instance_type=deployment.instance_type or "t3.micro",
                    region=deployment.region or Config.AWS_REGION,
                    ami_id=Config.AMI_ID,
                    security_group_id=Config.SECURITY_GROUP_ID,
                    key_pair_name=Config.KEY_PAIR,
                    storage_size=deployment.storage_size or 20,
                    status="PROVISIONING",
                    docker_installed=True,
                    nginx_installed=True,
                    deployhub_agent_installed=True,
                    agent_status="OFFLINE",
                    jenkins_status="OFFLINE",
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )
                db.add(server)
                db.flush() # get server.id

                log_event("provisioning", f"Invoking AWS Lambda function '{Config.AWS_LAMBDA_FUNCTION_NAME}' to provision EC2 infrastructure...")

                # 2. Retrieve CloudAccount and generate AWS Session
                if not cloud_account:
                    raise ValueError("Cloud account credentials are required for dedicated deployment.")

                creds = CredentialDecryptionProvider.get_decrypted_credentials(cloud_account)
                provider = AWSProvider()
                
                # Generate session dynamically using provider (handles AssumeRole)
                session = provider.generate_session(creds, server.region, cloud_account.authentication_method)

                # 3. Minimal UserData for boot
                minimal_user_data = "#!/bin/bash\necho 'DeployHub EC2 booting up...'"

                # Generate a secure temporary password for Jenkins setup
                temp_jenkins_password = secrets.token_urlsafe(32)

                # 4. Build Lambda Payload
                payload = InfrastructurePayloadBuilder.build(db, server, minimal_user_data, temp_jenkins_password)

                # 5. Initialize LambdaClient
                client_config = LambdaConfig()
                client_config.invocation_type = "RequestResponse"
                
                client = LambdaClient(
                    config=client_config,
                    region_name=session.region_name,
                    session=session
                )

                # 6. Invoke Lambda
                response = client.invoke(payload)

                if not response.accepted:
                    raise RuntimeError(f"AWS Lambda provisioning rejected: {response.message}")

                # 7. Process Metadata and update status
                metadata = response.data or {}
                
                server.instance_id = metadata.get("instance_id")
                server.public_ip = metadata.get("public_ip")
                server.private_ip = metadata.get("private_ip")
                server.instance_type = metadata.get("instance_type", server.instance_type)
                server.region = metadata.get("region", server.region)
                server.bootstrap_version = "1.1"
                server.status = "BOOTSTRAPPING"
                db.commit()

                log_event("provisioning", f"EC2 Instance {server.instance_id} is running at {server.public_ip}. Initializing SSM agent and starting bootstrap...")

                # 8. Run Bootstrap Pipeline (SSM wait & Run Command)
                from services.deployment_server_provisioning import DeploymentServerProvisioningService
                DeploymentServerProvisioningService.bootstrap_server(
                    db=db,
                    server=server,
                    session=session,
                    temp_jenkins_password=temp_jenkins_password,
                    log_event_callback=log_event
                )

                # Initialize server metrics record
                metrics = ServerMetrics(
                    deployment_server_id=server.id,
                    cpu_usage_percent=0.0,
                    memory_usage_percent=0.0,
                    disk_usage_percent=0.0,
                    docker_service_status="running",
                    nginx_service_status="running",
                    jenkins_service_status="running",
                    last_synced_at=datetime.now(timezone.utc)
                )
                db.add(metrics)
                db.commit()

                log_event("building", f"Server registered and configured successfully. Server ID: {server.id}. Initiating Jenkins pipeline...")
                return server

            elif deployment.deployment_mode == "existing":
                log_event("queued", "Locating existing deployment server...")
                server = db.query(DeploymentServer).filter_by(id=deployment.existing_server_id).first()
                if not server:
                    raise ValueError(f"Existing server ID {deployment.existing_server_id} not found in database.")

                log_event("installing_dependencies", f"Found server: {server.name} ({server.public_ip}). Validating connectivity...")
                if server.agent_status != "ONLINE" or server.jenkins_status != "ONLINE":
                    raise ValueError(f"Existing server {server.name} agent or Jenkins is not ONLINE. Agent: {server.agent_status}, Jenkins: {server.jenkins_status}")

                if not server.docker_installed:
                    raise ValueError(f"Docker is not installed on existing server {server.name}.")

                log_event("building", "Server checks passed. Directing build request to Jenkins...")
                return server

            else: # Auto Placement
                log_event("queued", "Invoking Auto Placement Engine to select deployment target...")
                # Auto logic will be resolved before this function in DeploymentService,
                # but in case it gets here, fallback to dedicated.
                deployment.deployment_mode = "dedicated"
                db.commit()
                return LambdaOrchestrator.orchestrate_deployment(db, deployment, event_callback)

        except Exception as e:
            logger.error(f"Lambda orchestration error: {e}")
            log_event("failed", f"Orchestrator error: {str(e)}")
            raise
