from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from middleware.auth_middleware import login_required
from services.cloud_account_services import CloudAccountService, IAMPolicyGenerator, CredentialDecryptionProvider
from services.cloud_provider import AWSProvider
from schemas.cloud_account import (
    CloudAccountConnectRequest,
    CloudAccountUpdateRequest,
    CloudAccountResponse
)
from schemas.auth import ValidationError

cloud_accounts_bp = Blueprint("cloud_accounts", __name__, url_prefix="/cloud-accounts")

@cloud_accounts_bp.route("/connect", methods=["POST"])
@login_required
def connect_cloud_account():
    """
    Validates, encrypts, and connects a new cloud provider credential set.
    """
    data = request.get_json() or {}
    req = CloudAccountConnectRequest(data)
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
        account = CloudAccountService.connect_cloud_account(
            db=db,
            owner_id=g.current_user.id,
            data=data
        )
        report = CloudAccountService.validate_cloud_account(
            db=db,
            account_id=account.id,
            owner_id=g.current_user.id
        )
        return jsonify({
            "success": True,
            "message": "Cloud account connected successfully",
            "data": {
                "account": CloudAccountResponse.serialize(account),
                "validation_report": report
            }
        }), 201
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to connect cloud account",
            "error": e.errors
        }), 400
    finally:
        db.close()


@cloud_accounts_bp.route("", methods=["GET"])
@login_required
def get_cloud_accounts():
    """
    Retrieves all connected cloud accounts for the authenticated user.
    """
    db = SessionLocal()
    try:
        accounts = CloudAccountService.get_cloud_accounts(db, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Cloud accounts retrieved successfully",
            "data": [CloudAccountResponse.serialize(a) for a in accounts]
        }), 200
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>", methods=["GET"])
@login_required
def get_cloud_account(account_id):
    """
    Retrieves details of a specific cloud account.
    """
    db = SessionLocal()
    try:
        account = CloudAccountService.get_cloud_account(db, account_id, g.current_user.id)
        if not account:
            return jsonify({
                "success": False,
                "message": "Cloud account not found",
                "error": {"cloud_account": "Not found"}
            }), 404
        return jsonify({
            "success": True,
            "message": "Cloud account retrieved successfully",
            "data": CloudAccountResponse.serialize(account)
        }), 200
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>", methods=["PUT"])
@login_required
def update_cloud_account(account_id):
    """
    Updates configuration or metadata of a cloud account.
    """
    data = request.get_json() or {}
    req = CloudAccountUpdateRequest(data)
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
        account = CloudAccountService.update_cloud_account(
            db=db,
            account_id=account_id,
            owner_id=g.current_user.id,
            data=data
        )
        return jsonify({
            "success": True,
            "message": "Cloud account updated successfully",
            "data": CloudAccountResponse.serialize(account)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update cloud account",
            "error": e.errors
        }), 400
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>", methods=["DELETE"])
@login_required
def delete_cloud_account(account_id):
    """
    Removes a connected cloud account.
    """
    db = SessionLocal()
    try:
        success = CloudAccountService.delete_cloud_account(db, account_id, g.current_user.id)
        if not success:
            return jsonify({
                "success": False,
                "message": "Cloud account not found",
                "error": {"cloud_account": "Not found"}
            }), 404
        return jsonify({
            "success": True,
            "message": "Cloud account deleted successfully"
        }), 200
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>/validate", methods=["POST"])
@login_required
def validate_cloud_account(account_id):
    """
    Manually triggers STS/IAM credential validation and analysis.
    """
    db = SessionLocal()
    try:
        report = CloudAccountService.validate_cloud_account(
            db=db,
            account_id=account_id,
            owner_id=g.current_user.id
        )
        return jsonify({
            "success": report["success"],
            "message": "Credential validation check completed",
            "data": report
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation check failed",
            "error": e.errors
        }), 400
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>/recommended-policy", methods=["GET"])
@login_required
def get_recommended_policy(account_id):
    """
    Retrieves the minimal IAM security policy recommended for DeployHub.
    """
    db = SessionLocal()
    try:
        account = CloudAccountService.get_cloud_account(db, account_id, g.current_user.id)
        if not account:
            return jsonify({
                "success": False,
                "message": "Cloud account not found",
                "error": {"cloud_account": "Not found"}
            }), 404
            
        policy = IAMPolicyGenerator.generate()
        return jsonify({
            "success": True,
            "message": "Recommended minimum IAM policy retrieved successfully",
            "data": {
                "policy": policy
            }
        }), 200
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>/rotate", methods=["POST"])
@login_required
def rotate_cloud_account(account_id):
    """
    Exposes credential rotation capabilities. Updates encrypted payload,
    invalidates cached session data, and updates validation logs.
    """
    data = request.get_json() or {}
    db = SessionLocal()
    try:
        report = CloudAccountService.rotate_cloud_account(
            db=db,
            account_id=account_id,
            new_creds=data,
            performed_by=g.current_user.id
        )
        account = CloudAccountService.get_cloud_account(db, account_id, g.current_user.id)
        return jsonify({
            "success": report["success"],
            "message": "Credential rotation completed successfully",
            "data": {
                "account": CloudAccountResponse.serialize(account),
                "validation_report": report
            }
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Rotation validation failed",
            "error": e.errors
        }), 400
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>/readiness", methods=["GET"])
@login_required
def get_cloud_account_readiness(account_id):
    """
    Returns granular IAM capability checks for setup wizard integration.
    """
    db = SessionLocal()
    try:
        account = CloudAccountService.get_cloud_account(db, account_id, g.current_user.id)
        if not account:
            return jsonify({
                "success": False,
                "message": "Cloud account not found",
                "error": {"cloud_account": "Not found"}
            }), 404

        creds = CredentialDecryptionProvider.get_decrypted_credentials(account)
        provider = AWSProvider()
        
        # Analyze using layered permission checks
        report = provider.validate_permissions(creds, account.arn or "", account.authentication_method)
        
        return jsonify({
            "success": True,
            "message": "Cloud account permission readiness analyzed",
            "data": report
        }), 200
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>/set-default", methods=["POST"])
@login_required
def set_default_cloud_account(account_id):
    """
    Utility endpoint to set a default cloud account.
    """
    db = SessionLocal()
    try:
        # Perform actual setting of default in service
        account = CloudAccountService.set_default_cloud_account(db, account_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": f"Cloud account '{account.account_name}' set as preferred default successfully"
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to set default cloud account",
            "error": e.errors
        }), 400
    finally:
        db.close()


