import os
import sys
import unittest
from datetime import datetime, timezone

# Add backend directory to path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

# pyrefly: ignore [missing-import]
from config import Config
Config.DATABASE_URL = "sqlite:///test_deployhub_pipelines.db"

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
from app.models import User, Application, Repository, BuildConfiguration, RuntimeConfiguration, EnvironmentVariable, HealthCheckConfiguration, DeploymentPreference, Deployment, PipelineRun, PipelineStage

class TestPipelineDomain(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        # Recreate tables for a clean test database run
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        
        self.db = SessionLocal()
        
        # Setup mock user
        self.username = "pipelinearchitect"
        self.email = "pipeline@deployhub.com"
        self.password = "Secr3tP@ssword"
        
        # Register user
        reg_resp = self.app.post("/auth/register", json={
            "username": self.username,
            "email": self.email,
            "password": self.password,
            "full_name": "Pipeline Lead"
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
        db_file = os.path.join(backend_path, "test_deployhub_pipelines.db")
        if os.path.exists(db_file):
            try:
                os.remove(db_file)
            except Exception:
                pass

    def make_app_ready(self, app_id):
        # Repository configuration
        repo = self.db.query(Repository).filter(Repository.application_id == app_id).first()
        if not repo:
            repo = Repository(application_id=app_id)
            self.db.add(repo)
        repo.provider = "github"
        repo.repository_owner = "pipelineowner"
        repo.repository_name = "pipelinerepo"
        repo.repository_url = "https://github.com/pipelineowner/pipelinerepo.git"
        repo.clone_url = "https://github.com/pipelineowner/pipelinerepo.git"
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

    def test_pipeline_workflow(self):
        # 1. Create Application
        app_resp = self.app.post("/applications", json={
            "name": "Pipeline App",
            "repository_url": "https://github.com/pipelineowner/pipelinerepo.git",
            "default_branch": "main",
            "framework": "flask"
        }, headers=self.headers)
        self.assertEqual(app_resp.status_code, 201)
        app_id = app_resp.json["data"]["id"]

        # 2. Make App Ready
        self.make_app_ready(app_id)

        # 3. Create Deployment successfully (which auto-spawns PipelineRun)
        deploy_ok = self.app.post("/deployments", json={
            "application_id": app_id,
            "deployment_mode": "auto",
            "environment": "production",
            "trigger_type": "manual"
        }, headers=self.headers)
        self.assertEqual(deploy_ok.status_code, 202)
        
        data = deploy_ok.json["data"]
        dep_id = data["deployment_id"]

        # 4. Get Pipelines List
        list_resp = self.app.get("/pipelines", headers=self.headers)
        self.assertEqual(list_resp.status_code, 200)
        pipelines = list_resp.json["data"]
        self.assertEqual(len(pipelines), 1)
        run_id = pipelines[0]["id"]
        
        self.assertEqual(pipelines[0]["deployment_id"], dep_id)
        self.assertEqual(pipelines[0]["application_id"], app_id)
        self.assertIn(pipelines[0]["status"], ["CREATED", "RUNNING"])
        
        # Verify 8 default stages exist
        self.assertEqual(len(pipelines[0]["stages"]), 8)
        self.assertEqual(pipelines[0]["stages"][0]["stage"], "Checkout Repository")
        self.assertEqual(pipelines[0]["stages"][0]["status"], "PENDING")

        # 5. Get Pipeline details
        detail_resp = self.app.get(f"/pipelines/{run_id}", headers=self.headers)
        self.assertEqual(detail_resp.status_code, 200)
        self.assertIn(detail_resp.json["data"]["status"], ["CREATED", "RUNNING"])

        # 6. Test transition of status from CREATE to QUEUED
        from services.pipeline_service import PipelineService
        PipelineService.transition_to_status(self.db, dep_id, "QUEUED", "Pipeline queued.")
        
        # Verify in DB
        db_run = self.db.query(PipelineRun).filter_by(id=run_id).first()
        self.assertEqual(db_run.status, "RUNNING")
        self.assertEqual(db_run.current_stage, "Checkout Repository")
        self.assertEqual(db_run.stages[0].status, "RUNNING")

        # 7. Test Transition to TESTING (which completes previous stages)
        PipelineService.transition_to_status(self.db, dep_id, "TESTING", "Cloned successfully.")
        db_run = self.db.query(PipelineRun).filter_by(id=run_id).first()
        # Checkout repository is now completed
        self.assertEqual(db_run.stages[0].status, "COMPLETED")
        
        # 8. Test Logs endpoint
        logs_resp = self.app.get(f"/pipelines/{run_id}/logs", headers=self.headers)
        self.assertEqual(logs_resp.status_code, 200)
        self.assertIn("Cloned successfully.", logs_resp.json["logs"])

        # 9. Test Cancel Pipeline endpoint
        cancel_resp = self.app.post(f"/pipelines/{run_id}/cancel", headers=self.headers)
        self.assertEqual(cancel_resp.status_code, 200)
        self.assertEqual(cancel_resp.json["data"]["status"], "CANCELLED")

        # 10. Test Retry Pipeline endpoint
        retry_resp = self.app.post(f"/pipelines/{run_id}/retry", headers=self.headers)
        self.assertEqual(retry_resp.status_code, 200)
        new_run_id = retry_resp.json["data"]["id"]
        self.assertNotEqual(new_run_id, run_id)

if __name__ == "__main__":
    unittest.main()
