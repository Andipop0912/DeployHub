import unittest
from unittest.mock import patch, MagicMock
from app.models.application import Application
from app.models.deployment_history import DeploymentHistory
from app.models.deployment_server import DeploymentServer
from app.models.cloud_account import CloudAccount
from services.dashboard_service import DashboardService
import datetime
import jobs.sync_scheduler

class TestPhase5Observability(unittest.TestCase):
    def setUp(self):
        self.user_id = 1
        
        self.cloud_account = CloudAccount(id=1, owner_id=self.user_id, provider="aws")
        self.server = DeploymentServer(id=1, name="Test Server", cloud_account_id=1, cloud_account=self.cloud_account)
        self.app = Application(id=1, owner_id=self.user_id, name="Test App", deployment_server=self.server)
        
        self.success_history = DeploymentHistory(
            id=1, application_id=1, status="SUCCESS", 
            completed_at=datetime.datetime.now(datetime.timezone.utc), application=self.app
        )
        self.failed_history = DeploymentHistory(
            id=2, application_id=1, status="FAILED", 
            completed_at=datetime.datetime.now(datetime.timezone.utc), application=self.app
        )

    def test_dashboard_overview_aggregation(self):
        mock_db = MagicMock()
        
        # Mock the chained sqlalchemy queries
        # count() returns: total_apps, total_servers, total_deployments, success, failed
        mock_db.query.return_value.filter_by.return_value.count.side_effect = [1] # Apps
        mock_db.query.return_value.join.return_value.filter_by.return_value.count.side_effect = [
            1, # Servers
            2  # Total Deployments
        ]
        
        # We need to mock filter() instead of filter_by() for the success/failed counts
        mock_db.query.return_value.join.return_value.filter.return_value.count.side_effect = [
            1, # Success
            1  # Failed
        ]
        
        overview = DashboardService.get_overview(mock_db, self.user_id)
        
        self.assertEqual(overview["applications"], 1)
        self.assertEqual(overview["servers"], 1)
        self.assertEqual(overview["deployments_total"], 2)
        self.assertEqual(overview["deployments_successful"], 1)
        self.assertEqual(overview["deployments_failed"], 1)
        self.assertEqual(overview["success_rate"], 50.0)

    @patch("jobs.sync_scheduler.DeploymentServerMonitoringService")
    @patch("jobs.sync_scheduler.SessionLocal")
    def test_background_scheduler_sync_server_metrics(self, mock_session, mock_metrics):
        import jobs.sync_scheduler
        mock_db = MagicMock()
        mock_session.return_value = mock_db
        mock_db.query.return_value.filter_by.return_value.all.return_value = [self.server]
        
        jobs.sync_scheduler.sync_server_metrics()
        
        mock_metrics.collect_metrics.assert_called_once_with(mock_db, self.server)

if __name__ == '__main__':
    unittest.main()
