import requests
from requests.auth import HTTPBasicAuth
import logging

logger = logging.getLogger(__name__)

class JenkinsClient:
    """
    Reusable HTTP Client for interacting with the Jenkins REST API.
    """
    def __init__(self, url: str, username: str = None, api_token: str = None, timeout: int = 60):
        self.url = url.rstrip('/')
        self.username = username
        self.api_token = api_token
        self.timeout = timeout

    def is_reachable(self) -> bool:
        """
        Unauthenticated check to verify if the Jenkins server is alive and responding,
        by checking the presence of the X-Jenkins header on the login page.
        """
        try:
            response = requests.get(
                f"{self.url}/login",
                timeout=self.timeout,
                allow_redirects=False
            )
            return "X-Jenkins" in response.headers
        except requests.exceptions.RequestException:
            return False

    def _get_auth(self):
        if self.username and self.api_token:
            return HTTPBasicAuth(self.username, self.api_token)
        return None

    def get_system_info(self) -> dict:
        """
        Retrieves basic Jenkins system info to verify it's reachable and get the version.
        """
        try:
            response = requests.get(
                f"{self.url}/api/json",
                auth=self._get_auth(),
                timeout=self.timeout
            )
            response.raise_for_status()
            return {
                "reachable": True,
                "version": response.headers.get("X-Jenkins", "Unknown"),
                "status_code": response.status_code
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to connect to Jenkins at {self.url}: {e}")
            return {
                "reachable": False,
                "error": str(e)
            }

    def generate_api_token(self, token_name: str) -> str:
        """
        Generates a new API token for the currently authenticated user.
        Requires that the client is authenticated (e.g., using a temporary password).
        """
        try:
            # Jenkins requires a CSRF crumb for POST requests if CSRF protection is enabled
            crumb_response = requests.get(
                f"{self.url}/crumbIssuer/api/json",
                auth=self._get_auth(),
                timeout=self.timeout
            )
            crumb_response.raise_for_status()
            crumb_data = crumb_response.json()
            headers = {crumb_data["crumbRequestField"]: crumb_data["crumb"]}

            # Call the generateNewToken API
            response = requests.post(
                f"{self.url}/user/{self.username}/descriptorByName/jenkins.security.ApiTokenProperty/generateNewToken",
                data={"newTokenName": token_name},
                headers=headers,
                auth=self._get_auth(),
                timeout=self.timeout
            )
            response.raise_for_status()
            token_data = response.json()
            
            if token_data.get("status") == "ok":
                return token_data.get("data", {}).get("tokenValue")
            else:
                raise ValueError(f"Jenkins failed to generate token: {token_data}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to generate Jenkins API token: {e}")
            raise

    def get_jobs(self) -> list:
        """
        Retrieves a list of all jobs configured on Jenkins.
        """
        try:
            response = requests.get(
                f"{self.url}/api/json?tree=jobs[name,url,color]",
                auth=self._get_auth(),
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return data.get("jobs", [])
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to retrieve Jenkins jobs: {e}")
            raise

    def get_crumb(self) -> dict:
        try:
            response = requests.get(f"{self.url}/crumbIssuer/api/json", auth=self._get_auth(), timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            return {data["crumbRequestField"]: data["crumb"]}
        except Exception:
            return {}

    def create_job(self, job_name: str, config_xml: str) -> bool:
        headers = {"Content-Type": "text/xml"}
        headers.update(self.get_crumb())
        response = requests.post(
            f"{self.url}/createItem?name={job_name}",
            headers=headers,
            data=config_xml.encode('utf-8'),
            auth=self._get_auth(),
            timeout=self.timeout
        )
        response.raise_for_status()
        return True

    def update_job(self, job_name: str, config_xml: str) -> bool:
        headers = {"Content-Type": "text/xml"}
        headers.update(self.get_crumb())
        response = requests.post(
            f"{self.url}/job/{job_name}/config.xml",
            headers=headers,
            data=config_xml.encode('utf-8'),
            auth=self._get_auth(),
            timeout=self.timeout
        )
        response.raise_for_status()
        return True

    def build_job(self, job_name: str) -> bool:
        headers = self.get_crumb()
        response = requests.post(
            f"{self.url}/job/{job_name}/build",
            headers=headers,
            auth=self._get_auth(),
            timeout=self.timeout
        )
        response.raise_for_status()
        return True

    def get_job_info(self, job_name: str) -> dict:
        """
        Retrieves detailed information about a specific Jenkins job.
        """
        response = requests.get(
            f"{self.url}/job/{job_name}/api/json",
            auth=self._get_auth(),
            timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def get_build_info(self, job_name: str, build_number: int) -> dict:
        """
        Retrieves detailed information about a specific build number.
        """
        response = requests.get(
            f"{self.url}/job/{job_name}/{build_number}/api/json",
            auth=self._get_auth(),
            timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def get_build_log(self, job_name: str, build_number: int, start_offset: int = 0) -> tuple[str, int, bool]:
        """
        Retrieves progressive log text for a specific build.
        Returns (text, next_offset, has_more_data).
        """
        response = requests.get(
            f"{self.url}/job/{job_name}/{build_number}/logText/progressiveText?start={start_offset}",
            auth=self._get_auth(),
            timeout=self.timeout
        )
        response.raise_for_status()
        next_offset = int(response.headers.get("X-Text-Size", start_offset))
        has_more_data = response.headers.get("X-More-Data", "false").lower() == "true"
        return response.text, next_offset, has_more_data

