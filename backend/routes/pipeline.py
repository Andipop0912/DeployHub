from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from middleware.auth_middleware import login_required
from services.pipeline_service import PipelineService
from schemas.auth import ValidationError

pipeline_bp = Blueprint("pipelines", __name__, url_prefix="/pipelines")

def serialize_stage(stage):
    return {
        "id": stage.id,
        "pipeline_run_id": stage.pipeline_run_id,
        "stage": stage.stage,
        "status": stage.status,
        "started_at": stage.started_at.isoformat() if stage.started_at else None,
        "completed_at": stage.completed_at.isoformat() if stage.completed_at else None,
        "duration": stage.duration,
        "logs": stage.logs
    }

def serialize_pipeline(run):
    return {
        "id": run.id,
        "deployment_id": run.deployment_id,
        "application_id": run.application_id,
        "status": run.status,
        "current_stage": run.current_stage,
        "trigger_type": run.trigger_type,
        "commit_sha": run.commit_sha,
        "commit_message": run.commit_message,
        "branch": run.branch,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "duration": run.duration,
        "created_by": run.created_by,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "updated_at": run.updated_at.isoformat() if run.updated_at else None,
        "stages": [serialize_stage(s) for s in sorted(run.stages, key=lambda x: x.id)]
    }

@pipeline_bp.route("", methods=["GET"])
@login_required
def list_pipelines():
    db = SessionLocal()
    try:
        filters = {
            "status": request.args.get("status"),
            "application_id": request.args.get("application_id"),
            "branch": request.args.get("branch"),
            "search": request.args.get("search"),
            "limit": request.args.get("limit", default=50, type=int),
            "offset": request.args.get("offset", default=0, type=int)
        }
        runs = PipelineService.get_pipelines(db, g.current_user.id, filters)
        return jsonify({
            "success": True,
            "data": [serialize_pipeline(run) for run in runs]
        }), 200
    finally:
        db.close()

@pipeline_bp.route("/<int:run_id>", methods=["GET"])
@login_required
def get_pipeline(run_id):
    db = SessionLocal()
    try:
        run = PipelineService.get_pipeline_details(db, run_id, g.current_user.id)
        if not run:
            return jsonify({"success": False, "message": "Pipeline not found"}), 404
        return jsonify({
            "success": True,
            "data": serialize_pipeline(run)
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "error": e.errors}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 404
    finally:
        db.close()

@pipeline_bp.route("/<int:run_id>/logs", methods=["GET"])
@login_required
def get_pipeline_logs(run_id):
    db = SessionLocal()
    try:
        run = PipelineService.get_pipeline_details(db, run_id, g.current_user.id)
        if not run:
            return jsonify({"success": False, "message": "Pipeline not found"}), 404
        return jsonify({
            "success": True,
            "logs": run.logs or ""
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "error": e.errors}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 404
    finally:
        db.close()

@pipeline_bp.route("/<int:run_id>/cancel", methods=["POST"])
@login_required
def cancel_pipeline(run_id):
    db = SessionLocal()
    try:
        run = PipelineService.cancel_pipeline(db, run_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Pipeline cancelled successfully",
            "data": serialize_pipeline(run)
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "error": e.errors}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@pipeline_bp.route("/<int:run_id>/retry", methods=["POST"])
@login_required
def retry_pipeline(run_id):
    db = SessionLocal()
    try:
        run = PipelineService.retry_pipeline(db, run_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Pipeline retry triggered successfully",
            "data": serialize_pipeline(run)
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "error": e.errors}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()
