from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.health_check_configuration_service import HealthCheckConfigurationService
from schemas.health_check_configuration import HealthCheckConfigurationUpdateRequest, HealthCheckConfigurationResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

health_check_config_bp = Blueprint("health_check_config", __name__, url_prefix="/applications/<int:application_id>/health-check")

@health_check_config_bp.route("", methods=["GET"])
@login_required
def get_health_check_config(application_id):
    """
    Retrieves the HealthCheckConfiguration details for the specified Application.
    If none exists, executes auto-detection automatically.
    """
    db = SessionLocal()
    try:
        config = HealthCheckConfigurationService.get_or_create_config(db, application_id, g.current_user.id)
        report = HealthCheckConfigurationService.compute_health_readiness(config)
        return jsonify({
            "success": True,
            "message": "Health check configuration retrieved successfully",
            "data": HealthCheckConfigurationResponse.serialize(config, report)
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
            "message": "An error occurred while retrieving health check configuration",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@health_check_config_bp.route("", methods=["PUT"])
@login_required
def update_health_check_config(application_id):
    """
    Overrides the health check configuration parameters.
    """
    data = request.get_json() or {}
    req = HealthCheckConfigurationUpdateRequest(data)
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
        config = HealthCheckConfigurationService.update_config(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            data=data
        )
        report = HealthCheckConfigurationService.compute_health_readiness(config)
        return jsonify({
            "success": True,
            "message": "Health check configuration updated successfully",
            "data": HealthCheckConfigurationResponse.serialize(config, report)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update health check configuration",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An error occurred while updating health check configuration",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@health_check_config_bp.route("/detect", methods=["POST"])
@login_required
def detect_health_check_config(application_id):
    """
    Forces auto-detection of health check configurations.
    """
    db = SessionLocal()
    try:
        config = HealthCheckConfigurationService.detect_config(db, application_id, g.current_user.id)
        report = HealthCheckConfigurationService.compute_health_readiness(config)
        return jsonify({
            "success": True,
            "message": "Health check configuration auto-detection completed",
            "data": HealthCheckConfigurationResponse.serialize(config, report)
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

@health_check_config_bp.route("/validate", methods=["POST"])
@login_required
def validate_health_check_config(application_id):
    """
    Generates a health check validation and readiness report.
    """
    db = SessionLocal()
    try:
        # Fetch existing or default config first
        config = HealthCheckConfigurationService.get_or_create_config(db, application_id, g.current_user.id)
        report = HealthCheckConfigurationService.compute_health_readiness(config)
        return jsonify({
            "success": True,
            "message": "Health check configuration validation completed",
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
