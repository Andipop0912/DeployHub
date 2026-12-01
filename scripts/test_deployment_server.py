import os
import sys
import unittest
import json
from unittest.mock import patch, MagicMock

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
from backend_app import app
from app.db.database import SessionLocal, Base, engine
from app.models.user import User
from app.models.cloud_account import CloudAccount
from app.models.deployment_server import DeploymentServer
from app.models.application import Application

class TestDeploymentServerAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create tables in the test database (assuming SQLite in-memory or test db)
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.app = app.test_client()
        self.db = SessionLocal()
        
        # Clean up existing test data
        self.db.query(Application).delete()
        self.db.query(DeploymentServer).delete()
        self.db.query(CloudAccount).delete()
        self.db.query(User).delete()
        self.db.commit()

        # Set up Flask app context
        self.app_context = app.app_context()
        self.app_context.push()

        # Register and login a test user
        self.username = "server_tester"
        self.password = "Password123!"
        
        self.app.post("/auth/register", json={
            "username": self.username,
            "email": "tester@deployhub.com",
            "password": self.password,
            "full_name": "Server Tester"
        })

        login_resp = self.app.post("/auth/login", json={
            "username": self.username,
            "password": self.password
        })
        self.token = login_resp.json["data"]["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.user_id = login_resp.json["data"]["user"]["id"]

        # Create a test cloud account for this user
        self.cloud_account = CloudAccount(
            owner_id=self.user_id,
            provider="aws",
            account_name="Test AWS Account",
            default_region="us-east-1",
            authentication_method="ACCESS_KEY",
            status="connected"
        )
        self.db.add(self.cloud_account)
        self.db.commit()
        self.db.refresh(self.cloud_account)

    def tearDown(self):
        self.db.close()
        self.app_context.pop()

    def test_create_deployment_server(self):
        """Test creating a new deployment server"""
        payload = {
            "name": "Prod Server 1",
            "cloud_account_id": self.cloud_account.id,
            "region": "us-east-1",
            "instance_type": "t3.medium"
        }
        
        response = self.app.post(
            "/deployment-servers",
            data=json.dumps(payload),
            content_type='application/json',
            headers=self.headers
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["name"], "Prod Server 1")
        self.assertEqual(data["data"]["status"], "CREATING")
        self.assertEqual(data["data"]["cloud_account_id"], self.cloud_account.id)
        
        # Verify it was saved to DB
        server = self.db.query(DeploymentServer).filter_by(name="Prod Server 1").first()
        self.assertIsNotNone(server)

    @patch("routes.deployment_server.DeploymentServerProvisioningService.provision_server_async")
    def test_create_deployment_server_with_auto_provision(self, mock_provision):
        """Test creating a new deployment server with auto_provision flag triggers Lambda logic"""
        payload = {
            "name": "Auto Provisioned Server",
            "cloud_account_id": self.cloud_account.id,
            "region": "us-east-1",
            "instance_type": "t3.medium",
            "auto_provision": True
        }
        
        response = self.app.post(
            "/deployment-servers",
            data=json.dumps(payload),
            content_type='application/json',
            headers=self.headers
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(data["success"])
        
        server = self.db.query(DeploymentServer).filter_by(name="Auto Provisioned Server").first()
        self.assertIsNotNone(server)
        
        # Verify the background task was called with the right IDs
        mock_provision.assert_called_once_with(server.id, self.user_id)

    def test_create_deployment_server_duplicate_name(self):
        """Test creating a server with a duplicate name in same account fails"""
        server = DeploymentServer(
            cloud_account_id=self.cloud_account.id,
            name="Duplicate Server",
            region="us-east-1"
        )
        self.db.add(server)
        self.db.commit()
        
        payload = {
            "name": "Duplicate Server",
            "cloud_account_id": self.cloud_account.id,
            "region": "us-east-1",
            "instance_type": "t3.medium"
        }
        
        response = self.app.post(
            "/deployment-servers",
            data=json.dumps(payload),
            content_type='application/json',
            headers=self.headers
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertFalse(json.loads(response.data)["success"])

    def test_get_deployment_servers(self):
        """Test retrieving all deployment servers for a user"""
        server1 = DeploymentServer(cloud_account_id=self.cloud_account.id, name="Server A")
        server2 = DeploymentServer(cloud_account_id=self.cloud_account.id, name="Server B")
        self.db.add_all([server1, server2])
        self.db.commit()
        
        response = self.app.get(
            "/deployment-servers",
            headers=self.headers
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(data["success"])
        self.assertEqual(len(data["data"]), 2)

    def test_update_deployment_server(self):
        """Test updating deployment server metadata"""
        server = DeploymentServer(cloud_account_id=self.cloud_account.id, name="Server to Update")
        self.db.add(server)
        self.db.commit()
        self.db.refresh(server)
        
        payload = {
            "status": "WAITING_FOR_AGENT",
            "docker_installed": True,
            "public_ip": "192.168.1.1",
            "agent_status": "OFFLINE",
            "bootstrap_version": "1.0"
        }
        
        response = self.app.patch(
            f"/deployment-servers/{server.id}",
            data=json.dumps(payload),
            content_type='application/json',
            headers=self.headers
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["data"]["status"], "WAITING_FOR_AGENT")
        self.assertTrue(data["data"]["docker_installed"])
        self.assertEqual(data["data"]["public_ip"], "192.168.1.1")
        self.assertEqual(data["data"]["agent_status"], "OFFLINE")
        self.assertEqual(data["data"]["bootstrap_version"], "1.0")

    def test_delete_deployment_server(self):
        """Test deleting a deployment server with no applications attached"""
        server = DeploymentServer(cloud_account_id=self.cloud_account.id, name="Server to Delete")
        self.db.add(server)
        self.db.commit()
        self.db.refresh(server)
        
        response = self.app.delete(
            f"/deployment-servers/{server.id}",
            headers=self.headers
        )
        
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(data["success"])
        
        # Verify it's gone
        deleted_server = self.db.query(DeploymentServer).filter_by(id=server.id).first()
        self.assertIsNone(deleted_server)

    def test_delete_deployment_server_with_applications(self):
        """Test that deleting a server with attached applications fails"""
        server = DeploymentServer(cloud_account_id=self.cloud_account.id, name="Active Server")
        self.db.add(server)
        self.db.commit()
        self.db.refresh(server)
        
        app_record = Application(
            name="Test App",
            slug="test-app-1",
            repository_url="https://github.com/test/repo",
            owner_id=self.user_id,
            cloud_account_id=self.cloud_account.id,
            deployment_server_id=server.id
        )
        self.db.add(app_record)
        self.db.commit()
        
        response = self.app.delete(
            f"/deployment-servers/{server.id}",
            headers=self.headers
        )
        
        self.assertEqual(response.status_code, 400)
        
        # Verify it still exists
        existing_server = self.db.query(DeploymentServer).filter_by(id=server.id).first()
        self.assertIsNotNone(existing_server)

    @patch("services.jenkins_client.requests.get")
    def test_jenkins_get_metadata(self, mock_get):
        """Test retrieving Jenkins metadata for a server"""
        from services.credential_encryption_service import CredentialEncryptionService
        server = DeploymentServer(
            cloud_account_id=self.cloud_account.id, 
            name="Jenkins Server",
            jenkins_url="http://192.168.1.1:8080",
            jenkins_version="2.401",
            jenkins_status="ONLINE",
            jenkins_username="deployhub_service_account",
            jenkins_api_token=CredentialEncryptionService.encrypt("secret_token")
        )
        self.db.add(server)
        self.db.commit()
        
        response = self.app.get(f"/deployment-servers/{server.id}/jenkins", headers=self.headers)
        data = json.loads(response.data)
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["status"], "ONLINE")
        self.assertEqual(data["data"]["version"], "2.401")
        self.assertEqual(data["data"]["url"], "http://192.168.1.1:8080")

    @patch("services.jenkins_client.requests.get")
    def test_jenkins_test_connection(self, mock_get):
        """Test the Jenkins test connection endpoint"""
        from services.credential_encryption_service import CredentialEncryptionService
        server = DeploymentServer(
            cloud_account_id=self.cloud_account.id, 
            name="Jenkins Test Server",
            jenkins_url="http://192.168.1.1:8080",
            jenkins_username="deployhub_service_account",
            jenkins_api_token=CredentialEncryptionService.encrypt("secret_token")
        )
        self.db.add(server)
        self.db.commit()

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"X-Jenkins": "2.401"}
        mock_get.return_value = mock_resp

        response = self.app.post(f"/deployment-servers/{server.id}/jenkins/test", headers=self.headers)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(data["success"])
        self.assertTrue(data["data"]["success"])
        self.assertEqual(data["data"]["version"], "2.401")
        mock_get.assert_called_once()

    @patch("services.jenkins_client.requests.get")
    def test_jenkins_sync_metadata(self, mock_get):
        """Test syncing Jenkins metadata from the server"""
        from services.credential_encryption_service import CredentialEncryptionService
        server = DeploymentServer(
            cloud_account_id=self.cloud_account.id, 
            name="Jenkins Sync Server",
            jenkins_url="http://192.168.1.1:8080",
            jenkins_username="deployhub_service_account",
            jenkins_api_token=CredentialEncryptionService.encrypt("secret_token"),
            jenkins_status="OFFLINE"
        )
        self.db.add(server)
        self.db.commit()

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"X-Jenkins": "2.401.1"}
        mock_get.return_value = mock_resp

        response = self.app.post(f"/deployment-servers/{server.id}/jenkins/sync", headers=self.headers)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["status"], "ONLINE")
        self.assertEqual(data["data"]["version"], "2.401.1")

    @patch("services.jenkins_client.requests.get")
    def test_jenkins_get_jobs(self, mock_get):
        """Test retrieving Jenkins jobs"""
        from services.credential_encryption_service import CredentialEncryptionService
        server = DeploymentServer(
            cloud_account_id=self.cloud_account.id, 
            name="Jenkins Jobs Server",
            jenkins_url="http://192.168.1.1:8080",
            jenkins_username="deployhub_service_account",
            jenkins_api_token=CredentialEncryptionService.encrypt("secret_token")
        )
        self.db.add(server)
        self.db.commit()

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"jobs": [{"name": "test-pipeline", "url": "http://192.168.1.1:8080/job/test-pipeline", "color": "blue"}]}
        mock_get.return_value = mock_resp

        response = self.app.get(f"/deployment-servers/{server.id}/jenkins/jobs", headers=self.headers)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(data["success"])
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["data"][0]["name"], "test-pipeline")

if __name__ == '__main__':
    unittest.main()
