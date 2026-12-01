from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.build_configuration_service import BuildConfigurationService
from schemas.build_configuration import BuildConfigurationUpdateRequest, BuildConfigurationResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

build_config_bp = Blueprint("build_config", __name__, url_prefix="/applications/<int:application_id>/build-config")

@build_config_bp.route("", methods=["GET"])
@login_required
def get_build_config(application_id):
    """
    Retrieves the BuildConfiguration for the specified Application.
    If no build configuration exists, triggers auto-detection.
    """
    db = SessionLocal()
    try:
        config, repo = BuildConfigurationService.get_build_config(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Build configuration retrieved successfully",
            "data": BuildConfigurationResponse.serialize(config, repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@build_config_bp.route("", methods=["PUT"])
@login_required
def update_build_config(application_id):
    """
    Overrides the BuildConfiguration parameters (e.g. customized build/run commands).
    """
    data = request.get_json() or {}
    req = BuildConfigurationUpdateRequest(data)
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
        config, repo = BuildConfigurationService.update_build_config(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            data=data
        )
        return jsonify({
            "success": True,
            "message": "Build configuration updated successfully",
            "data": BuildConfigurationResponse.serialize(config, repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update build configuration",
            "error": e.errors
        }), 400
    finally:
        db.close()

@build_config_bp.route("/detect", methods=["POST"])
@login_required
def detect_build_config(application_id):
    """
    Forces auto-detection, resetting any customizations back to framework defaults.
    """
    db = SessionLocal()
    try:
        config = BuildConfigurationService.detect_build_config(db, application_id, g.current_user.id)
        repo = db.query(config.__class__).filter_name = "repositories" # Just fetch repo
        from app.models import Repository
        repo = db.query(Repository).filter(Repository.application_id == application_id).first()
        return jsonify({
            "success": True,
            "message": "Build configuration auto-detection completed",
            "data": BuildConfigurationResponse.serialize(config, repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Detection failed",
            "error": e.errors
        }), 400
    finally:
        db.close()

@build_config_bp.route("/validate", methods=["POST"])
@login_required
def validate_build_config(application_id):
    """
    Generates a full build validation and readiness report.
    """
    db = SessionLocal()
    try:
        report = BuildConfigurationService.validate_build_config(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Build configuration validation completed",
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


@build_config_bp.route("/generate", methods=["POST"])
@login_required
def generate_build_config(application_id):
    """
    Triggers/forces generation of BuildConfiguration based on the scanner profile.
    """
    db = SessionLocal()
    try:
        config = BuildConfigurationService.detect_build_config(db, application_id, g.current_user.id)
        from app.models import Repository
        repo = db.query(Repository).filter(Repository.application_id == application_id).first()
        return jsonify({
            "success": True,
            "message": "Build configuration generated successfully",
            "data": BuildConfigurationResponse.serialize(config, repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to generate build configuration",
            "error": e.errors
        }), 400
    finally:
        db.close()


@build_config_bp.route("/refresh", methods=["POST"])
@login_required
def refresh_build_config(application_id):
    """
    Re-scans repository and refreshes the BuildConfiguration.
    """
    db = SessionLocal()
    try:
        config = BuildConfigurationService.detect_build_config(db, application_id, g.current_user.id)
        from app.models import Repository
        repo = db.query(Repository).filter(Repository.application_id == application_id).first()
        return jsonify({
            "success": True,
            "message": "Build configuration refreshed successfully",
            "data": BuildConfigurationResponse.serialize(config, repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to refresh build configuration",
            "error": e.errors
        }), 400
    finally:
        db.close()
