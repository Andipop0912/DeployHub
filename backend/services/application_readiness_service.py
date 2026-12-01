from sqlalchemy.orm import Session
from app.models import Application, Repository
from services.repository_service import RepositoryService
from services.build_configuration_service import BuildConfigurationService
from services.runtime_configuration_service import RuntimeConfigurationService
from services.environment_variable_service import EnvironmentVariableService
from services.health_check_configuration_service import HealthCheckConfigurationService
from services.deployment_preference_service import DeploymentPreferenceService

from schemas.build_configuration import BuildConfigurationResponse

class ApplicationReadinessService:
    """
    Orchestration service that dynamically evaluates and aggregates the readiness status
    of all Application sub-modules (Repository, Build, Runtime, Environment, Health, and Preferences).
    """

    @staticmethod
    def get_readiness_report(db: Session, app_id: int, owner_id: int) -> dict:
        """
        Dynamically aggregates readiness checks, calculates progress percentage,
        collates warnings/errors/recommendations, and returns the final report.
        """
        # 1. Verify ownership
        app = RepositoryService.verify_ownership(db, app_id, owner_id)

        # Initialize lists for aggregation
        missing_requirements = []
        warnings = []
        errors = []
        recommendations = []
        module_status = {
            "repository": False,
            "build_configuration": False,
            "runtime_configuration": False,
            "environment_configuration": False,
            "health_check_configuration": False,
            "deployment_preferences": False
        }

        # --- A. Repository Configuration ---
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()
        repo_ready = False
        if not repo:
            errors.append("No Git repository connected to this application.")
            recommendations.append("Connect a GitHub repository to begin lifecycle configuration.")
        else:
            repo_ready = bool(
                repo.is_connected and
                repo.health == "healthy" and
                repo.framework is not None and
                repo.language is not None and
                repo.last_commit_hash is not None and
                repo.current_branch is not None
            )
            if not repo_ready:
                errors.append(f"Repository connection is unhealthy or missing key metadata (health: {repo.health}).")
                recommendations.append("Verify repository connection status and synchronise metadata.")
        module_status["repository"] = repo_ready

        # --- B. Build Configuration ---
        build_config, _ = BuildConfigurationService.get_build_config(db, app_id, owner_id)
        build_ready = False
        if build_config:
            serialized_build = BuildConfigurationResponse.serialize(build_config, repo)
            build_ready = serialized_build.get("build_readiness", False)
            if not build_ready:
                errors.append("Build configuration is not ready.")
                recommendations.append("Configure the build parameters and ensure the framework/language is recognized.")
        else:
            errors.append("Build configuration is missing.")
            recommendations.append("Configure the build parameters.")
        module_status["build_configuration"] = build_ready

        # --- C. Runtime Configuration ---
        runtime_report = RuntimeConfigurationService.validate_runtime_config(db, app_id, owner_id)
        runtime_ready = runtime_report["checks"].get("runtime_ready", False)
        if not runtime_ready:
            errors.extend(runtime_report.get("errors", []))
        warnings.extend(runtime_report.get("warnings", []))
        recommendations.extend(runtime_report.get("recommendations", []))
        module_status["runtime_configuration"] = runtime_ready

        # --- D. Environment Configuration ---
        env_report = EnvironmentVariableService.validate_environment(db, app_id, owner_id)
        env_ready = env_report.get("environment_ready", False)
        if not env_ready:
            errors.extend(env_report.get("errors", []))
            missing_requirements.extend(env_report.get("missing_variables", []))
        warnings.extend(env_report.get("warnings", []))
        recommendations.extend(env_report.get("recommendations", []))
        module_status["environment_configuration"] = env_ready

        # --- E. Health Check Configuration ---
        hc_config = HealthCheckConfigurationService.get_or_create_config(db, app_id, owner_id)
        hc_report = HealthCheckConfigurationService.compute_health_readiness(hc_config)
        hc_ready = hc_report.get("health_ready", False)
        if not hc_ready:
            errors.extend(hc_report.get("errors", []))
        warnings.extend(hc_report.get("warnings", []))
        recommendations.extend(hc_report.get("recommendations", []))
        module_status["health_check_configuration"] = hc_ready

        # --- F. Deployment Preferences ---
        dp_config = DeploymentPreferenceService.get_or_create_preference(db, app_id, owner_id)
        dp_report = DeploymentPreferenceService.compute_preference_readiness(dp_config)
        dp_ready = dp_report.get("deployment_preference_ready", False)
        if not dp_ready:
            errors.extend(dp_report.get("errors", []))
        warnings.extend(dp_report.get("warnings", []))
        recommendations.extend(dp_report.get("recommendations", []))
        module_status["deployment_preferences"] = dp_ready

        # --- Dynamic Aggregations ---
        ready_modules_count = sum(1 for status in module_status.values() if status)
        progress = int(round((ready_modules_count / 6.0) * 100))
        overall_ready = (ready_modules_count == 6)

        # Remove duplicate messages
        errors = list(dict.fromkeys(errors))
        warnings = list(dict.fromkeys(warnings))
        recommendations = list(dict.fromkeys(recommendations))

        # --- Deployment Readiness Engine checklist items (Phase 10) ---
        from app.models import CloudAccount
        cloud_acc = None
        if app.cloud_account_id:
            cloud_acc = db.query(CloudAccount).filter(CloudAccount.id == app.cloud_account_id).first()
        
        repo_connected = bool(repo and repo.is_connected)
        project_root_found = bool(build_config and build_config.root_directory is not None)
        framework_detected = bool(build_config and build_config.framework not in {None, "custom"})
        runtime_supported = bool(build_config and build_config.runtime not in {None, "custom"})
        build_commands_generated = bool(build_config and (build_config.build_command or build_config.install_command))
        run_commands_generated = bool(build_config and build_config.run_command is not None)
        cloud_account_linked = bool(app.cloud_account_id is not None)
        iam_validation_passed = bool(cloud_acc and cloud_acc.status == "connected")
        
        overall_dep_ready = bool(
            repo_connected and
            project_root_found and
            framework_detected and
            runtime_supported and
            build_commands_generated and
            run_commands_generated and
            cloud_account_linked and
            iam_validation_passed
        )

        deployment_readiness_checks = {
            "repository_connected": repo_connected,
            "project_root_found": project_root_found,
            "framework_detected": framework_detected,
            "runtime_supported": runtime_supported,
            "build_commands_generated": build_commands_generated,
            "run_commands_generated": run_commands_generated,
            "cloud_account_linked": cloud_account_linked,
            "iam_validation_passed": iam_validation_passed,
            "overall_deployment_ready": overall_dep_ready
        }

        return {
            "overall_ready": overall_ready,
            "progress": progress,
            "module_status": module_status,
            "missing_requirements": missing_requirements,
            "warnings": warnings,
            "errors": errors,
            "recommendations": recommendations,
            "deployment_readiness_checks": deployment_readiness_checks
        }
