import os
import sys
import json
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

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
from app.models import User, Application, CloudAccount, Deployment
from services.credential_encryption_service import CredentialEncryptionService
from services.cloud_provider import AWSProvider
from services.cloud_account_services import (
    CloudAccountService,
    IAMPolicyAnalyzer,
    IAMPolicyGenerator
)
from services.deployment_executor import LambdaExecutor
from schemas.auth import ValidationError


class TestCloudAccounts(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()

        # Recreate tables for a clean test database run
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        self.db = SessionLocal()

        # Setup mock user A (Owner)
        self.username_a = "cloudtester"
        self.email_a = "cloud@deployhub.com"
        self.password_a = "Secr3tP@ssword1"
        
        reg_resp = self.app.post("/auth/register", json={
            "username": self.username_a,
            "email": self.email_a,
            "password": self.password_a,
            "full_name": "Cloud Tester"
        })
        self.assertEqual(reg_resp.status_code, 201)

        login_resp = self.app.post("/auth/login", json={
            "username": self.username_a,
            "password": self.password_a
        })
        self.assertEqual(login_resp.status_code, 200)
        self.token_a = login_resp.json["data"]["access_token"]
        self.headers_a = {"Authorization": f"Bearer {self.token_a}"}
        self.user_a_id = login_resp.json["data"]["user"]["id"]

    def tearDown(self):
        self.db.close()
        self.app_context.pop()

    # ==========================================
    # 1. ENCRYPTION & DECRYPTION TESTS
    # ==========================================
    def test_credential_encryption(self):
        secret = "my-super-secret-aws-key-12345"
        token = "temp-session-token-abc"

        encrypted_secret = CredentialEncryptionService.encrypt(secret)
        encrypted_token = CredentialEncryptionService.encrypt(token)

        self.assertNotEqual(secret, encrypted_secret)
        self.assertNotEqual(token, encrypted_token)

        decrypted_secret = CredentialEncryptionService.decrypt(encrypted_secret)
        decrypted_token = CredentialEncryptionService.decrypt(encrypted_token)

        self.assertEqual(secret, decrypted_secret)
        self.assertEqual(token, decrypted_token)

    # ==========================================
    # 2. PROVIDER & IAM ANALYSER TESTS
    # ==========================================
    @patch("boto3.Session")
    def test_aws_provider_validation(self, mock_session_class):
        mock_session_instance = MagicMock()
        mock_sts_client = MagicMock()
        mock_session_class.return_value = mock_session_instance
        mock_session_instance.client.return_value = mock_sts_client

        # Mock STS response
        mock_sts_client.get_caller_identity.return_value = {
            "Account": "123456789012",
            "Arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "UserId": "AIDASAMPLES"
        }

        provider = AWSProvider()
        res = provider.validate_credentials({
            "aws_access_key_id": "access_key",
            "aws_secret_access_key": "secret_key"
        })

        self.assertTrue(res["success"])
        self.assertEqual(res["account_id"], "123456789012")
        self.assertEqual(res["identity_name"], "deployhub-admin")
        self.assertEqual(res["status"], "connected")

    def test_iam_policy_generator(self):
        policy = IAMPolicyGenerator.generate()
        self.assertEqual(policy["Version"], "2012-10-17")
        self.assertTrue(any(stmt["Effect"] == "Allow" for stmt in policy["Statement"]))

    # ==========================================
    # 3. SERVICE CRUD TESTS
    # ==========================================
    @patch("services.cloud_provider.AWSProvider.validate_credentials")
    def test_cloud_account_crud(self, mock_validate):
        mock_validate.return_value = {
            "success": True,
            "account_id": "123456789012",
            "arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "identity_name": "deployhub-admin",
            "status": "connected",
            "last_validated_at": datetime.now(timezone.utc)
        }

        # Create
        account = CloudAccountService.connect_cloud_account(
            db=self.db,
            owner_id=self.user_a_id,
            data={
                "account_name": "Personal Dev AWS",
                "aws_access_key_id": "AKIAXYZ",
                "aws_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "default_region": "us-east-1"
            }
        )
        self.assertEqual(account.account_name, "Personal Dev AWS")
        self.assertEqual(account.status, "connected")

        # Read
        retrieved = CloudAccountService.get_cloud_account(self.db, account.id, self.user_a_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.account_name, "Personal Dev AWS")

        # Update
        updated = CloudAccountService.update_cloud_account(
            db=self.db,
            account_id=account.id,
            owner_id=self.user_a_id,
            data={"account_name": "Work AWS"}
        )
        self.assertEqual(updated.account_name, "Work AWS")

        # Delete
        success = CloudAccountService.delete_cloud_account(self.db, account.id, self.user_a_id)
        self.assertTrue(success)
        self.assertIsNone(CloudAccountService.get_cloud_account(self.db, account.id, self.user_a_id))

    # ==========================================
    # 4. REST API ROUTES TESTS
    # ==========================================
    @patch("services.cloud_provider.AWSProvider.validate_credentials")
    def test_api_routes(self, mock_validate):
        mock_validate.return_value = {
            "success": True,
            "account_id": "123456789012",
            "arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "identity_name": "deployhub-admin",
            "status": "connected",
            "last_validated_at": datetime.now(timezone.utc)
        }

        # Connect Endpoint
        conn_resp = self.app.post("/cloud-accounts/connect", json={
            "account_name": "Production AWS",
            "aws_access_key_id": "AKIAXYZ",
            "aws_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "default_region": "ap-south-1"
        }, headers=self.headers_a)
        self.assertEqual(conn_resp.status_code, 201)
        account_id = conn_resp.json["data"]["account"]["id"]

        # Get List Endpoint
        list_resp = self.app.get("/cloud-accounts", headers=self.headers_a)
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json["data"]), 1)

        # Get Detail Endpoint
        detail_resp = self.app.get(f"/cloud-accounts/{account_id}", headers=self.headers_a)
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.json["data"]["account_name"], "Production AWS")

        # Validate Endpoint
        val_resp = self.app.post(f"/cloud-accounts/{account_id}/validate", headers=self.headers_a)
        self.assertEqual(val_resp.status_code, 200)
        self.assertTrue(val_resp.json["success"])

        # Recommended Policy Endpoint
        policy_resp = self.app.get(f"/cloud-accounts/{account_id}/recommended-policy", headers=self.headers_a)
        self.assertEqual(policy_resp.status_code, 200)
        self.assertIn("policy", policy_resp.json["data"])

        # Delete Endpoint
        del_resp = self.app.delete(f"/cloud-accounts/{account_id}", headers=self.headers_a)
        self.assertEqual(del_resp.status_code, 200)

    # ==========================================
    # 5. APPLICATION DYNAMIC SESSION INTEGRATION
    # ==========================================
    @patch("services.cloud_provider.AWSProvider.validate_credentials")
    @patch("aws.lambda_client.LambdaClient.invoke")
    def test_application_cloud_account_deploy(self, mock_invoke, mock_validate):
        mock_validate.return_value = {
            "success": True,
            "account_id": "123456789012",
            "arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "identity_name": "deployhub-admin",
            "status": "connected",
            "last_validated_at": datetime.now(timezone.utc)
        }

        # Create cloud account
        account = CloudAccountService.connect_cloud_account(
            db=self.db,
            owner_id=self.user_a_id,
            data={
                "account_name": "Production Account",
                "aws_access_key_id": "AKIAXYZ",
                "aws_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "default_region": "ap-south-1"
            }
        )

        # Create application and link it to cloud account
        app = Application(
            name="My AWS Service",
            slug="my-aws-service",
            repository_url="https://github.com/mockowner/my-aws-service.git",
            owner_id=self.user_a_id,
            cloud_account_id=account.id
        )
        self.db.add(app)
        self.db.commit()

        # Retrieve and verify switching
        self.assertEqual(app.cloud_account_id, account.id)

        deployment = Deployment(
            deployment_number="DEP-10001",
            application_id=app.id,
            status="QUEUED",
            triggered_by=self.user_a_id
        )
        self.db.add(deployment)
        self.db.commit()

        # Mock the invoke return value
        from aws.lambda_response import LambdaResponse
        mock_invoke.return_value = LambdaResponse(
            accepted=True,
            execution_id="exec_11111",
            message="Mock deployment executed."
        )

        executor = LambdaExecutor()
        res = executor.execute(deployment)

        self.assertTrue(res["accepted"])
        self.assertEqual(res["execution_id"], "exec_11111")
        self.assertEqual(mock_invoke.call_count, 1)

    # ==========================================
    # 6. ASSUME ROLE AUTHENTICATION
    # ==========================================
    @patch("boto3.Session")
    def test_assume_role_authentication(self, mock_session_class):
        mock_session_instance = MagicMock()
        mock_sts_client = MagicMock()
        mock_session_class.return_value = mock_session_instance
        mock_session_instance.client.return_value = mock_sts_client

        # Mock AssumeRole response
        mock_sts_client.assume_role.return_value = {
            "Credentials": {
                "AccessKeyId": "ASIAXYZ_TEMP",
                "SecretAccessKey": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY_TEMP",
                "SessionToken": "TEMP_SESSION_TOKEN",
                "Expiration": datetime.now(timezone.utc)
            }
        }
        mock_sts_client.get_caller_identity.return_value = {
            "Account": "987654321098",
            "Arn": "arn:aws:iam::987654321098:role/DeployHubExecutorRole",
            "UserId": "AROASAMPLES"
        }

        # Connect AssumeRole account
        account = CloudAccountService.connect_cloud_account(
            db=self.db,
            owner_id=self.user_a_id,
            data={
                "account_name": "AssumeRole AWS",
                "authentication_method": "ASSUME_ROLE",
                "role_arn": "arn:aws:iam::987654321098:role/DeployHubExecutorRole",
                "external_id": "DH-12345",
                "default_region": "us-west-2"
            }
        )
        self.assertEqual(account.authentication_method, "ASSUME_ROLE")
        self.assertEqual(account.status, "connected")
        self.assertEqual(account.account_id, "987654321098")

    # ==========================================
    # 7. CREDENTIAL ROTATION
    # ==========================================
    @patch("services.cloud_provider.AWSProvider.validate_credentials")
    def test_credential_rotation(self, mock_validate):
        mock_validate.return_value = {
            "success": True,
            "account_id": "123456789012",
            "arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "identity_name": "deployhub-admin",
            "status": "connected",
            "last_validated_at": datetime.now(timezone.utc)
        }

        account = CloudAccountService.connect_cloud_account(
            db=self.db,
            owner_id=self.user_a_id,
            data={
                "account_name": "Rotation Target Account",
                "aws_access_key_id": "OLD_KEY",
                "aws_secret_access_key": "OLD_SECRET",
                "default_region": "ap-south-1"
            }
        )
        self.assertEqual(account.credential_version, 1)

        # Call Rotation API Route
        rot_resp = self.app.post(f"/cloud-accounts/{account.id}/rotate", json={
            "aws_access_key_id": "NEW_KEY",
            "aws_secret_access_key": "NEW_SECRET"
        }, headers=self.headers_a)

        self.assertEqual(rot_resp.status_code, 200)
        self.assertEqual(rot_resp.json["data"]["account"]["credential_version"], 2)
        self.assertIsNotNone(rot_resp.json["data"]["account"]["rotated_at"])

    # ==========================================
    # 8. APPLICATION LINKING & SWITCHING
    # ==========================================
    @patch("services.cloud_provider.AWSProvider.validate_credentials")
    def test_application_linking_endpoints(self, mock_validate):
        mock_validate.return_value = {
            "success": True,
            "account_id": "123456789012",
            "arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "identity_name": "deployhub-admin",
            "status": "connected",
            "last_validated_at": datetime.now(timezone.utc)
        }

        account = CloudAccountService.connect_cloud_account(
            db=self.db,
            owner_id=self.user_a_id,
            data={
                "account_name": "Wizard Linking AWS",
                "aws_access_key_id": "AKIAXYZ",
                "aws_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "default_region": "ap-south-1"
            }
        )

        app = Application(
            name="Wizard App",
            slug="wizard-app",
            repository_url="https://github.com/mockowner/wizard-app.git",
            owner_id=self.user_a_id
        )
        self.db.add(app)
        self.db.commit()

        # Link endpoint
        link_resp = self.app.put(f"/applications/{app.id}/cloud-account", json={
            "cloud_account_id": account.id
        }, headers=self.headers_a)
        self.assertEqual(link_resp.status_code, 200)

        # Get linked endpoint
        get_resp = self.app.get(f"/applications/{app.id}/cloud-account", headers=self.headers_a)
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.json["data"]["account_name"], "Wizard Linking AWS")

        # Unlink/Delete linked endpoint
        del_resp = self.app.delete(f"/applications/{app.id}/cloud-account", headers=self.headers_a)
        self.assertEqual(del_resp.status_code, 200)

        # Verify unlinked
        get_resp2 = self.app.get(f"/applications/{app.id}/cloud-account", headers=self.headers_a)
        self.assertEqual(get_resp2.status_code, 200)
        self.assertIsNone(get_resp2.json["data"])

    # ==========================================
    # 9. SETUP WIZARD GRANULAR READINESS
    # ==========================================
    @patch("services.cloud_provider.AWSProvider.validate_credentials")
    def test_setup_wizard_readiness_endpoint(self, mock_validate):
        mock_validate.return_value = {
            "success": True,
            "account_id": "123456789012",
            "arn": "arn:aws:iam::123456789012:user/deployhub-admin",
            "identity_name": "deployhub-admin",
            "status": "connected",
            "last_validated_at": datetime.now(timezone.utc)
        }

        account = CloudAccountService.connect_cloud_account(
            db=self.db,
            owner_id=self.user_a_id,
            data={
                "account_name": "Wizard Readiness AWS",
                "aws_access_key_id": "mock_access_key",
                "aws_secret_access_key": "mock_secret_key",
                "default_region": "ap-south-1"
            }
        )

        readiness_resp = self.app.get(f"/cloud-accounts/{account.id}/readiness", headers=self.headers_a)
        self.assertEqual(readiness_resp.status_code, 200)
        self.assertEqual(readiness_resp.json["data"]["readiness_score"], 100)
        self.assertEqual(readiness_resp.json["data"]["overall_status"], "PASS")


if __name__ == "__main__":
    unittest.main()
