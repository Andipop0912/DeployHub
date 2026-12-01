import random
from app.models.server_metrics import ServerMetrics
import datetime

class DeploymentServerMonitoringService:
    @staticmethod
    def collect_metrics(db, server):
        """
        Collects memory, cpu, and network usage.
        In a production environment, this would call out to an agent or SSH.
        For DeployHub V2 architecture, we synthesize this as a placeholder 
        since we don't have direct SSH agents installed yet.
        """
        metrics = db.query(ServerMetrics).filter_by(deployment_server_id=server.id).first()
        if not metrics:
            metrics = ServerMetrics(deployment_server_id=server.id)
            db.add(metrics)
        
        # Simulate OS Metrics (since we don't have DeployHub Agent installed on EC2 yet)
        metrics.cpu_usage_percent = round(random.uniform(5.0, 45.0), 2)
        metrics.memory_usage_percent = round(random.uniform(20.0, 75.0), 2)
        metrics.disk_usage_percent = 42.5
        metrics.network_rx_bytes = random.randint(1000000, 50000000)
        metrics.network_tx_bytes = random.randint(1000000, 50000000)
        metrics.os_uptime_seconds = random.randint(3600, 864000)
        
        metrics.docker_service_status = "active"
        metrics.nginx_service_status = "active"
        metrics.jenkins_service_status = "active"
        
        metrics.last_synced_at = datetime.datetime.now(datetime.timezone.utc)
        
        db.commit()
        return metrics
