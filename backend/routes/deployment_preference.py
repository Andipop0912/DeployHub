from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.deployment_preference_service import DeploymentPreferenceService
from schemas.deployment_preference import DeploymentPreferenceUpdateRequest, DeploymentPreferenceResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

deployment_preference_bp = Blueprint("deployment_preference", __name__, url_prefix="/applications/<int:application_id>/deployment-preferences")

@deployment_preference_bp.route("", methods=["GET"])
@login_required
def get_deployment_preferences(application_id):
    """
    Retrieves the DeploymentPreference details for the specified Application.
    If none exists, executes default preferences generation automatically.
    """
    db = SessionLocal()
    try:
        pref = DeploymentPreferenceService.get_or_create_preference(db, application_id, g.current_user.id)
        report = DeploymentPreferenceService.compute_preference_readiness(pref)
        return jsonify({
            "success": True,
            "message": "Deployment preferences retrieved successfully",
            "data": DeploymentPreferenceResponse.serialize(pref, report)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An error occurred while retrieving deployment preferences",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@deployment_preference_bp.route("", methods=["PUT"])
@login_required
def update_deployment_preferences(application_id):
    """
    Overrides the deployment preferences.
    """
    data = request.get_json() or {}
    req = DeploymentPreferenceUpdateRequest(data)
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
        pref = DeploymentPreferenceService.update_preference(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            data=data
        )
        report = DeploymentPreferenceService.compute_preference_readiness(pref)
        return jsonify({
            "success": True,
            "message": "Deployment preferences updated successfully",
            "data": DeploymentPreferenceResponse.serialize(pref, report)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update deployment preferences",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An error occurred while updating deployment preferences",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@deployment_preference_bp.route("/detect", methods=["POST"])
@login_required
def detect_deployment_preferences(application_id):
    """
    Forces generation of default deployment preferences.
    """
    db = SessionLocal()
    try:
        pref = DeploymentPreferenceService.detect_preference(db, application_id, g.current_user.id)
        report = DeploymentPreferenceService.compute_preference_readiness(pref)
        return jsonify({
            "success": True,
            "message": "Deployment preferences auto-detection completed",
            "data": DeploymentPreferenceResponse.serialize(pref, report)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Detection failed",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An error occurred during auto-detection",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@deployment_preference_bp.route("/validate", methods=["POST"])
@login_required
def validate_deployment_preferences(application_id):
    """
    Generates a deployment preference validation report.
    """
    db = SessionLocal()
    try:
        pref = DeploymentPreferenceService.get_or_create_preference(db, application_id, g.current_user.id)
        report = DeploymentPreferenceService.compute_preference_readiness(pref)
        return jsonify({
            "success": True,
            "message": "Deployment preferences validation completed",
            "data": report
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An error occurred during validation",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()
