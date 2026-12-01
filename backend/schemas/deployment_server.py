import re
from schemas.auth import ValidationError
from schemas.application import ApplicationResponse

class DeploymentServerCreate:
    def __init__(self, data: dict):
        self.name = data.get("name")
        self.cloud_account_id = data.get("cloud_account_id")
        self.region = data.get("region", "us-east-1")
        self.instance_type = data.get("instance_type", "t3.micro")
        self.ami_id = data.get("ami_id")
        self.security_group_id = data.get("security_group_id")
        self.key_pair_name = data.get("key_pair_name")
        self.storage_size = data.get("storage_size", 20)
        self.auto_provision = data.get("auto_provision", False)

    def validate(self):
        errors = {}
        if not self.name:
            errors["name"] = "Server name is required"
        else:
            self.name = str(self.name).strip()
            if len(self.name) < 3 or len(self.name) > 100:
                errors["name"] = "Server name must be between 3 and 100 characters"

        if not self.cloud_account_id:
            errors["cloud_account_id"] = "Cloud account ID is required"

        if self.region:
            self.region = str(self.region).strip()
            if not re.match(r"^[a-z]{2}-[a-z]+-\d+$", self.region):
                errors["region"] = "Invalid region format (e.g. us-east-1)"

        if self.instance_type:
            self.instance_type = str(self.instance_type).strip()
            if not re.match(r"^[a-z0-9]+\.[a-z0-9]+$", self.instance_type):
                errors["instance_type"] = "Invalid instance type format (e.g. t3.micro)"

        if self.storage_size:
            try:
                self.storage_size = int(self.storage_size)
                if self.storage_size < 8 or self.storage_size > 1024:
                    errors["storage_size"] = "Storage size must be between 8 and 1024 GB"
            except ValueError:
                errors["storage_size"] = "Storage size must be an integer"

        if errors:
            raise ValidationError(errors)

class DeploymentServerUpdate:
    def __init__(self, data: dict):
        self.name = data.get("name")
        self.status = data.get("status")
        self.public_ip = data.get("public_ip")
        self.private_ip = data.get("private_ip")
        self.docker_installed = data.get("docker_installed")
        self.nginx_installed = data.get("nginx_installed")
        self.deployhub_agent_installed = data.get("deployhub_agent_installed")
        self.instance_id = data.get("instance_id")
        self.error_message = data.get("error_message")
        self.agent_status = data.get("agent_status")
        self.agent_version = data.get("agent_version")
        self.docker_version = data.get("docker_version")
        self.bootstrap_version = data.get("bootstrap_version")

    def validate(self):
        errors = {}
        if self.name is not None:
            self.name = str(self.name).strip()
            if len(self.name) < 3 or len(self.name) > 100:
                errors["name"] = "Server name must be between 3 and 100 characters"
        
        if errors:
            raise ValidationError(errors)

    def to_dict(self):
        return {k: v for k, v in self.__dict__.items() if v is not None}

class DeploymentServerResponse:
    @staticmethod
    def serialize(server) -> dict:
        return {
            "id": server.id,
            "uuid": server.uuid,
            "cloud_account_id": server.cloud_account_id,
            "name": server.name,
            "instance_id": server.instance_id,
            "instance_type": server.instance_type,
            "region": server.region,
            "ami_id": server.ami_id,
            "security_group_id": server.security_group_id,
            "key_pair_name": server.key_pair_name,
            "storage_size": server.storage_size,
            "public_ip": server.public_ip,
            "private_ip": server.private_ip,
            "status": server.status,
            "error_message": getattr(server, 'error_message', None),
            "docker_installed": server.docker_installed,
            "nginx_installed": server.nginx_installed,
            "deployhub_agent_installed": server.deployhub_agent_installed,
            "agent_status": getattr(server, 'agent_status', None),
            "agent_version": getattr(server, 'agent_version', None),
            "docker_version": getattr(server, 'docker_version', None),
            "bootstrap_version": getattr(server, 'bootstrap_version', None),
            "last_heartbeat": server.last_heartbeat.isoformat() if server.last_heartbeat else None,
            "created_at": server.created_at.isoformat() if server.created_at else None,
            "updated_at": server.updated_at.isoformat() if server.updated_at else None
        }

class DeploymentServerWithApplicationsResponse:
    @staticmethod
    def serialize(server) -> dict:
        base = DeploymentServerResponse.serialize(server)
        base["applications"] = [ApplicationResponse.serialize(app) for app in server.applications]
        return base
