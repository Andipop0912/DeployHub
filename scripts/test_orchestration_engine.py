import os
import sys
import unittest
from datetime import datetime, timezone

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

# pyrefly: ignore [missing-import]
from config import Config
Config.DATABASE_URL = "sqlite:///:memory:"

import importlib.util
spec = importlib.util.spec_from_file_location("backend_app", os.path.join(backend_path, "app.py"))
backend_app = importlib.util.module_from_spec(spec)
sys.modules["backend_app"] = backend_app
spec.loader.exec_module(backend_app)
app = backend_app.app

# pyrefly: ignore [missing-import]
from app.db.database import SessionLocal, engine
# pyrefly: ignore [missing-import]
from app.db.base import Base
# pyrefly: ignore [missing-import]
from app.models import User, Application, Repository, BuildConfiguration, RuntimeConfiguration, HealthCheckConfiguration, DeploymentPreference, Deployment
# pyrefly: ignore [missing-import]
from services.cloud_orchestration_engine import CloudOrchestrationEngine
# pyrefly: ignore [missing-import]
from services.deployment_executor import LambdaExecutor
# pyrefly: ignore [missing-import]
from services.executor_factory import ExecutorFactory


class TestCloudOrchestrationEngine(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()

        # Recreate tables for a clean test database run
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        self.db = SessionLocal()

        # Setup mock user A (Owner)
        self.username_a = "owneruser"
        self.email_a = "owner@deployhub.com"
        self.password_a = "Secr3tP@ssword1"
        reg_resp_a = self.app.post("/auth/register", json={
            "username": self.username_a,
            "email": self.email_a,
            "password": self.password_a,
            "full_name": "App Owner"
        })
        self.assertEqual(reg_resp_a.status_code, 201)

        login_resp_a = self.app.post("/auth/login", json={
            "username": self.username_a,
            "password": self.password_a
        })
        self.assertEqual(login_resp_a.status_code, 200)
        self.token_a = login_resp_a.json["data"]["access_token"]
        self.headers_a = {"Authorization": f"Bearer {self.token_a}"}
        self.user_a_id = login_resp_a.json["data"]["user"]["id"]

        # Setup mock user B (Non-Owner)
        self.username_b = "otheruser"
        self.email_b = "other@deployhub.com"
        self.password_b = "Secr3tP@ssword2"
        reg_resp_b = self.app.post("/auth/register", json={
            "username": self.username_b,
            "email": self.email_b,
            "password": self.password_b,
            "full_name": "Non Owner"
        })
        self.assertEqual(reg_resp_b.status_code, 201)

        login_resp_b = self.app.post("/auth/login", json={
            "username": self.username_b,
            "password": self.password_b
        })
        self.assertEqual(login_resp_b.status_code, 200)
        self.token_b = login_resp_b.json["data"]["access_token"]
        self.headers_b = {"Authorization": f"Bearer {self.token_b}"}

        # Mock AWS Lambda invocation to keep unit tests isolated and credential-free
        from unittest.mock import patch
        from aws.lambda_response import LambdaResponse
        self.lambda_patcher = patch("aws.lambda_client.LambdaClient.invoke")
        self.mock_invoke = self.lambda_patcher.start()
        self.mock_invoke.return_value = LambdaResponse(
            accepted=True,
            execution_id="mock_execution_id",
            message="Deployment accepted for execution."
        )

    def tearDown(self):
        self.lambda_patcher.stop()
        self.db.close()
        self.app_context.pop()

    def make_app_ready(self, app_id):
        # Repository configuration
        repo = self.db.query(Repository).filter(Repository.application_id == app_id).first()
        if not repo:
            repo = Repository(application_id=app_id)
            self.db.add(repo)
        repo.provider = "github"
        repo.repository_owner = "testowner"
        repo.repository_name = "testrepo"
        repo.repository_url = "https://github.com/testowner/testrepo.git"
        repo.clone_url = "https://github.com/testowner/testrepo.git"
        repo.current_branch = "main"
        repo.last_commit_hash = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0"
        repo.is_connected = True
        repo.health = "healthy"
        repo.framework = "flask"
        repo.language = "python"

        # Build Configuration
        build = BuildConfiguration(
            application_id=app_id,
            framework="flask",
            language="python",
            runtime="python",
            build_command="pip install -r requirements.txt",
            run_command="python app.py",
            healthcheck_path="/health",
            healthcheck_port=5000,
            exposed_port=5000
        )
        self.db.add(build)

        # Runtime Configuration
        runtime = RuntimeConfiguration(
            application_id=app_id,
            runtime="python",
            runtime_version="3.10",
            port=5000,
            startup_timeout=30,
            working_directory="/app",
            startup_file="app.py"
        )
        self.db.add(runtime)

        # Health Check Configuration
        hc = HealthCheckConfiguration(
            application_id=app_id,
            enabled=True,
            endpoint="/health",
            interval_seconds=30,
            timeout_seconds=10,
            success_threshold=2,
            failure_threshold=3
        )
        self.db.add(hc)

        # Deployment Preference
        pref = DeploymentPreference(
            application_id=app_id,
            auto_deploy=True,
            deployment_strategy="recreate",
            restart_policy="always",
            max_deployment_duration=300,
            deployment_timeout=60
        )
        self.db.add(pref)

        self.db.commit()

    def test_deployment_orchestration_success(self):
        # 1. Create Application
        app_resp = self.app.post("/applications", json={
            "name": "Orchestrated App",
            "repository_url": "https://github.com/testowner/testrepo.git",
            "default_branch": "main",
            "framework": "flask"
        }, headers=self.headers_a)
        self.assertEqual(app_resp.status_code, 201)
        app_id = app_resp.json["data"]["id"]

        # Make the app ready for deployment (configure all sub-modules)
        self.make_app_ready(app_id)

        # 2. Trigger deployment orchestration via API
        deploy_resp = self.app.post(f"/applications/{app_id}/deploy", json={
            "branch": "main",
            "environment": "production"
        }, headers=self.headers_a)

        if deploy_resp.status_code != 202:
            print("DEPLOY_RESP_JSON:", deploy_resp.json)

        self.assertEqual(deploy_resp.status_code, 202)
        self.assertTrue(deploy_resp.json["success"])
        self.assertEqual(deploy_resp.json["message"], "Deployment accepted.")
        
        dep_data = deploy_resp.json["data"]
        self.assertIsNotNone(dep_data["deployment_id"])
        self.assertIsNotNone(dep_data["deployment_number"])
        self.assertEqual(dep_data["status"], "EXECUTION_ACCEPTED")

        # Verify deployment and events in DB
        dep_id = dep_data["deployment_id"]
        deployment = self.db.query(Deployment).filter(Deployment.id == dep_id).first()
        self.assertIsNotNone(deployment)
        self.assertEqual(deployment.status, "EXECUTION_ACCEPTED")
        self.assertEqual(deployment.branch, "main")
        self.assertEqual(deployment.environment, "production")

        # Verify deployment events: CREATED -> QUEUED -> WAITING_FOR_EXECUTOR -> EXECUTION_ACCEPTED -> EXECUTION_ACCEPTED
        self.assertGreaterEqual(len(deployment.events), 5)
        self.assertEqual(deployment.events[0].status, "CREATED")
        self.assertEqual(deployment.events[1].status, "QUEUED")
        self.assertEqual(deployment.events[2].status, "WAITING_FOR_EXECUTOR")
        self.assertEqual(deployment.events[3].status, "EXECUTION_ACCEPTED")
        self.assertEqual(deployment.events[4].status, "EXECUTION_ACCEPTED")

    def test_deployment_orchestration_ownership_failure(self):
        # 1. Create Application as User A (Owner)
        app_resp = self.app.post("/applications", json={
            "name": "User A App",
            "repository_url": "https://github.com/testowner/testrepo.git",
            "default_branch": "main",
            "framework": "flask"
        }, headers=self.headers_a)
        self.assertEqual(app_resp.status_code, 201)
        app_id = app_resp.json["data"]["id"]

        # 2. Try to trigger deployment as User B (Non-Owner)
        deploy_resp = self.app.post(f"/applications/{app_id}/deploy", json={}, headers=self.headers_b)
        
        self.assertEqual(deploy_resp.status_code, 403)
        self.assertFalse(deploy_resp.json["success"])
        self.assertEqual(deploy_resp.json["message"], "Access denied")
        self.assertIn("ownership", deploy_resp.json["error"])

    def test_deployment_orchestration_not_found_failure(self):
        # Trigger deployment for non-existent application ID
        deploy_resp = self.app.post("/applications/9999/deploy", json={}, headers=self.headers_a)
        
        self.assertEqual(deploy_resp.status_code, 404)
        self.assertFalse(deploy_resp.json["success"])
        self.assertEqual(deploy_resp.json["message"], "Application not found")
        self.assertIn("application", deploy_resp.json["error"])

    def test_deployment_orchestration_readiness_failure(self):
        # 1. Create Application (But do not configure repository or other readiness details)
        app_resp = self.app.post("/applications", json={
            "name": "Unconfigured App",
            "repository_url": "https://github.com/testowner/testrepo.git",
            "default_branch": "main",
            "framework": "flask"
        }, headers=self.headers_a)
        self.assertEqual(app_resp.status_code, 201)
        app_id = app_resp.json["data"]["id"]

        # 2. Trigger deployment (Should fail because app is not ready)
        deploy_resp = self.app.post(f"/applications/{app_id}/deploy", json={}, headers=self.headers_a)
        
        self.assertEqual(deploy_resp.status_code, 400)
        self.assertFalse(deploy_resp.json["success"])
        self.assertEqual(deploy_resp.json["message"], "Application readiness check failed")
        self.assertIn("readiness", deploy_resp.json["error"])

    def test_executor_stub_and_factory(self):
        # Test Executor Factory and LambdaExecutor behavior directly
        app = Application(
            name="Dummy App",
            slug="dummy-app",
            repository_url="https://github.com/testowner/testrepo.git",
            owner_id=self.user_a_id
        )
        self.db.add(app)
        self.db.commit()

        deployment = Deployment(
            deployment_number="DEP-MOCK01",
            application_id=app.id,
            status="QUEUED",
            triggered_by=self.user_a_id
        )
        self.db.add(deployment)
        self.db.commit()

        executor = ExecutorFactory.get_executor(deployment)
        self.assertIsInstance(executor, LambdaExecutor)

        res = executor.execute(deployment)
        self.assertTrue(res["accepted"])
        self.assertEqual(res["executor"], "lambda")
        self.assertEqual(res["message"], "Deployment accepted for execution.")


if __name__ == "__main__":
    unittest.main()
