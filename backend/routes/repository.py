from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.repository_service import RepositoryService
from schemas.repository import RepositoryConnectRequest, RepositoryUpdateRequest, RepositoryResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

repository_bp = Blueprint("repository", __name__, url_prefix="/applications/<int:application_id>/repository")

@repository_bp.route("/connect", methods=["POST"])
@login_required
def connect_repository(application_id):
    """
    Connects a Git repository to the specified Application.
    """
    data = request.get_json() or {}
    req = RepositoryConnectRequest(data)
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
        repo = RepositoryService.connect_repository(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            repository_url=req.repository_url,
            provider=req.provider,
            default_branch=req.default_branch,
            sync_strategy=req.sync_strategy
        )
        return jsonify({
            "success": True,
            "message": "Repository connected successfully",
            "data": RepositoryResponse.serialize(repo)
        }), 201
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to connect repository",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("", methods=["GET"])
@login_required
def get_repository(application_id):
    """
    Retrieves the connected repository details for an Application.
    """
    db = SessionLocal()
    try:
        repo = RepositoryService.get_repository(db, application_id, g.current_user.id)
        if not repo:
            return jsonify({
                "success": False,
                "message": "No repository connected to this application",
                "error": {"repository": "Not found"}
            }), 404
        return jsonify({
            "success": True,
            "message": "Repository details retrieved successfully",
            "data": RepositoryResponse.serialize(repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("", methods=["PUT"])
@login_required
def update_repository(application_id):
    """
    Updates the repository connection or active branch settings.
    """
    data = request.get_json() or {}
    req = RepositoryUpdateRequest(data)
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
        repo = RepositoryService.get_repository(db, application_id, g.current_user.id)
        if not repo:
            return jsonify({
                "success": False,
                "message": "No repository connected to this application",
                "error": {"repository": "Not found"}
            }), 404
        
        if req.current_branch:
            repo = RepositoryService.change_branch(db, application_id, g.current_user.id, req.current_branch)
        
        if req.status:
            repo.status = req.status
            db.commit()

        if req.health:
            repo.health = req.health
            db.commit()

        if req.sync_strategy:
            repo.sync_strategy = req.sync_strategy
            db.commit()
            
        return jsonify({
            "success": True,
            "message": "Repository updated successfully",
            "data": RepositoryResponse.serialize(repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update repository",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("", methods=["DELETE"])
@login_required
def disconnect_repository(application_id):
    """
    Disconnects/deletes a repository connection from an Application.
    """
    db = SessionLocal()
    try:
        success = RepositoryService.disconnect_repository(db, application_id, g.current_user.id)
        if not success:
            return jsonify({
                "success": False,
                "message": "No repository connected to this application",
                "error": {"repository": "Not found"}
            }), 404
        return jsonify({
            "success": True,
            "message": "Repository disconnected successfully",
            "data": {}
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Action denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("/validate", methods=["POST"])
@login_required
def validate_repository_route(application_id):
    """
    Validates a repository URL format and access permissions, returning a full report.
    """
    db = SessionLocal()
    try:
        RepositoryService.verify_ownership(db, application_id, g.current_user.id)
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

    data = request.get_json() or {}
    repository_url = data.get("repository_url")
    current_branch = data.get("current_branch", "main")
    if not repository_url:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": {"repository_url": "Repository URL is required"}
        }), 400

    report = RepositoryService.generate_validation_report(repository_url, current_branch)
    return jsonify({
        "success": True,
        "message": "Repository validation report generated successfully",
        "data": report
    }), 200

@repository_bp.route("/sync", methods=["POST"])
@login_required
def sync_repository_route(application_id):
    """
    Synchronizes the repository metadata and latest commit details.
    """
    db = SessionLocal()
    try:
        repo = RepositoryService.sync_repository(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Repository metadata synced successfully",
            "data": RepositoryResponse.serialize(repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Sync failed",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("/change-branch", methods=["POST"])
@login_required
def change_branch_route(application_id):
    """
    Changes the active deployment branch.
    """
    data = request.get_json() or {}
    branch_name = data.get("branch")
    if not branch_name:
        return jsonify({
            "success": False,
            "message": "Branch name is required",
            "error": {"branch": "Branch parameter missing"}
        }), 400

    db = SessionLocal()
    try:
        repo = RepositoryService.change_branch(db, application_id, g.current_user.id, branch_name)
        return jsonify({
            "success": True,
            "message": f"Branch changed to {branch_name} successfully",
            "data": RepositoryResponse.serialize(repo)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to change branch",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("/branches", methods=["GET"])
@login_required
def get_branches(application_id):
    """
    Lists branches available for selection.
    """
    db = SessionLocal()
    try:
        repo = RepositoryService.get_repository(db, application_id, g.current_user.id)
        if not repo:
            return jsonify({
                "success": False,
                "message": "No repository connected to this application",
                "error": {"repository": "Not found"}
            }), 404
        
        branches = RepositoryService.fetch_branches_list(repo.repository_owner, repo.repository_name)
        return jsonify({
            "success": True,
            "message": "Branches list retrieved successfully",
            "data": {"branches": branches}
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@repository_bp.route("/latest-commit", methods=["GET"])
@login_required
def get_latest_commit(application_id):
    """
    Fetches latest commit details of the current branch.
    """
    db = SessionLocal()
    try:
        repo = RepositoryService.get_repository(db, application_id, g.current_user.id)
        if not repo:
            return jsonify({
                "success": False,
                "message": "No repository connected to this application",
                "error": {"repository": "Not found"}
            }), 404
        
        commit = RepositoryService.sync_commit_details(repo.repository_owner, repo.repository_name, repo.current_branch)
        return jsonify({
            "success": True,
            "message": "Latest commit retrieved successfully",
            "data": {"commit": commit}
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()
