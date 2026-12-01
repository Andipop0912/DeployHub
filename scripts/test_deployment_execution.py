import unittest
from unittest.mock import patch, MagicMock
from app.models.application import Application
from app.models.build_configuration import BuildConfiguration
from app.models.deployment import Deployment
from app.models.deployment_server import DeploymentServer
from services.pipeline_generator_service import PipelineGeneratorService
from services.deployment_execution_service import DeploymentExecutionService

class TestDeploymentExecution(unittest.TestCase):
    def setUp(self):
        self.server = DeploymentServer(
            id=1,
            name="Jenkins Test Server",
            jenkins_status="ONLINE",
            jenkins_url="http://localhost:8080",
            jenkins_username="admin",
            jenkins_api_token="encrypted_token"
        )
        
        self.app = Application(
            id=1,
            name="My Flask App",
            slug="my-flask-app",
            repository_url="https://github.com/user/flask-app",
            default_branch="main",
            deployment_server_id=self.server.id
        )
        self.app.deployment_server = self.server
        
        self.build_config = BuildConfiguration(
            application_id=self.app.id,
            root_directory="src",
            dockerfile_path="src/Dockerfile"
        )
        
        self.deployment = Deployment(
            id=1,
            application_id=self.app.id,
            deployment_number="DEP-000001",
            status="PENDING",
            container_port=8055,
            container_name="deployhub-my-flask-app-1",
            docker_image="deployhub/my-flask-app:dep-000001"
        )
        self.deployment.application = self.app

    def test_pipeline_generation(self):
        """Test the Groovy Jenkinsfile string generation"""
        pipeline = PipelineGeneratorService.generate(self.app, self.build_config, self.deployment)
        
        self.assertIn("pipeline {", pipeline)
        self.assertIn("git branch: 'main'", pipeline)
        self.assertIn("url: 'https://github.com/user/flask-app'", pipeline)
        self.assertIn("docker build -t deployhub/my-flask-app:dep-000001 -f src/Dockerfile .", pipeline)
        self.assertIn("docker run -d --name deployhub-my-flask-app-1 -p 8055:80 deployhub/my-flask-app:dep-000001", pipeline)
        self.assertIn("sudo tee /etc/nginx/conf.d/my-flask-app.conf", pipeline)
        self.assertIn("proxy_pass http://localhost:8055/;", pipeline)
        self.assertIn("sudo systemctl reload nginx", pipeline)

    @patch("app.db.database.SessionLocal")
    @patch("services.deployment_execution_service.PortAllocationService")
    @patch("services.deployment_execution_service.JenkinsService")
    @patch("services.deployment_execution_service.JenkinsJobService")
    @patch("services.lambda_orchestrator.LambdaOrchestrator")
    def test_execution_worker(self, mock_orchestrator, mock_job_svc, mock_jenkins_svc, mock_port_svc, mock_session):
        """Test the full background orchestration worker logic"""
        mock_db = MagicMock()
        mock_session.return_value = mock_db
        
        # Setup mock db query chain to return our deployment
        mock_query = MagicMock()
        mock_query.filter_by.return_value.first.side_effect = [
            self.deployment, # query Deployment
            self.build_config # query BuildConfiguration
        ]
        mock_db.query.return_value = mock_query
        
        mock_orchestrator.orchestrate_deployment.return_value = self.server
        
        mock_port_svc.allocate_port.return_value = 8000
        mock_client = MagicMock()
        mock_jenkins_svc._get_client.return_value = mock_client
        
        # Run the synchronous worker directly to test logic
        DeploymentExecutionService._execution_worker(1)
        
        # Verify db logic
        self.assertEqual(self.deployment.status, "BUILDING")
        self.assertEqual(self.deployment.jenkins_job_name, "job-my-flask-app")
        self.assertEqual(self.deployment.container_port, 8000)
        
        mock_job_svc.create_or_update_job.assert_called_once()
        mock_job_svc.trigger_build.assert_called_once()

if __name__ == '__main__':
    unittest.main()
