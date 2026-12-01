import os
import sys
import json
import unittest
from unittest.mock import MagicMock, patch
from io import BytesIO

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

# Mock DB URL for testing
from config import Config
Config.DATABASE_URL = "sqlite:///:memory:"

import importlib.util
spec = importlib.util.spec_from_file_location("backend_app", os.path.join(backend_path, "app.py"))
backend_app = importlib.util.module_from_spec(spec)
sys.modules["backend_app"] = backend_app
spec.loader.exec_module(backend_app)
app = backend_app.app

from app.db.database import SessionLocal, engine
from app.db.base import Base
from app.models import (
    User,
    Application,
    Repository,
    BuildConfiguration,
    RuntimeConfiguration,
    EnvironmentVariable,
    HealthCheckConfiguration,
    DeploymentPreference,
    Deployment,
    DeploymentEvent
)
from services.deployment_executor import LambdaExecutor
from services.deployment_service import DeploymentService
from aws.lambda_config import LambdaConfig
from aws.lambda_client import LambdaClient
from aws.lambda_payload_builder import LambdaPayloadBuilder
from aws.lambda_response import LambdaResponse
from aws.exceptions import (
    AWSCredentialsMissingError,
    LambdaNotFoundError,
    LambdaAccessDeniedError,
    LambdaInvocationTimeoutError,
    LambdaSerializationError,
    LambdaNetworkError,
    LambdaUnexpectedError
)
from botocore.exceptions import ClientError, ConnectTimeoutError, NoCredentialsError


