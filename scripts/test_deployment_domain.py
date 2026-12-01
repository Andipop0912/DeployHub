import os
import sys
import unittest
from datetime import datetime, timezone

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

# pyrefly: ignore [missing-import]
from config import Config
Config.DATABASE_URL = "sqlite:///test_deployhub.db"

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
from app.models import User, Application, Repository, BuildConfiguration, RuntimeConfiguration, EnvironmentVariable, HealthCheckConfiguration, DeploymentPreference

class TestDeploymentDomain(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        # Recreate tables for a clean test database run
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        
        self.db = SessionLocal()
        
        # Setup mock user
        self.username = "testarchitect"
        self.email = "architect@deployhub.com"
        self.password = "Secr3tP@ssword"
        
        # Register user
        reg_resp = self.app.post("/auth/register", json={
            "username": self.username,
            "email": self.email,
            "password": self.password,
            "full_name": "Lead Architect"
        })
        self.assertEqual(reg_resp.status_code, 201)
        
        # Login user
        login_resp = self.app.post("/auth/login", json={
            "username": self.username,
            "password": self.password
        })
        self.assertEqual(login_resp.status_code, 200)
        self.token = login_resp.json["data"]["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.user_id = login_resp.json["data"]["user"]["id"]

    def tearDown(self):
        self.db.close()
        self.app_context.pop()

    @classmethod
    def tearDownClass(cls):
        import os
        db_file = os.path.join(backend_path, "test_deployhub.db")
        if os.path.exists(db_file):
            try:
                os.remove(db_file)
            except Exception:
                pass

    def make_app_ready(self, app_id):
        # 1. Repository configuration
        # 1. Repository configuration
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
        
        # 2. Build Configuration
        build = self.db.query(BuildConfiguration).filter(BuildConfiguration.application_id == app_id).first()
        if not build:
            build = BuildConfiguration(application_id=app_id)
            self.db.add(build)
        build.framework = "flask"
        build.language = "python"
        build.build_command = "pip install -r requirements.txt"
        build.run_command = "python app.py"
        
        # 3. Runtime Configuration
        runtime = self.db.query(RuntimeConfiguration).filter(RuntimeConfiguration.application_id == app_id).first()
        if not runtime:
            runtime = RuntimeConfiguration(application_id=app_id)
            self.db.add(runtime)
        runtime.runtime = "python"
        runtime.runtime_version = "3.10"
        runtime.port = 5000
        runtime.startup_timeout = 30
        runtime.working_directory = "/app"
        
        # 4. Environment Variables
        # No required variables by default, so environment is ready
        
        # 5. Health Check Configuration
        hc = self.db.query(HealthCheckConfiguration).filter(HealthCheckConfiguration.application_id == app_id).first()
        if not hc:
            hc = HealthCheckConfiguration(application_id=app_id)
            self.db.add(hc)
        hc.enabled = True
        hc.endpoint = "/health"
        hc.interval_seconds = 30
        hc.timeout_seconds = 10
        hc.success_threshold = 2
        hc.failure_threshold = 3
        
        # 6. Deployment Preference
        pref = self.db.query(DeploymentPreference).filter(DeploymentPreference.application_id == app_id).first()
        if not pref:
            pref = DeploymentPreference(application_id=app_id)
            self.db.add(pref)
        pref.auto_deploy = True
        pref.deployment_strategy = "recreate"
        pref.restart_policy = "always"
        pref.max_deployment_duration = 300
        pref.deployment_timeout = 60
        
        self.db.commit()

    def test_deployment_workflow(self):
        # 1. Create Application
        app_resp = self.app.post("/applications", json={
            "name": "Architect App",
            "repository_url": "https://github.com/testowner/testrepo.git",
            "default_branch": "main",
            "framework": "flask"
        }, headers=self.headers)
        self.assertEqual(app_resp.status_code, 201)
        app_id = app_resp.json["data"]["id"]

        # 2. Verify Deployment Creation Fails when NOT Ready
        deploy_fail = self.app.post("/deployments", json={
            "application_id": app_id,
            "deployment_mode": "auto"
        }, headers=self.headers)
        self.assertEqual(deploy_fail.status_code, 422)
        self.assertFalse(deploy_fail.json["success"])
        self.assertIn("Application is not ready", deploy_fail.json["errors"]["readiness"])

        # 3. Make App Ready and Verify Readiness
        self.make_app_ready(app_id)
        readiness_resp = self.app.get(f"/applications/{app_id}/readiness", headers=self.headers)
        self.assertEqual(readiness_resp.status_code, 200)
        self.assertTrue(readiness_resp.json["data"]["overall_ready"])

        # 4. Create Deployment successfully
        deploy_ok = self.app.post("/deployments", json={
            "application_id": app_id,
            "deployment_mode": "auto",
            "environment": "production",
            "trigger_type": "manual"
        }, headers=self.headers)
        self.assertEqual(deploy_ok.status_code, 202)
        self.assertTrue(deploy_ok.json["success"])
        
        data = deploy_ok.json["data"]
        self.assertEqual(data["status"], "CREATED")
        self.assertEqual(data["deployment_number"], "DEP-000001")
        dep_id = data["deployment_id"]

        # 5. Get History
        history_resp = self.app.get(f"/applications/{app_id}/deployments", headers=self.headers)
        self.assertEqual(history_resp.status_code, 200)
        self.assertEqual(len(history_resp.json["data"]), 1)
        history_data = history_resp.json["data"][0]
        self.assertEqual(history_data["branch"], "main")
        self.assertEqual(history_data["repository_url"], "https://github.com/testowner/testrepo.git")
        
        # Verify initial CREATED event exists
        self.assertGreaterEqual(len(history_data["events"]), 1)
        self.assertEqual(history_data["events"][0]["status"], "CREATED")

        # 6. Test Valid Status Transitions
        # CREATED -> QUEUED
        patch_resp = self.app.patch(f"/deployments/{dep_id}/status", json={
            "status": "QUEUED",
            "message": "Deployment put in execution queue"
        }, headers=self.headers)
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.json["data"]["status"], "QUEUED")

        # QUEUED -> VALIDATING
        patch_resp = self.app.patch(f"/deployments/{dep_id}/status", json={
            "status": "VALIDATING"
        }, headers=self.headers)
        self.assertEqual(patch_resp.status_code, 200)

        # VALIDATING -> WAITING_FOR_EXECUTOR
        patch_resp = self.app.patch(f"/deployments/{dep_id}/status", json={
            "status": "WAITING_FOR_EXECUTOR"
        }, headers=self.headers)
        self.assertEqual(patch_resp.status_code, 200)

        # 7. Test Invalid Status Transitions
        # WAITING_FOR_EXECUTOR -> CREATED (Invalid backward transition)
        patch_invalid = self.app.patch(f"/deployments/{dep_id}/status", json={
            "status": "CREATED"
        }, headers=self.headers)
        self.assertEqual(patch_invalid.status_code, 422)
        self.assertFalse(patch_invalid.json["success"])

        # 8. Test Cancellation
        cancel_resp = self.app.post(f"/deployments/{dep_id}/cancel", headers=self.headers)
        self.assertEqual(cancel_resp.status_code, 200)
        self.assertEqual(cancel_resp.json["data"]["status"], "CANCELLED")

        # Get details to verify completion time and duration are computed
        details_resp = self.app.get(f"/deployments/{dep_id}", headers=self.headers)
        self.assertEqual(details_resp.status_code, 200)
        details = details_resp.json["data"]
        self.assertIsNotNone(details["completed_at"])
        self.assertIsNotNone(details["duration_seconds"])
        self.assertGreaterEqual(details["duration_seconds"], 0)
        self.assertGreaterEqual(len(details["events"]), 5) # CREATED -> QUEUED -> VALIDATING -> WAITING_FOR_EXECUTOR -> CANCELLED

        # Verify cannot cancel already terminal deployment
        cancel_fail = self.app.post(f"/deployments/{dep_id}/cancel", headers=self.headers)
        self.assertEqual(cancel_fail.status_code, 422)

if __name__ == "__main__":
    unittest.main()
