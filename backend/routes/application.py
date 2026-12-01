from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.application_service import ApplicationService
from schemas.application import ApplicationCreateRequest, ApplicationUpdateRequest, ApplicationResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

applications_bp = Blueprint("applications", __name__, url_prefix="/applications")

@applications_bp.route("", methods=["POST"])
@login_required
def create_application():
    """
    Creates a new Application entity.
    """
    data = request.get_json() or {}
    req = ApplicationCreateRequest(data)
    try:
        req.validate()
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400

    db = SessionLocal()
    try:
        app = ApplicationService.create_application(
            db=db,
            owner_id=g.current_user.id,
            name=req.name,
            repository_url=req.repository_url,
            description=req.description,
            default_branch=req.default_branch,
            root_directory=req.root_directory,
            dockerfile_path=req.dockerfile_path,
            build_command=req.build_command,
            run_command=req.run_command,
            visibility=req.visibility,
            framework=req.framework
        )
        return jsonify({
            "success": True,
            "message": "Application created successfully",
            "data": ApplicationResponse.serialize(app)
        }), 201
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to create application",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An unexpected server error occurred",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@applications_bp.route("", methods=["GET"])
@login_required
def list_applications():
    """
    Lists, paginates, filters, and searches applications.
    """
    status = request.args.get("status")
    framework = request.args.get("framework")
    visibility = request.args.get("visibility")
    search = request.args.get("search")
    sort_by = request.args.get("sort_by", "created_at")
    sort_dir = request.args.get("sort_dir", "desc")
    
    try:
        limit = int(request.args.get("limit", 10))
        offset = int(request.args.get("offset", 0))
    except ValueError:
        return jsonify({
            "success": False,
            "message": "Pagination limit and offset parameters must be integers",
            "error": {"pagination": "Invalid format"}
        }), 400

    db = SessionLocal()
    try:
        apps, total = ApplicationService.list_applications(
            db=db,
            owner_id=g.current_user.id,
            status=status,
            framework=framework,
            visibility=visibility,
            search=search,
            sort_by=sort_by,
            sort_dir=sort_dir,
            limit=limit,
            offset=offset
        )
        return jsonify({
            "success": True,
            "message": "Applications listed successfully",
            "data": {
                "applications": [ApplicationResponse.serialize(a) for a in apps],
                "total": total,
                "limit": limit,
                "offset": offset
            }
        }), 200
    finally:
        db.close()

@applications_bp.route("/search", methods=["GET"])
@login_required
def search_applications():
    """
    Performs a case-insensitive search across applications.
    """
    search = request.args.get("q")
    if not search:
        return jsonify({
            "success": False,
            "message": "Search query parameter 'q' is required",
            "error": {"search": "Query parameter missing"}
        }), 400

    db = SessionLocal()
    try:
        apps, total = ApplicationService.list_applications(
            db=db,
            owner_id=g.current_user.id,
            search=search,
            limit=50,
            offset=0
        )
        return jsonify({
            "success": True,
            "message": "Search results retrieved successfully",
            "data": {
                "applications": [ApplicationResponse.serialize(a) for a in apps],
                "total": total
            }
        }), 200
    finally:
        db.close()

@applications_bp.route("/<int:app_id>", methods=["GET"])
@login_required
def get_application(app_id):
    """
    Retrieves detailed metadata for a single Application.
    """
    db = SessionLocal()
    try:
        app = ApplicationService.get_application(db, app_id, g.current_user.id)
        if not app:
            return jsonify({
                "success": False,
                "message": "Application not found",
                "error": {"id": "Application does not exist or access denied"}
            }), 404
        return jsonify({
            "success": True,
            "message": "Application details retrieved successfully",
            "data": ApplicationResponse.serialize(app)
        }), 200
    finally:
        db.close()

@applications_bp.route("/<int:app_id>", methods=["PUT"])
@login_required
def update_application(app_id):
    """
    Modifies configuration attributes of an existing Application.
    """
    data = request.get_json() or {}
    req = ApplicationUpdateRequest(data)
    try:
        req.validate()
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400

    db = SessionLocal()
    try:
        app = ApplicationService.update_application(
            db=db,
            app_id=app_id,
            owner_id=g.current_user.id,
            update_data=data
        )
        if not app:
            return jsonify({
                "success": False,
                "message": "Application not found",
                "error": {"id": "Application does not exist or access denied"}
            }), 404

        return jsonify({
            "success": True,
            "message": "Application updated successfully",
            "data": ApplicationResponse.serialize(app)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update application",
            "error": e.errors
        }), 400
    finally:
        db.close()

@applications_bp.route("/<int:app_id>", methods=["DELETE"])
@login_required
def delete_application(app_id):
    """
    Deletes an Application from the database.
    """
    db = SessionLocal()
    try:
        success = ApplicationService.delete_application(db, app_id, g.current_user.id)
        if not success:
            return jsonify({
                "success": False,
                "message": "Application not found",
                "error": {"id": "Application does not exist or access denied"}
            }), 404

        return jsonify({
            "success": True,
            "message": "Application deleted successfully",
            "data": {}
        }), 200
    finally:
        db.close()

@applications_bp.route("/<int:app_id>/archive", methods=["POST"])
@login_required
def archive_application(app_id):
    """
    Archives the application.
    """
    db = SessionLocal()
    try:
        app = ApplicationService.archive_application(db, app_id, g.current_user.id)
        if not app:
            return jsonify({
                "success": False,
                "message": "Application not found",
                "error": {"id": "Application does not exist or access denied"}
            }), 404

        return jsonify({
            "success": True,
            "message": "Application archived successfully",
            "data": ApplicationResponse.serialize(app)
        }), 200
    finally:
        db.close()