class TestAWSLambdaIntegration(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()

        # Recreate tables for a clean database run
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        self.db = SessionLocal()

        # Set up a test owner user
        self.user = User(
            username="lambdatester",
            email="lambda@deployhub.com",
            hashed_password="hashed_pw_here",
            full_name="Lambda Tester",
            is_active=True
        )
        self.db.add(self.user)
        self.db.commit()

        # Create an application
        self.application = Application(
            name="FreshTrack",
            slug="freshtrack",
            repository_url="https://github.com/owner/freshtrack.git",
            owner_id=self.user.id
        )
        self.db.add(self.application)
        self.db.commit()

        # Configure dependencies for readiness
        self.repo = Repository(
            application_id=self.application.id,
            provider="github",
            repository_owner="owner",
            repository_name="freshtrack",
            repository_url="https://github.com/owner/freshtrack.git",
            clone_url="https://github.com/owner/freshtrack.git",
            current_branch="main",
            last_commit_hash="abcdef0123456789",
            is_connected=True,
            health="healthy"
        )
        self.db.add(self.repo)

        self.build_cfg = BuildConfiguration(
            application_id=self.application.id,
            framework="flask",
            language="python",
            runtime="python",
            build_command="pip install -r requirements.txt",
            run_command="python app.py",
            healthcheck_path="/health",
            healthcheck_port=8000,
            exposed_port=8000
        )
        self.db.add(self.build_cfg)

        self.runtime_cfg = RuntimeConfiguration(
            application_id=self.application.id,
            runtime="python",
            runtime_version="3.10",
            port=8000,
            working_directory="/app"
        )
        self.db.add(self.runtime_cfg)

        self.hc_cfg = HealthCheckConfiguration(
            application_id=self.application.id,
            enabled=True,
            endpoint="/health"
        )
        self.db.add(self.hc_cfg)

        self.pref_cfg = DeploymentPreference(
            application_id=self.application.id,
            auto_deploy=False,
            deployment_strategy="recreate"
        )
        self.db.add(self.pref_cfg)

        self.env_var_normal = EnvironmentVariable(
            application_id=self.application.id,
            key="APP_ENV",
            value="production",
            is_secret=False
        )
        self.env_var_secret = EnvironmentVariable(
            application_id=self.application.id,
            key="DATABASE_PASSWORD",
            value="super_secret_password_123",
            is_secret=True
        )
        self.db.add(self.env_var_normal)
        self.db.add(self.env_var_secret)
        self.db.commit()

        # Save active config settings to restore later
        self._orig_aws_region = Config.AWS_REGION
        self._orig_func_name = Config.AWS_LAMBDA_FUNCTION_NAME
        self._orig_inv_type = Config.AWS_LAMBDA_INVOCATION_TYPE
        self._orig_timeout = Config.AWS_LAMBDA_TIMEOUT

        # Set default values for test config
        Config.AWS_REGION = "us-east-1"
        Config.AWS_LAMBDA_FUNCTION_NAME = "deployhub-executor"
        Config.AWS_LAMBDA_INVOCATION_TYPE = "Event"
        Config.AWS_LAMBDA_TIMEOUT = 30

    def tearDown(self):
        # Restore original config settings
        Config.AWS_REGION = self._orig_aws_region
        Config.AWS_LAMBDA_FUNCTION_NAME = self._orig_func_name
        Config.AWS_LAMBDA_INVOCATION_TYPE = self._orig_inv_type
        Config.AWS_LAMBDA_TIMEOUT = self._orig_timeout

        self.db.close()
        self.app_context.pop()

    # ==========================================
    # 1. LAMBDA CONFIG & RESPONSE TESTS
    # ==========================================
    def test_lambda_config(self):
        cfg = LambdaConfig()
        self.assertEqual(cfg.region_name, "us-east-1")
        self.assertEqual(cfg.function_name, "deployhub-executor")
        self.assertEqual(cfg.invocation_type, "Event")
        self.assertEqual(cfg.timeout, 30)

    def test_lambda_response_serialization(self):
        resp_dict = {
            "accepted": True,
            "execution_id": "exec_12345",
            "message": "Deployment accepted."
        }
        response = LambdaResponse.from_dict(resp_dict)
        self.assertTrue(response.accepted)
        self.assertEqual(response.execution_id, "exec_12345")
        self.assertEqual(response.message, "Deployment accepted.")
        self.assertEqual(response.to_dict(), resp_dict)

    # ==========================================
    # 2. PAYLOAD BUILDER TESTS
    # ==========================================
    def test_payload_builder_frozen_contract(self):
        deployment = Deployment(
            deployment_number="DEP-000042",
            application_id=self.application.id,
            status="CREATED",
            repository_url="https://github.com/owner/freshtrack.git",
            branch="main",
            commit_hash="abcdef0123456789",
            triggered_by=self.user.id
        )
        self.db.add(deployment)
        self.db.commit()

        payload = LambdaPayloadBuilder.build(self.db, deployment)

        # Validate structure against frozen contract
        self.assertEqual(payload["deployment_id"], deployment.id)
        self.assertEqual(payload["deployment_number"], "DEP-000042")
        self.assertEqual(payload["application"]["id"], self.application.id)
        self.assertEqual(payload["application"]["name"], "FreshTrack")
        self.assertEqual(payload["repository"]["url"], "https://github.com/owner/freshtrack.git")
        self.assertEqual(payload["repository"]["branch"], "main")
        self.assertEqual(payload["repository"]["commit_hash"], "abcdef0123456789")
        self.assertEqual(payload["runtime"]["runtime"], "python")
        self.assertEqual(payload["build"]["framework"], "flask")
        self.assertEqual(payload["environment"]["APP_ENV"], "production")
        self.assertEqual(payload["environment"]["DATABASE_PASSWORD"], "super_secret_password_123")
        self.assertTrue(payload["health_check"]["enabled"])
        self.assertEqual(payload["deployment_preferences"]["deployment_strategy"], "recreate")

    def test_payload_builder_sanitization(self):
        deployment = Deployment(
            deployment_number="DEP-000043",
            application_id=self.application.id,
            status="CREATED",
            triggered_by=self.user.id
        )
        self.db.add(deployment)
        self.db.commit()

        payload = LambdaPayloadBuilder.build(self.db, deployment)
        sanitized = LambdaPayloadBuilder.sanitize_payload(payload, self.db)

        # Normal vars should be left untouched
        self.assertEqual(sanitized["environment"]["APP_ENV"], "production")
        # Secrets must be masked
        self.assertEqual(sanitized["environment"]["DATABASE_PASSWORD"], "********")
        # Ensure original payload was not modified in-place
        self.assertEqual(payload["environment"]["DATABASE_PASSWORD"], "super_secret_password_123")

    # ==========================================
    # 3. LAMBDA CLIENT TESTS (MOCKED BOTO3)
    # ==========================================
    @patch("boto3.client")
    def test_lambda_client_invoke_success_event(self, mock_boto_client):
        # Setup mock client
        mock_client_instance = MagicMock()
        mock_boto_client.return_value = mock_client_instance
        
        # Async invocation response (Status code 202)
        mock_client_instance.invoke.return_value = {
            "StatusCode": 202,
            "ResponseMetadata": {"RequestId": "exec_event_abc"}
        }

        cfg = LambdaConfig()
        cfg.invocation_type = "Event"
        client = LambdaClient(cfg)
        response = client.invoke({"dummy": "payload"})

        self.assertTrue(response.accepted)
        self.assertEqual(response.execution_id, "exec_event_abc")
        self.assertEqual(response.message, "Deployment accepted.")

        mock_client_instance.invoke.assert_called_once()

    @patch("boto3.client")
    def test_lambda_client_invoke_success_sync(self, mock_boto_client):
        # Setup mock client
        mock_client_instance = MagicMock()
        mock_boto_client.return_value = mock_client_instance

        # Sync invocation returns payload stream
        payload_stream = BytesIO(json.dumps({
            "accepted": True,
            "execution_id": "exec_sync_123",
            "message": "Sync handoff successful."
        }).encode("utf-8"))

        mock_client_instance.invoke.return_value = {
            "StatusCode": 200,
            "ResponseMetadata": {"RequestId": "exec_sync_metadata"},
            "Payload": payload_stream
        }

        cfg = LambdaConfig()
        cfg.invocation_type = "RequestResponse"
        client = LambdaClient(cfg)
        response = client.invoke({"dummy": "payload"})

        self.assertTrue(response.accepted)
        self.assertEqual(response.execution_id, "exec_sync_123")
        self.assertEqual(response.message, "Sync handoff successful.")

    @patch("boto3.client")
    def test_lambda_client_missing_credentials(self, mock_boto_client):
        mock_boto_client.side_effect = NoCredentialsError()

        cfg = LambdaConfig()
        client = LambdaClient(cfg)
        
        with self.assertRaises(AWSCredentialsMissingError):
            client.invoke({"dummy": "payload"})

    @patch("boto3.client")
    def test_lambda_client_resource_not_found(self, mock_boto_client):
        mock_client_instance = MagicMock()
        mock_boto_client.return_value = mock_client_instance
        
        # Simulate ResourceNotFoundException
        err_response = {"Error": {"Code": "ResourceNotFoundException", "Message": "Function not found"}}
        mock_client_instance.invoke.side_effect = ClientError(err_response, "invoke")

        cfg = LambdaConfig()
        client = LambdaClient(cfg)

        with self.assertRaises(LambdaNotFoundError):
            client.invoke({"dummy": "payload"})

    @patch("boto3.client")
    def test_lambda_client_access_denied(self, mock_boto_client):
        mock_client_instance = MagicMock()
        mock_boto_client.return_value = mock_client_instance

        err_response = {"Error": {"Code": "AccessDeniedException", "Message": "Access Denied"}}
        mock_client_instance.invoke.side_effect = ClientError(err_response, "invoke")

        cfg = LambdaConfig()
        client = LambdaClient(cfg)

        with self.assertRaises(LambdaAccessDeniedError):
            client.invoke({"dummy": "payload"})

    @patch("boto3.client")
    def test_lambda_client_connection_timeout(self, mock_boto_client):
        mock_client_instance = MagicMock()
        mock_boto_client.return_value = mock_client_instance

        # Simulate ConnectTimeoutError
        mock_client_instance.invoke.side_effect = ConnectTimeoutError(endpoint_url="lambda")

        cfg = LambdaConfig()
        client = LambdaClient(cfg)

        with self.assertRaises(LambdaInvocationTimeoutError):
            client.invoke({"dummy": "payload"})

    # ==========================================
    # 4. LAMBDA EXECUTOR TESTS
    # ==========================================
    @patch("aws.lambda_client.LambdaClient.invoke")
    def test_executor_state_transitions_success(self, mock_invoke):
        # Mock successful handoff response
        mock_invoke.return_value = LambdaResponse(
            accepted=True,
            execution_id="exec_accepted_99",
            message="Lambda handoff accepted successfully."
        )

        deployment = Deployment(
            deployment_number="DEP-000099",
            application_id=self.application.id,
            status="QUEUED",
            triggered_by=self.user.id
        )
        self.db.add(deployment)
        self.db.commit()

        executor = LambdaExecutor()
        res = executor.execute(deployment)

        self.assertTrue(res["accepted"])
        self.assertEqual(res["execution_id"], "exec_accepted_99")

        # Reload deployment status from DB to verify states
        self.db.refresh(deployment)
        self.assertEqual(deployment.status, "EXECUTION_ACCEPTED")

        events = self.db.query(DeploymentEvent).filter(DeploymentEvent.deployment_id == deployment.id).order_by(DeploymentEvent.created_at.asc()).all()
        
        self.assertEqual(events[0].status, "WAITING_FOR_EXECUTOR")
        self.assertEqual(events[1].status, "EXECUTION_ACCEPTED")
        self.assertIn("exec_accepted_99", events[1].message)

    @patch("aws.lambda_client.LambdaClient.invoke")
    def test_executor_state_transitions_failure(self, mock_invoke):
        # Mock invocation failure
        mock_invoke.side_effect = LambdaNotFoundError("Function not found.")

        deployment = Deployment(
            deployment_number="DEP-000088",
            application_id=self.application.id,
            status="QUEUED",
            triggered_by=self.user.id
        )
        self.db.add(deployment)
        self.db.commit()

        executor = LambdaExecutor()
        res = executor.execute(deployment)

        self.assertFalse(res["accepted"])
        self.assertIn("Function not found", res["message"])

        # Verify deployment status transitioned to FAILED
        self.db.refresh(deployment)
        self.assertEqual(deployment.status, "FAILED")
        self.assertIn("Function not found", deployment.error_message)

        # Verify failure event created
        events = self.db.query(DeploymentEvent).filter(DeploymentEvent.deployment_id == deployment.id).all()
        statuses = [e.status for e in events]
        self.assertIn("WAITING_FOR_EXECUTOR", statuses)
        self.assertIn("FAILED", statuses)

    # ==========================================
    # 5. INTEGRATION TEST (REAL LAMBDA CALL)
    # ==========================================
    @unittest.skipIf(not os.getenv("RUN_INTEGRATION_TESTS"), "Real integration test skipped. Enable by setting RUN_INTEGRATION_TESTS=true")
    def test_real_lambda_invocation_integration(self):
        # Provide real AWS configurations via environment variables before running
        real_key = os.getenv("REAL_AWS_ACCESS_KEY_ID")
        real_secret = os.getenv("REAL_AWS_SECRET_ACCESS_KEY")
        real_region = os.getenv("REAL_AWS_REGION", "us-east-1")
        real_func_name = os.getenv("REAL_AWS_LAMBDA_FUNCTION_NAME")

        if not real_key or not real_secret or not real_func_name:
            self.fail("AWS credentials and lambda function name are required to run integration tests.")

        Config.AWS_ACCESS_KEY_ID = real_key
        Config.AWS_SECRET_ACCESS_KEY = real_secret
        Config.AWS_REGION = real_region
        Config.AWS_LAMBDA_FUNCTION_NAME = real_func_name
        Config.AWS_LAMBDA_INVOCATION_TYPE = "Event"

        deployment = Deployment(
            deployment_number="DEP-INTEG-001",
            application_id=self.application.id,
            status="QUEUED",
            triggered_by=self.user.id
        )
        self.db.add(deployment)
        self.db.commit()

        executor = LambdaExecutor()
        res = executor.execute(deployment)

        print("[Integration Test Response]:", res)
        self.assertTrue(res["accepted"])
        self.assertIsNotNone(res.get("execution_id"))

        self.db.refresh(deployment)
        self.assertEqual(deployment.status, "EXECUTION_ACCEPTED")


if __name__ == "__main__":
    unittest.main()
