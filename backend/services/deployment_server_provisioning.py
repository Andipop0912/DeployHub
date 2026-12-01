import os
import time
import logging
import threading
import datetime
import secrets
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.models.deployment_server import DeploymentServer
from app.models.cloud_account import CloudAccount
from services.cloud_account_services import CredentialDecryptionProvider
from services.cloud_provider import AWSProvider
from aws.lambda_config import LambdaConfig
from aws.lambda_client import LambdaClient
from aws.infrastructure_payload_builder import InfrastructurePayloadBuilder
from config import Config

logger = logging.getLogger(__name__)

class DeploymentServerProvisioningService:
    """
    Handles EC2 infrastructure provisioning using the AWS Lambda executor
    and post-provisioning bootstrapping via Systems Manager (SSM).
    """

    @staticmethod
    def provision_server_async(server_id: int, user_id: int):
        """
        Spawns a background thread to provision the EC2 instance via Lambda.
        """
        thread = threading.Thread(
            target=DeploymentServerProvisioningService._provision_server_worker,
            args=(server_id, user_id)
        )
        thread.daemon = True
        thread.start()
        logger.info(f"Spawned background provisioning thread for server {server_id}")

    @staticmethod
    def _provision_server_worker(server_id: int, user_id: int):
        """
        Background worker that invokes the Lambda synchronously and bootstraps the instance.
        """
        db: Session = SessionLocal()
        try:
            # 1. Fetch server and update status to PROVISIONING
            server = db.query(DeploymentServer).filter(DeploymentServer.id == server_id).first()
            if not server:
                logger.error(f"Provisioning failed: Server {server_id} not found.")
                return

            server.status = "PROVISIONING"
            server.error_message = None
            db.commit()

            # 2. Retrieve CloudAccount and generate AWS Session
            cloud_account = db.query(CloudAccount).filter(
                CloudAccount.id == server.cloud_account_id,
                CloudAccount.owner_id == user_id
            ).first()

            if not cloud_account:
                raise ValueError("Cloud account not found or access denied.")

            creds = CredentialDecryptionProvider.get_decrypted_credentials(cloud_account)
            provider = AWSProvider()
            
            # Generate STS assumed session if necessary
            session = provider.generate_session(creds, server.region, cloud_account.authentication_method)

            # 3. Create a minimal bootstrap script as UserData for the Lambda
            # The actual, full bootstrap script will run via SSM Run Command once Online.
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
            logger.info(f"Invoking Lambda provisioning for server {server.id}...")
            response = client.invoke(payload)

            if not response.accepted:
                raise RuntimeError(f"Lambda rejected provisioning: {response.message}")

            # 7. Process Metadata and update status
            metadata = response.data or {}
            
            server.instance_id = metadata.get("instance_id")
            server.public_ip = metadata.get("public_ip")
            server.private_ip = metadata.get("private_ip")
            server.instance_type = metadata.get("instance_type", server.instance_type)
            server.region = metadata.get("region", server.region)
            server.bootstrap_version = BOOTSTRAP_VERSION = "1.1"
            
            server.status = "BOOTSTRAPPING"
            db.commit()
            logger.info(f"Provisioned server {server.id} via Lambda. Status: BOOTSTRAPPING. Starting SSM bootstrap...")

            # 8. Wait for SSM & Run full bootstrap script
            DeploymentServerProvisioningService.bootstrap_server(db, server, session, temp_jenkins_password)

        except Exception as e:
            logger.exception(f"Error provisioning server {server_id}")
            try:
                db.rollback()
                failed_server = db.query(DeploymentServer).filter(DeploymentServer.id == server_id).first()
                if failed_server:
                    failed_server.status = "FAILED"
                    failed_server.error_message = str(e)
                    db.commit()
            except Exception as db_err:
                logger.error(f"Failed to update database after provisioning error: {db_err}")
        finally:
            db.close()

    @staticmethod
    def bootstrap_server(db: Session, server: DeploymentServer, session, temp_jenkins_password: str, log_event_callback=None) -> bool:
        """
        Polls SSM until the EC2 instance is Online, runs the bootstrap script via SSM Run Command,
        waits for completion, and registers the server as READY.
        """
        def log_event(status, message):
            logger.info(f"[Server {server.id}] {status}: {message}")
            if log_event_callback:
                log_event_callback(status, message)

        try:
            # 1. Wait for SSM to be Online
            log_event("bootstrapping", "Waiting for Systems Manager (SSM) agent to check in...")
            ssm_client = session.client("ssm")
            ssm_available = False
            
            # Poll SSM (max 5 minutes)
            max_retries = 30
            retry_delay = 10
            for i in range(max_retries):
                try:
                    res = ssm_client.describe_instance_information(
                        Filters=[{"Key": "InstanceIds", "Values": [server.instance_id]}]
                    )
                    info_list = res.get("InstanceInformationList", [])
                    if info_list:
                        info = info_list[0]
                        if info.get("PingStatus") == "Online":
                            ssm_available = True
                            log_event("bootstrapping", "SSM Agent is Online.")
                            break
                except Exception as e:
                    logger.warning(f"SSM check attempt {i+1} failed: {e}")
                time.sleep(retry_delay)
                
            if not ssm_available:
                raise RuntimeError("SSM agent failed to reach Online status within timeout.")

            # 2. Load the full bootstrap script
            script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "bootstrap.sh")
            try:
                with open(script_path, "r") as f:
                    bootstrap_content = f.read()
            except FileNotFoundError:
                raise RuntimeError(f"Bootstrap script not found at {script_path}")

            # 3. Inject variables into the bootstrap script
            backend_url = Config.DEPLOYHUB_BACKEND_URL
            
            bootstrap_content = bootstrap_content.replace("${DEPLOYHUB_JENKINS_PASSWORD}", temp_jenkins_password)
            bootstrap_content = bootstrap_content.replace("${DEPLOYHUB_SERVER_ID}", str(server.id))
            bootstrap_content = bootstrap_content.replace("${DEPLOYHUB_BACKEND_URL}", backend_url)

            # 4. Send SSM Run Command
            log_event("bootstrapping", "Executing bootstrap script via SSM Run Command...")
            send_res = ssm_client.send_command(
                InstanceIds=[server.instance_id],
                DocumentName="AWS-RunShellScript",
                Parameters={"commands": [bootstrap_content]},
                Comment="Bootstrap DeployHub Execution Environment"
            )
            command_id = send_res["Command"]["CommandId"]

            # 5. Poll for Command Completion
            cmd_success = False
            for i in range(60): # 10 minutes max
                time.sleep(10)
                status = None
                status_details = None
                try:
                    inv_res = ssm_client.get_command_invocation(
                        CommandId=command_id,
                        InstanceId=server.instance_id
                    )
                    status = inv_res["Status"]
                    status_details = inv_res.get("StatusDetails")
                    log_event("bootstrapping", f"SSM Command Status: {status}")
                except Exception as e:
                    if "InvocationDoesNotExist" not in str(e):
                        logger.warning(f"Failed to check command invocation status: {e}")
                
                # Check status outside of the exception-handling scope
                if status in ("Success", "Failed", "Cancelled", "TimedOut"):
                    if status == "Success":
                        cmd_success = True
                        break
                    else:
                        raise RuntimeError(f"SSM bootstrap command failed: {status_details or status}")

            if not cmd_success:
                raise RuntimeError("SSM bootstrap script execution timed out.")

            log_event("bootstrapping", "SSM Bootstrap execution completed successfully.")

            # 6. Update database model to READY
            server.docker_installed = True
            server.nginx_installed = True
            server.deployhub_agent_installed = True
            server.jenkins_status = "ONLINE"
            server.agent_status = "ONLINE"
            server.status = "READY"
            
            # Initialize metrics record
            from app.models.server_metrics import ServerMetrics
            metrics = db.query(ServerMetrics).filter_by(deployment_server_id=server.id).first()
            if not metrics:
                metrics = ServerMetrics(
                    deployment_server_id=server.id,
                    cpu_usage_percent=0.0,
                    memory_usage_percent=0.0,
                    disk_usage_percent=0.0,
                    docker_service_status="running",
                    nginx_service_status="running",
                    jenkins_service_status="running",
                    last_synced_at=datetime.datetime.now(datetime.timezone.utc)
                )
                db.add(metrics)
                
            db.commit()

            # 7. Configure Jenkins permanently
            log_event("bootstrapping", "Configuring Jenkins credentials and permanent API tokens...")
            from services.jenkins_configuration_service import JenkinsConfigurationService
            JenkinsConfigurationService.verify_and_configure_jenkins(db, server, temp_jenkins_password)
            
            log_event("ready", "Server successfully bootstrapped and ready.")
            return True

        except Exception as e:
            logger.exception(f"Bootstrap failed for server {server.id}: {e}")
            log_event("failed", f"Bootstrap failed: {str(e)}")
            raise
