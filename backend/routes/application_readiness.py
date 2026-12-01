from flask import Blueprint, jsonify, g
from app.db.database import SessionLocal
from services.application_readiness_service import ApplicationReadinessService
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

readiness_bp = Blueprint("readiness", __name__, url_prefix="/applications/<int:application_id>/readiness")

@readiness_bp.route("", methods=["GET"])
@login_required
def get_readiness(application_id):
    """
    Returns the aggregated readiness report of the application modules.
    """
    db = SessionLocal()
    try:
        report = ApplicationReadinessService.get_readiness_report(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Application readiness evaluated successfully.",
            "data": report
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
            "message": "An error occurred while evaluating application readiness",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@readiness_bp.route("/refresh", methods=["POST"])
@login_required
def refresh_readiness(application_id):
    """
    Recomputes and returns the dynamic readiness report. Nothing is stored.
    """
    db = SessionLocal()
    try:
        report = ApplicationReadinessService.get_readiness_report(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Application readiness refreshed successfully.",
            "data": report
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Refresh failed",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An error occurred while refreshing readiness status",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()