@cloud_accounts_bp.route("/<int:account_id>/setup-status", methods=["GET"])
@login_required
def get_cloud_account_setup_status(account_id):
    """
    Returns the guided setup wizard progress checklist (Steps 1 to 7) for a cloud account.
    """
    db = SessionLocal()
    try:
        account = CloudAccountService.get_cloud_account(db, account_id, g.current_user.id)
        if not account:
            return jsonify({
                "success": False,
                "message": "Cloud account not found",
                "error": {"cloud_account": "Not found"}
            }), 404

        # Step 1: Connect Cloud Provider (already connected since the account exists in DB)
        step_1_connected = True

        # Step 2: Validate Credentials (status is connected)
        step_2_validated = (account.status == "connected")

        # Step 3: Analyze IAM Permissions
        # Run active layered check to determine readiness score
        creds = CredentialDecryptionProvider.get_decrypted_credentials(account)
        provider = AWSProvider()
        
        perms = {"readiness_score": 0, "overall_status": "FAIL", "missing_actions": []}
        if step_2_validated:
            try:
                perms = provider.validate_permissions(creds, account.arn or "", account.authentication_method)
            except Exception:
                pass

        step_3_permissions_analyzed = (perms.get("readiness_score", 0) > 0)
        
        # Step 4: Generate Recommended IAM Policy
        step_4_policy_generated = True  # We can always generate the policy dynamically

        # Step 5: Select Default Region (default region exists/is configured)
        step_5_region_selected = bool(account.default_region)

        # Step 6: Link Applications
        from app.models.application import Application
        linked_apps = db.query(Application).filter(Application.cloud_account_id == account.id).all()
        step_6_applications_linked = len(linked_apps) > 0

        # Step 7: Deployment Ready
        deployment_ready = step_2_validated and (perms.get("readiness_score", 0) >= 80)

        return jsonify({
            "success": True,
            "message": "Setup wizard progress checklist retrieved",
            "data": {
                "step_1_connected": step_1_connected,
                "step_2_validated": step_2_validated,
                "step_3_permissions_analyzed": step_3_permissions_analyzed,
                "step_4_policy_generated": step_4_policy_generated,
                "step_5_region_selected": step_5_region_selected,
                "step_6_applications_linked": step_6_applications_linked,
                "step_7_deployment_ready": deployment_ready,
                "checklist": {
                    "1_connect_provider": "COMPLETE" if step_1_connected else "PENDING",
                    "2_validate_credentials": "COMPLETE" if step_2_validated else "PENDING",
                    "3_analyze_permissions": "COMPLETE" if step_3_permissions_analyzed else "PENDING",
                    "4_generate_policy": "COMPLETE" if step_4_policy_generated else "PENDING",
                    "5_select_region": "COMPLETE" if step_5_region_selected else "PENDING",
                    "6_link_applications": "COMPLETE" if step_6_applications_linked else "PENDING",
                    "7_deployment_ready": "COMPLETE" if deployment_ready else "PENDING"
                },
                "readiness_score": perms.get("readiness_score", 0),
                "overall_status": perms.get("overall_status", "FAIL"),
                "missing_actions": perms.get("missing_actions", []),
                "linked_application_ids": [app.id for app in linked_apps]
            }
        }), 200
    finally:
        db.close()
