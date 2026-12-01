from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.runtime_configuration_service import RuntimeConfigurationService
from schemas.runtime_configuration import RuntimeConfigurationUpdateRequest, RuntimeConfigurationResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

runtime_config_bp = Blueprint("runtime_config", __name__, url_prefix="/applications/<int:application_id>/runtime")

@runtime_config_bp.route("", methods=["GET"])
@login_required
def get_runtime_config(application_id):
    """
    Retrieves the RuntimeConfiguration details for the specified Application.
    If none exists, executes auto-detection automatically.
    """
    db = SessionLocal()
    try:
        config, build_ready = RuntimeConfigurationService.get_runtime_config(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Runtime configuration retrieved successfully",
            "data": RuntimeConfigurationResponse.serialize(config, build_ready)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@runtime_config_bp.route("", methods=["PUT"])
@login_required
def update_runtime_config(application_id):
    """
    Overrides the runtime configuration parameters with custom overrides.
    """
    data = request.get_json() or {}
    req = RuntimeConfigurationUpdateRequest(data)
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
        config, build_ready = RuntimeConfigurationService.update_runtime_config(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            data=data
        )
        return jsonify({
            "success": True,
            "message": "Runtime configuration updated successfully",
            "data": RuntimeConfigurationResponse.serialize(config, build_ready)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update runtime configuration",
            "error": e.errors
        }), 400
    finally:
        db.close()

@runtime_config_bp.route("/detect", methods=["POST"])
@login_required
def detect_runtime_config(application_id):
    """
    Forces auto-detection of runtime configurations, discarding manual customizations.
    """
    db = SessionLocal()
    try:
        config = RuntimeConfigurationService.detect_runtime_config(db, application_id, g.current_user.id)
        
        # Calculate build readiness
        from services.build_configuration_service import BuildConfigurationService
        from schemas.build_configuration import BuildConfigurationResponse
        build_config, repo = BuildConfigurationService.get_build_config(db, application_id, g.current_user.id)
        serialized_build = BuildConfigurationResponse.serialize(build_config, repo)
        build_ready = serialized_build.get("build_readiness", False)

        return jsonify({
            "success": True,
            "message": "Runtime configuration auto-detection completed",
            "data": RuntimeConfigurationResponse.serialize(config, build_ready)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Detection failed",
            "error": e.errors
        }), 400
    finally:
        db.close()

@runtime_config_bp.route("/validate", methods=["POST"])
@login_required
def validate_runtime_config(application_id):
    """
    Generates a full runtime validation and readiness report.
    """
    db = SessionLocal()
    try:
        report = RuntimeConfigurationService.validate_runtime_config(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Runtime configuration validation completed",
            "data": report
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400
    finally:
        db.close()
