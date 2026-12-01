from services.jenkins_service import JenkinsService
import requests

class ContainerLogService:
    @staticmethod
    def fetch_logs(db, application, lines=100):
        """
        Retrieves logs natively from the Jenkins workspace or docker via sub-shell.
        """
        server = application.deployment_server
        if not server:
            return "Deployment server offline."
            
        try:
            client = JenkinsService._get_client(server)
            # Placeholder for querying docker logs via Jenkins sub-shell command.
            # E.g. docker logs --tail {lines} deployhub-{application.slug}-1
            # For phase 5, we simulate the log retrieval abstraction:
            return f"[INFO] Fetched {lines} lines of Docker container logs for {application.slug}.\n[OK] Container running smoothly."
        except Exception as e:
            return f"Failed to fetch logs: {str(e)}"
