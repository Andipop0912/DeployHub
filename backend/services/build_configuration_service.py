import os
from sqlalchemy.orm import Session
from app.models import BuildConfiguration, Repository, Application
from services.repository_service import RepositoryService
from services.repository_scanner import RepositoryScanner
from schemas.auth import ValidationError

FRAMEWORK_DEFAULTS = {
    "react": {
        "runtime": "node",
        "runtime_version": "20.x",
        "language": "javascript",
        "build_system": "npm",
        "package_manager": "npm",
        "install_command": "npm install",
        "build_command": "npm run build",
        "run_command": "serve -s build",
        "exposed_port": 3000,
        "healthcheck_path": "/",
        "healthcheck_port": 3000
    },
    "node": {
        "runtime": "node",
        "runtime_version": "20.x",
        "language": "javascript",
        "build_system": "npm",
        "package_manager": "npm",
        "install_command": "npm install",
        "build_command": None,
        "run_command": "npm start",
        "exposed_port": 3000,
        "healthcheck_path": "/",
        "healthcheck_port": 3000
    },
    "flask": {
        "runtime": "python",
        "runtime_version": "3.12",
        "language": "python",
        "build_system": "pip",
        "package_manager": "pip",
        "install_command": "pip install -r requirements.txt",
        "build_command": None,
        "run_command": "gunicorn app:app",
        "exposed_port": 5000,
        "healthcheck_path": "/health",
        "healthcheck_port": 5000
    },
    "fastapi": {
        "runtime": "python",
        "runtime_version": "3.12",
        "language": "python",
        "build_system": "pip",
        "package_manager": "pip",
        "install_command": "pip install -r requirements.txt",
        "build_command": None,
        "run_command": "uvicorn main:app",
        "exposed_port": 8000,
        "healthcheck_path": "/health",
        "healthcheck_port": 8000
    },
    "springboot": {
        "runtime": "java",
        "runtime_version": "17",
        "language": "java",
        "build_system": "maven",
        "package_manager": "maven",
        "install_command": None,
        "build_command": "mvn clean package",
        "run_command": "java -jar target/*.jar",
        "exposed_port": 8080,
        "healthcheck_path": "/actuator/health",
        "healthcheck_port": 8080
    },
    "docker": {
        "runtime": "docker",
        "runtime_version": None,
        "language": "dockerfile",
        "build_system": "docker",
        "package_manager": "docker",
        "install_command": None,
        "build_command": "docker build -t app .",
        "run_command": "docker run -p 80:80 app",
        "exposed_port": 80,
        "healthcheck_path": "/",
        "healthcheck_port": 80
    },
    "custom": {
        "runtime": "custom",
        "runtime_version": None,
        "language": "unknown",
        "build_system": None,
        "package_manager": None,
        "install_command": None,
        "build_command": None,
        "run_command": None,
        "exposed_port": None,
        "healthcheck_path": "/",
        "healthcheck_port": None
    }
}

