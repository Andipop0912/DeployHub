from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from middleware.auth_middleware import login_required
from app.models.application import Application
from app.models.cloud_account import CloudAccount
from services.cloud_account_services import CloudAccountService
from services.repository_service import RepositoryService
from schemas.cloud_account import CloudAccountResponse
from schemas.auth import ValidationError

application_cloud_account_bp = Blueprint("application_cloud_account", __name__, url_prefix="/applications")

@application_cloud_account_bp.route("/<int:app_id>/cloud-account", methods=["GET"])
@login_required
def get_application_cloud_account(app_id):
    """
    Retrieves the cloud account connected to the specified application.
    """
    db = SessionLocal()
    try:
        # Verify application ownership
        app = RepositoryService.verify_ownership(db, app_id, g.current_user.id)
        if not app.cloud_account_id:
            return jsonify({
                "success": True,
                "message": "Application has no cloud account linked",
                "data": None
            }), 200

        account = db.query(CloudAccount).filter(
            CloudAccount.id == app.cloud_account_id,
            CloudAccount.owner_id == g.current_user.id
        ).first()

        if not account:
            return jsonify({
                "success": False,
                "message": "Linked cloud account not found or access denied",
                "data": None
            }), 404

        return jsonify({
            "success": True,
            "message": "Application cloud account retrieved successfully",
            "data": CloudAccountResponse.serialize(account)
        }), 200
    finally:
        db.close()


@application_cloud_account_bp.route("/<int:app_id>/cloud-account", methods=["PUT"])
@login_required
def link_application_cloud_account(app_id):
    """
    Links a cloud account to the specified application.
    """
    data = request.get_json() or {}
    cloud_account_id = data.get("cloud_account_id")

    if not cloud_account_id:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": {"cloud_account_id": "cloud_account_id is required"}
        }), 400

    db = SessionLocal()
    try:
        # Verify application ownership
        app = RepositoryService.verify_ownership(db, app_id, g.current_user.id)

        # Verify cloud account existence and ownership
        account = CloudAccountService.get_cloud_account(db, cloud_account_id, g.current_user.id)
        if not account:
            return jsonify({
                "success": False,
                "message": "Cloud account not found or access denied",
                "error": {"cloud_account_id": "Not found"}
            }), 404

        app.cloud_account_id = account.id
        db.commit()

        # Log audit trail
        CloudAccountService.write_audit_log(
            db=db,
            account_id=account.id,
            action="LINK_APP",
            performed_by=g.current_user.id,
            status="SUCCESS",
            message=f"Application '{app.name}' (ID: {app.id}) linked to Cloud Account."
        )

        return jsonify({
            "success": True,
            "message": "Cloud account linked to application successfully",
            "data": CloudAccountResponse.serialize(account)
        }), 200
    finally:
        db.close()


@application_cloud_account_bp.route("/<int:app_id>/cloud-account", methods=["DELETE"])
@login_required
def unlink_application_cloud_account(app_id):
    """
    Unlinks/disconnects the cloud account from the specified application.
    """
    db = SessionLocal()
    try:
        # Verify application ownership
        app = RepositoryService.verify_ownership(db, app_id, g.current_user.id)
        
        old_account_id = app.cloud_account_id
        if not old_account_id:
            return jsonify({
                "success": True,
                "message": "Application had no cloud account linked"
            }), 200

        app.cloud_account_id = None
        db.commit()

        # Log audit trail
        CloudAccountService.write_audit_log(
            db=db,
            account_id=old_account_id,
            action="UNLINK_APP",
            performed_by=g.current_user.id,
            status="SUCCESS",
            message=f"Application '{app.name}' (ID: {app.id}) unlinked from Cloud Account."
        )

        return jsonify({
            "success": True,
            "message": "Cloud account unlinked from application successfully"
        }), 200
    finally:
        db.close()
