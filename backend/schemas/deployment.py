from schemas.auth import ValidationError

class DeploymentCreateRequest:
    """
    Validates request payload for initiating/creating a deployment.
    """
    def __init__(self, data: dict):
        self.application_id = data.get("application_id")
        self.deployment_mode = data.get("deployment_mode")
        self.cloud_account_id = data.get("cloud_account_id")
        self.existing_server_id = data.get("existing_server_id")
        
        # Optional fields with defaults
        self.environment = data.get("environment")
        if self.environment is None:
            self.environment = "production"
            
        self.trigger_type = data.get("trigger_type")
        if self.trigger_type is None:
            self.trigger_type = "manual"
            
        self.region = data.get("region")
        self.instance_type = data.get("instance_type")
        
        self.storage_size = data.get("storage_size")
        if self.storage_size is None:
            self.storage_size = 20
        else:
            try:
                self.storage_size = int(self.storage_size)
            except (ValueError, TypeError):
                pass
            
        self.commit_hash = data.get("commit_hash")
        self.branch = data.get("branch")

    def validate(self):
        errors = {}
        
        # application_id required
        if not self.application_id:
            errors["application_id"] = "application_id is required"
            
        # deployment_mode required
        if not self.deployment_mode:
            errors["deployment_mode"] = "deployment_mode is required"
        elif self.deployment_mode not in ["existing", "dedicated", "auto"]:
            errors["deployment_mode"] = "Deployment mode must be existing, dedicated, or auto"
            
        # cloud_account_id required only when deployment_mode == dedicated
        if self.deployment_mode == "dedicated" and not self.cloud_account_id:
            errors["cloud_account_id"] = "cloud_account_id is required for dedicated server deployment mode"
            
        # existing_server_id required only when deployment_mode == existing
        if self.deployment_mode == "existing" and not self.existing_server_id:
            errors["existing_server_id"] = "existing_server_id is required for existing server deployment mode"
            
        # region required only when deployment_mode == dedicated
        if self.deployment_mode == "dedicated" and not self.region:
            errors["region"] = "region is required for dedicated server deployment mode"
            
        # instance_type required only when deployment_mode == dedicated
        if self.deployment_mode == "dedicated" and not self.instance_type:
            errors["instance_type"] = "instance_type is required for dedicated server deployment mode"

        # environment validation if provided
        if self.environment not in ["production", "staging", "development"]:
            errors["environment"] = "Environment must be production, staging, or development"
            
        # trigger_type validation if provided
        if self.trigger_type not in ["manual", "webhook", "api"]:
            errors["trigger_type"] = "Trigger type must be manual, webhook, or api"
            
        if self.commit_hash and len(str(self.commit_hash)) > 40:
            errors["commit_hash"] = "Commit hash cannot exceed 40 characters"
            
        if self.branch and len(str(self.branch)) > 100:
            errors["branch"] = "Branch cannot exceed 100 characters"

        if errors:
            raise ValidationError(errors)

class DeploymentStatusUpdateRequest:
    """
    Validates payload for updating a deployment's status.
    """
    def __init__(self, data: dict):
        self.status = data.get("status")
        self.message = data.get("message")
        self.error_message = data.get("error_message")
        self.container_name = data.get("container_name")
        self.container_id = data.get("container_id")
        self.docker_image = data.get("docker_image")
        self.docker_tag = data.get("docker_tag")
        self.ec2_instance_id = data.get("ec2_instance_id")
        self.ec2_public_ip = data.get("ec2_public_ip")
        self.public_url = data.get("public_url")
        self.health_check_url = data.get("health_check_url")

    def validate(self):
        errors = {}
        if not self.status:
            errors["status"] = "Status is required"
        else:
            self.status = str(self.status).upper().strip()
            valid_statuses = [
                "CREATED", "QUEUED", "VALIDATING", "WAITING_FOR_EXECUTOR",
                "EXECUTION_ACCEPTED", "PROVISIONING", "INSTALLING_DEPENDENCIES",
                "INSTALLING_DOCKER", "INSTALLING_AGENT", "BUILDING", "TESTING",
                "DOCKER_BUILD", "DOCKER_PUSH", "DEPLOYING", "HEALTH_CHECK",
                "RUNNING", "FAILED", "CANCELLED", "ROLLED_BACK", "COMPLETED"
            ]
            if self.status not in valid_statuses:
                errors["status"] = f"Invalid status: {self.status}"

        if errors:
            raise ValidationError(errors)