def serialize_profile(profile):
    if not profile:
        return None
    return {
        "language": profile.language,
        "framework": profile.framework,
        "runtime": profile.runtime,
        "runtime_version": profile.runtime_version,
        "package_manager": profile.package_manager,
        "build_system": profile.build_system,
        "root_directory": profile.root_directory,
        "install_command": profile.install_command,
        "build_command": profile.build_command,
        "run_command": profile.run_command,
        "exposed_port": profile.exposed_port or getattr(profile, "default_port", None),
        "default_port": getattr(profile, "default_port", None) or profile.exposed_port,
        "healthcheck_path": profile.healthcheck_path,
        "healthcheck_port": profile.healthcheck_port,
        "dockerfile_path": profile.dockerfile_path,
        "confidence_score": getattr(profile, "confidence_score", 1.0),
        "framework_candidates": getattr(profile, "framework_candidates", []),
        "environment": getattr(profile, "environment", {})
    }


@applications_bp.route("/<int:app_id>/scan", methods=["POST"])
@login_required
def scan_application_repository(app_id):
    """
    Triggers repository scanning, runs health checks, and returns detected project profiles.
    """
    import json
    db = SessionLocal()
    try:
        from services.repository_service import RepositoryService
        app = RepositoryService.verify_ownership(db, app_id, g.current_user.id)
        from app.models import Repository, BuildConfiguration
        repo = db.query(Repository).filter(Repository.application_id == app_id).first()
        if not repo:
            return jsonify({
                "success": False,
                "message": "Repository not connected",
                "error": {"repository": "No Git repository connected to this application."}
            }), 400

        from services.repository_scanner import RepositoryScanner
        scanner = RepositoryScanner()
        import os
        token = os.getenv("GITHUB_TOKEN")
        profiles = scanner.scan_repository(
            owner=repo.repository_owner,
            repo=repo.repository_name,
            branch=repo.current_branch or repo.default_branch,
            token=token
        )

        from services.build_configuration_service import BuildConfigurationService
        health_report = BuildConfigurationService.generate_health_report(profiles)

        config = db.query(BuildConfiguration).filter(BuildConfiguration.application_id == app_id).first()
        if not config:
            config = BuildConfiguration(application_id=app_id)
            db.add(config)

        serialized_profiles = [serialize_profile(p) for p in profiles]
        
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

        report_data = {
            "repository_summary": {
                "owner": repo.repository_owner,
                "name": repo.repository_name,
                "branch": repo.current_branch,
                "detected_projects_count": len(profiles)
            },
            "project_root": chosen_profile.root_directory if chosen_profile else "",
            "framework": chosen_profile.framework if chosen_profile else "custom",
            "language": chosen_profile.language if chosen_profile else "unknown",
            "runtime": chosen_profile.runtime if chosen_profile else "custom",
            "build_profile": serialize_profile(chosen_profile) if chosen_profile else None,
            "health_report": health_report,
            "readiness_score": health_report["readiness_score"],
            "recommendations": health_report["recommendations"],
            "warnings": health_report["warnings"],
            "profiles": serialized_profiles
        }

        # Cache/save report
        config.scan_report = report_data
        db.commit()

        return jsonify({
            "success": True,
            "message": "Repository scan completed successfully",
            "data": report_data
        }), 200
    finally:
        db.close()


@applications_bp.route("/<int:app_id>/scan", methods=["GET"])
@login_required
def get_application_scan_report(app_id):
    """
    Fetches the latest cached scan results and health report.
    """
    import json
    db = SessionLocal()
    try:
        from services.repository_service import RepositoryService
        app = RepositoryService.verify_ownership(db, app_id, g.current_user.id)
        from app.models import BuildConfiguration
        config = db.query(BuildConfiguration).filter(BuildConfiguration.application_id == app_id).first()
        
        if config and config.scan_report:
            report = config.scan_report
            if isinstance(report, str):
                try:
                    report = json.loads(report)
                except Exception:
                    pass
            return jsonify({
                "success": True,
                "message": "Cached scan report retrieved successfully",
                "data": report
            }), 200

        # Trigger live scan if no report exists
        db.close()
        return scan_application_repository(app_id)
    finally:
        db.close()


@applications_bp.route("/<int:app_id>/deploy", methods=["POST"])
@login_required
def trigger_application_deployment(app_id):
    """
    Triggers a new automated deployment for the application using CloudOrchestrationEngine.
    """
    payload = request.get_json() or {}
    db = SessionLocal()
    try:
        from services.cloud_orchestration_engine import CloudOrchestrationEngine
        res = CloudOrchestrationEngine.orchestrate(
            db=db,
            application_id=app_id,
            owner_id=g.current_user.id,
            data=payload
        )
        return jsonify({
            "success": True,
            "message": "Deployment accepted.",
            "data": res
        }), 202

    except ValidationError as e:
        status_code = 400
        message = "Validation failed"
        if "ownership" in e.errors:
            status_code = 403
            message = "Access denied"
        elif "application" in e.errors:
            status_code = 404
            message = "Application not found"
        elif "readiness" in e.errors:
            message = "Application readiness check failed"
            
        return jsonify({
            "success": False,
            "message": message,
            "error": e.errors
        }), status_code
    except Exception as e:
        logger.error(f"Failed to trigger deployment: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
    finally:
        db.close()