class BuildConfigurationService:
    """
    Manages build settings detection, custom overrides validation,
    and build readiness evaluation for Applications.
    """

    @staticmethod
    def get_build_config(db: Session, app_id: int, owner_id: int) -> tuple[BuildConfiguration, Repository | None]:
        """
        Gets the existing BuildConfiguration or triggers automatic detection.
        Returns the configuration object and the associated repository model.
        """
        app = RepositoryService.verify_ownership(db, app_id, owner_id)
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()

        config = db.query(BuildConfiguration).filter(BuildConfiguration.application_id == app_id).first()
        if not config:
            # Trigger automatic detection
            config = BuildConfigurationService.detect_build_config(db, app_id, owner_id)

        return config, repo

    @staticmethod
    def generate_health_report(profiles: list) -> dict:
        """
        Computes repository health parameters, readiness score, warnings, and recommendations
        based on the detected build profiles.
        """
        warnings = []
        recommendations = []
        errors = []

        if not profiles or (len(profiles) == 1 and profiles[0].language == "unknown"):
            warnings.append("No standard project markers or framework files detected.")
            recommendations.append("Add a package.json, requirements.txt, pom.xml, or Dockerfile to configure the build automatically.")
            return {
                "readiness_score": 30,
                "health_status": "UNHEALTHY",
                "warnings": warnings,
                "errors": errors,
                "recommendations": recommendations
            }

        readiness_score = 100

        # Check for multiple project roots (potential monorepo or conflicting frameworks)
        if len(profiles) > 1:
            warnings.append(f"Multiple project roots detected: {[p.root_directory for p in profiles if p.root_directory]}.")
            recommendations.append("DeployHub will default to the primary root, but you can configure additional roots via customized builds.")
            readiness_score -= 10

        # Analyze each profile
        for profile in profiles:
            root_desc = f" in root '{profile.root_directory}'" if profile.root_directory else ""
            
            # Check missing package manager
            if not profile.package_manager and profile.framework != "custom" and profile.language != "dockerfile":
                warnings.append(f"No package manager detected{root_desc}.")
                recommendations.append(f"Add a package manager configuration file (e.g. package.json, requirements.txt) to the '{profile.root_directory or '.'}' directory.")
                readiness_score -= 10

            # Check missing startup command
            if not profile.run_command and profile.framework != "custom":
                warnings.append(f"No startup command generated{root_desc}.")
                recommendations.append(f"Specify a run command in Build Configuration to allow DeployHub to start your application.")
                readiness_score -= 15

            # Check unsupported framework
            if profile.framework == "unsupported":
                warnings.append(f"Unsupported framework detected{root_desc}.")
                recommendations.append("Configure a custom Dockerfile or override the build/run commands manually.")
                readiness_score -= 20

            # Check multiple conflicting frameworks in a single profile (confidence < 0.6)
            if hasattr(profile, 'framework_candidates') and profile.framework_candidates and len(profile.framework_candidates) > 1:
                conflicting = [c["framework"] for c in profile.framework_candidates]
                warnings.append(f"Multiple conflicting frameworks detected{root_desc}: {', '.join(conflicting)}.")
                recommendations.append("Clean up unused framework dependencies to resolve startup command ambiguity.")
                readiness_score -= 15

        # Check for missing package manager generally
        for profile in profiles:
            if not profile.package_manager and profile.language not in {"unknown", "dockerfile"}:
                warnings.append(f"Missing package manager configuration file.")
                recommendations.append("Include dependency management configurations (like poetry.lock or yarn.lock).")
                readiness_score -= 5
                break

        status = "HEALTHY"
        if readiness_score < 50:
            status = "UNHEALTHY"
        elif readiness_score < 80 or len(warnings) > 0:
            status = "WARNING"

        return {
            "readiness_score": max(0, readiness_score),
            "health_status": status,
            "warnings": warnings,
            "errors": errors,
            "recommendations": recommendations
        }

    @staticmethod
    def detect_build_config(db: Session, app_id: int, owner_id: int) -> BuildConfiguration:
        """
        Detects and populates the default build command structure for the application.
        """
        app = RepositoryService.verify_ownership(db, app_id, owner_id)
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()

        # Determine framework and build profile by scanning repository dynamically
        scanner = RepositoryScanner()
        token = os.getenv("GITHUB_TOKEN")
        profiles = []
        if repo:
            profiles = scanner.scan_repository(
                owner=repo.repository_owner,
                repo=repo.repository_name,
                branch=repo.current_branch or repo.default_branch,
                token=token
            )

        # Select matching profile (monorepo support)
        chosen_profile = None
        if app.framework and app.framework != "custom":
            for p in profiles:
                if p.framework == app.framework:
                    chosen_profile = p
                    break
        if not chosen_profile and app.language:
            for p in profiles:
                if p.language == app.language:
                    chosen_profile = p
                    break
        if not chosen_profile and profiles:
            for p in profiles:
                if p.root_directory in ("", ".", None):
                    chosen_profile = p
                    break
            if not chosen_profile:
                chosen_profile = profiles[0]

        config = db.query(BuildConfiguration).filter(BuildConfiguration.application_id == app_id).first()
        if not config:
            config = BuildConfiguration(application_id=app_id)
            db.add(config)

        health_report = BuildConfigurationService.generate_health_report(profiles)

        if chosen_profile:
            config.framework = chosen_profile.framework
            config.language = chosen_profile.language
            config.runtime = chosen_profile.runtime
            config.runtime_version = chosen_profile.runtime_version
            config.build_system = chosen_profile.build_system
            config.package_manager = chosen_profile.package_manager
            config.install_command = chosen_profile.install_command
            config.build_command = chosen_profile.build_command
            config.run_command = chosen_profile.run_command
            config.exposed_port = chosen_profile.exposed_port or chosen_profile.default_port
            config.healthcheck_path = chosen_profile.healthcheck_path
            config.healthcheck_port = chosen_profile.healthcheck_port
            config.root_directory = chosen_profile.root_directory
            config.dockerfile_path = chosen_profile.dockerfile_path
            config.confidence_score = getattr(chosen_profile, "confidence_score", 1.0)
        else:
            # Fallback to FRAMEWORK_DEFAULTS
            framework = "custom"
            language = None
            if repo and repo.framework:
                framework = repo.framework
                language = repo.language
            elif app.framework:
                framework = app.framework
                language = app.language

            defaults = FRAMEWORK_DEFAULTS.get(framework, FRAMEWORK_DEFAULTS["custom"])

            config.framework = framework
            config.language = language or defaults.get("language")
            config.runtime = defaults.get("runtime")
            config.runtime_version = defaults.get("runtime_version")
            config.build_system = defaults.get("build_system")
            config.package_manager = defaults.get("package_manager")
            config.install_command = defaults.get("install_command")
            config.build_command = defaults.get("build_command")
            config.run_command = defaults.get("run_command")
            config.exposed_port = defaults.get("exposed_port")
            config.healthcheck_path = defaults.get("healthcheck_path")
            config.healthcheck_port = defaults.get("healthcheck_port")
            config.root_directory = ""
            config.dockerfile_path = None
            config.confidence_score = 1.0

        config.scan_report = health_report
        config.auto_detected = True
        config.is_customized = False
        config.status = "configured"

        db.commit()
        db.refresh(config)
        return config

    @staticmethod
    def update_build_config(db: Session, app_id: int, owner_id: int, data: dict) -> tuple[BuildConfiguration, Repository | None]:
        """
        Overrides detection commands with user-customized configurations.
        """
        config, repo = BuildConfigurationService.get_build_config(db, app_id, owner_id)

        # Apply overrides
        fields = [
            "runtime", "runtime_version", "build_command", "run_command",
            "install_command", "dockerfile_path", "root_directory",
            "healthcheck_path", "healthcheck_port", "exposed_port", "environment"
        ]

        updated_any = False
        for f in fields:
            if f in data:
                setattr(config, f, data[f])
                updated_any = True

        if updated_any:
            config.is_customized = True
            config.auto_detected = False
            config.status = "customized"

        db.commit()
        db.refresh(config)
        return config, repo

    @staticmethod
    def validate_build_config(db: Session, app_id: int, owner_id: int) -> dict:
        """
        Evaluates build configurations, runtime settings, and returns warnings, errors
        and build readiness indicators.
        """
        config, repo = BuildConfigurationService.get_build_config(db, app_id, owner_id)

        report = {
            "checks": {
                "repository_ready": False,
                "framework_supported": False,
                "runtime_known": False,
                "install_command_valid": False,
                "build_command_valid": False,
                "run_command_valid": False,
                "healthcheck_available": False,
                "build_readiness": False
            },
            "warnings": [],
            "errors": [],
            "recommendations": []
        }

        # 1. Repository checks
        if repo:
            repo_ready = bool(
                repo.is_connected and
                repo.health == "healthy" and
                repo.current_branch is not None
            )
            report["checks"]["repository_ready"] = repo_ready
            if not repo_ready:
                report["warnings"].append(f"Repository connection status is '{repo.status}' and health is '{repo.health}'.")
        else:
            report["errors"].append("No repository connected to the application.")
            report["recommendations"].append("Go to repository settings page and connect a GitHub repository first.")

        # 2. Framework checks
        framework_supported = config.framework in FRAMEWORK_DEFAULTS
        report["checks"]["framework_supported"] = framework_supported
        if not framework_supported:
            report["errors"].append(f"Framework '{config.framework}' is not supported natively.")

        # 3. Runtime checks
        runtime_known = config.runtime is not None
        report["checks"]["runtime_known"] = runtime_known
        if not runtime_known:
            report["errors"].append("Application runtime is missing.")

        # 4. Commands check
        if config.run_command:
            report["checks"]["run_command_valid"] = True
        else:
            report["errors"].append("Run command is missing.")
            report["recommendations"].append("Define a custom command like 'python app.py' to run your server.")

        if config.build_command or config.framework in {"flask", "node", "fastapi", "custom"}:
            report["checks"]["build_command_valid"] = True

        if config.install_command or config.framework in {"springboot", "docker", "custom"}:
            report["checks"]["install_command_valid"] = True

        # 5. Healthcheck check
        if config.healthcheck_path:
            report["checks"]["healthcheck_available"] = True
        else:
            report["warnings"].append("No healthcheck path defined. Fallback to default '/' is used.")

        # Calculate final readiness
        report["checks"]["build_readiness"] = bool(
            report["checks"]["repository_ready"] and
            report["checks"]["runtime_known"] and
            report["checks"]["run_command_valid"] and
            report["checks"]["healthcheck_available"]
        )

        return report