class DeploymentEventResponse:
    """
    Serializes a database DeploymentEvent object.
    """
    @staticmethod
    def serialize(event) -> dict:
        return {
            "id": event.id,
            "deployment_id": event.deployment_id,
            "status": event.status,
            "message": event.message,
            "created_at": event.created_at.isoformat() if event.created_at else None
        }

class DeploymentResponse:
    """
    Serializes a database Deployment object.
    """
    @staticmethod
    def serialize(deployment) -> dict:
        pipeline_runs = getattr(deployment, 'pipeline_runs', [])
        latest_run = None
        if pipeline_runs:
            try:
                latest_run = sorted(pipeline_runs, key=lambda r: r.id)[-1]
            except Exception:
                pass

        def serialize_stage(stage):
            return {
                "id": stage.id,
                "pipeline_run_id": stage.pipeline_run_id,
                "stage": stage.stage,
                "status": stage.status,
                "started_at": stage.started_at.isoformat() if stage.started_at else None,
                "completed_at": stage.completed_at.isoformat() if stage.completed_at else None,
                "duration": stage.duration,
                "logs": stage.logs
            }

        return {
            "id": deployment.id,
            "deployment_number": deployment.deployment_number,
            "application_id": deployment.application_id,
            "status": deployment.status,
            "trigger_type": deployment.trigger_type,
            "environment": deployment.environment,
            "commit_hash": deployment.commit_hash,
            "branch": deployment.branch,
            "repository_url": deployment.repository_url,
            "container_name": deployment.container_name,
            "container_id": deployment.container_id,
            "docker_image": deployment.docker_image,
            "docker_tag": deployment.docker_tag,
            "ec2_instance_id": deployment.ec2_instance_id,
            "ec2_public_ip": deployment.ec2_public_ip,
            "public_url": deployment.public_url,
            "health_check_url": deployment.health_check_url,
            "started_at": deployment.started_at.isoformat() if deployment.started_at else None,
            "completed_at": deployment.completed_at.isoformat() if deployment.completed_at else None,
            "duration_seconds": deployment.duration_seconds,
            "logs_location": deployment.logs_location,
            "logs": getattr(deployment, 'logs', None),
            "error_message": deployment.error_message,
            "triggered_by": deployment.triggered_by,
            "created_at": deployment.created_at.isoformat() if deployment.created_at else None,
            "updated_at": deployment.updated_at.isoformat() if deployment.updated_at else None,
            
            # Orchestration extensions
            "deployment_mode": getattr(deployment, 'deployment_mode', 'auto'),
            "cloud_account_id": getattr(deployment, 'cloud_account_id', None),
            "existing_server_id": getattr(deployment, 'existing_server_id', None),
            "region": getattr(deployment, 'region', 'us-east-1'),
            "instance_type": getattr(deployment, 'instance_type', 't3.micro'),
            "storage_size": getattr(deployment, 'storage_size', 20),
            
            "application_name": deployment.application.name if deployment.application else f"App #{deployment.application_id}",
            "pipeline_logs": latest_run.logs if latest_run else "",
            "current_stage": latest_run.current_stage if latest_run else None,
            "stages": sorted([serialize_stage(s) for s in latest_run.stages], key=lambda x: x['id']) if latest_run and latest_run.stages else [],
            "commit_message": latest_run.commit_message if latest_run else None,
            
            "events": [DeploymentEventResponse.serialize(e) for e in deployment.events] if hasattr(deployment, "events") and deployment.events else []
        }

