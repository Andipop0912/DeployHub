import json
import time
import threading
import logging
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g, Response
from app.db.database import SessionLocal
from services.deployment_service import DeploymentService
from services.lambda_orchestrator import LambdaOrchestrator
from schemas.deployment import DeploymentCreateRequest, DeploymentStatusUpdateRequest, DeploymentResponse, DeploymentEventResponse
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required
from app.models.deployment import Deployment
from app.models.deployment_event import DeploymentEvent

logger = logging.getLogger(__name__)
deployments_bp = Blueprint("deployments", __name__)

# run_orchestration_async removed in favor of DeploymentExecutionService


# POST endpoints (support both /deployments and /api/deployments)
@deployments_bp.route("/deployments", methods=["POST"])
@deployments_bp.route("/api/deployments", methods=["POST"])
@login_required
def create_orchestrated_deployment():
    """
    Creates a new orchestrated deployment flow immediately returning deployment_id.
    """
    payload = request.get_json() or {}
    
    db = SessionLocal()
    try:
        req = DeploymentCreateRequest(payload)
        req.validate()

        deployment_data = {
            "application_id": req.application_id,
            "deployment_mode": req.deployment_mode,
            "cloud_account_id": req.cloud_account_id,
            "existing_server_id": req.existing_server_id,
            "environment": req.environment,
            "region": req.region,
            "instance_type": req.instance_type,
            "storage_size": req.storage_size,
            "trigger_type": req.trigger_type,
            "commit_hash": req.commit_hash,
            "branch": req.branch
        }

        deployment = DeploymentService.create_deployment(
            db=db,
            app_id=req.application_id,
            owner_id=g.current_user.id,
            data=deployment_data
        )

        # Kickoff async orchestration via DeploymentExecutionService
        from services.deployment_execution_service import DeploymentExecutionService
        DeploymentExecutionService.execute_deployment_async(db, deployment.id)

        return jsonify({
            "success": True,
            "message": "Deployment orchestration pipeline triggered",
            "data": {
                "deployment_id": deployment.id,
                "status": "CREATED",
                "deployment_number": deployment.deployment_number
            }
        }), 202

    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "errors": e.errors
        }), 422
    except Exception as e:
        logger.error(f"Failed to initiate orchestrated deployment: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
    finally:
        db.close()

# SSE event stream
@deployments_bp.route("/deployments/<int:deployment_id>/events", methods=["GET"])
@deployments_bp.route("/api/deployments/<int:deployment_id>/events", methods=["GET"])
def stream_deployment_events(deployment_id):
    """
    SSE stream of status transitions, events, pipeline stage updates, and logs.
    """
    def event_stream():
        db = SessionLocal()
        last_event_id = 0
        last_log_len = 0
        last_status = None
        last_stage = None
        
        from app.models.pipeline_run import PipelineRun
        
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

        try:
            # Yield initial connect signal
            yield "event: open\ndata: Connected\n\n"
            
            while True:
                # 1. Yield high-level deployment events
                events = db.query(DeploymentEvent).filter(
                    DeploymentEvent.deployment_id == deployment_id,
                    DeploymentEvent.id > last_event_id
                ).order_by(DeploymentEvent.id.asc()).all()

                for ev in events:
                    last_event_id = ev.id
                    yield f"data: {json.dumps(DeploymentEventResponse.serialize(ev))}\n\n"

                # 2. Yield pipeline run logs and stages updates
                run = db.query(PipelineRun).filter_by(deployment_id=deployment_id).order_by(PipelineRun.id.desc()).first()
                if run:
                    logs = run.logs or ""
                    current_len = len(logs)
                    
                    if current_len > last_log_len:
                        new_chunk = logs[last_log_len:current_len]
                        yield f"event: log\ndata: {json.dumps({'chunk': new_chunk})}\n\n"
                        last_log_len = current_len
                    
                    if run.status != last_status or run.current_stage != last_stage:
                        stages = [serialize_stage(s) for s in run.stages]
                        stages.sort(key=lambda x: x["id"])
                        yield f"event: update\ndata: {json.dumps({'status': run.status, 'current_stage': run.current_stage, 'stages': stages})}\n\n"
                        last_status = run.status
                        last_stage = run.current_stage

                # 3. Check if deployment has finished (terminal status)
                dep = db.query(Deployment).filter_by(id=deployment_id).first()
                if dep and dep.status in ["COMPLETED", "FAILED", "CANCELLED", "ROLLED_BACK"]:
                    # Catch up any remaining deployment events
                    final_events = db.query(DeploymentEvent).filter(
                        DeploymentEvent.deployment_id == deployment_id,
                        DeploymentEvent.id > last_event_id
                    ).order_by(DeploymentEvent.id.asc()).all()
                    for ev in final_events:
                        yield f"data: {json.dumps(DeploymentEventResponse.serialize(ev))}\n\n"
                        
                    # Catch up any remaining logs or stage updates
                    run = db.query(PipelineRun).filter_by(deployment_id=deployment_id).order_by(PipelineRun.id.desc()).first()
                    if run:
                        logs = run.logs or ""
                        current_len = len(logs)
                        if current_len > last_log_len:
                            new_chunk = logs[last_log_len:current_len]
                            yield f"event: log\ndata: {json.dumps({'chunk': new_chunk})}\n\n"
                        stages = [serialize_stage(s) for s in run.stages]
                        stages.sort(key=lambda x: x["id"])
                        yield f"event: update\ndata: {json.dumps({'status': run.status, 'current_stage': run.current_stage, 'stages': stages})}\n\n"
                    break

                time.sleep(1)
        except Exception as e:
            logger.error(f"SSE event stream disconnected: {e}")
        finally:
            db.close()

    return Response(event_stream(), mimetype="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no"
    })


# Other helper endpoints
@deployments_bp.route("/applications/<int:application_id>/deployments", methods=["GET"])
@login_required
def get_deployment_history(application_id):
    db = SessionLocal()
    try:
        history = DeploymentService.get_deployment_history(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "data": [DeploymentResponse.serialize(d) for d in history]
        }), 200
    finally:
        db.close()

@deployments_bp.route("/deployments/<int:deployment_id>", methods=["GET"])
@login_required
def get_deployment_details(deployment_id):
    db = SessionLocal()
    try:
        deployment = DeploymentService.get_deployment_details(db, deployment_id, g.current_user.id)
        return jsonify({
            "success": True,
            "data": DeploymentResponse.serialize(deployment)
        }), 200
    finally:
        db.close()


@deployments_bp.route("/deployments/<int:deployment_id>/status", methods=["PATCH"])
@deployments_bp.route("/api/deployments/<int:deployment_id>/status", methods=["PATCH"])
@login_required
def update_deployment_status(deployment_id):
    payload = request.get_json() or {}
    try:
        req = DeploymentStatusUpdateRequest(payload)
        req.validate()
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "errors": e.errors
        }), 422

    db = SessionLocal()
    try:
        deployment = DeploymentService.update_status(
            db=db,
            deployment_id=deployment_id,
            owner_id=g.current_user.id,
            data=payload
        )
        return jsonify({
            "success": True,
            "message": "Deployment status updated successfully",
            "data": DeploymentResponse.serialize(deployment)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "errors": e.errors
        }), 422
    except Exception as e:
        logger.error(f"Failed to update deployment status: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
    finally:
        db.close()


@deployments_bp.route("/deployments/<int:deployment_id>/cancel", methods=["POST"])
@deployments_bp.route("/api/deployments/<int:deployment_id>/cancel", methods=["POST"])
@login_required
def cancel_deployment(deployment_id):
    db = SessionLocal()
    try:
        deployment = DeploymentService.cancel_deployment(
            db=db,
            deployment_id=deployment_id,
            owner_id=g.current_user.id
        )
        return jsonify({
            "success": True,
            "message": "Deployment cancelled successfully",
            "data": DeploymentResponse.serialize(deployment)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "errors": e.errors
        }), 422
    except Exception as e:
        logger.error(f"Failed to cancel deployment: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
    finally:
        db.close()


@deployments_bp.route("/deployments", methods=["GET"])
@deployments_bp.route("/api/deployments", methods=["GET"])
@login_required
def get_all_deployments():
    db = SessionLocal()
    try:
        from app.models.application import Application
        user_apps = db.query(Application.id).filter(Application.owner_id == g.current_user.id).all()
        app_ids = [row[0] for row in user_apps]
        
        deployments = db.query(Deployment).filter(Deployment.application_id.in_(app_ids)).order_by(Deployment.created_at.desc()).all()
        return jsonify({
            "success": True,
            "data": [DeploymentResponse.serialize(d) for d in deployments]
        }), 200
    finally:
        db.close()


@deployments_bp.route("/deployments/<int:deployment_id>/stages", methods=["GET"])
@deployments_bp.route("/api/deployments/<int:deployment_id>/stages", methods=["GET"])
@login_required
def get_deployment_stages(deployment_id):
    db = SessionLocal()
    try:
        stages = DeploymentService.get_deployment_stages(db, deployment_id, g.current_user.id)
        serialized_stages = []
        for s in stages:
            serialized_stages.append({
                "id": s.id,
                "pipeline_run_id": s.pipeline_run_id,
                "stage": s.stage,
                "status": s.status,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                "duration": s.duration,
                "logs": s.logs
            })
        serialized_stages.sort(key=lambda x: x["id"])
        return jsonify({
            "success": True,
            "data": serialized_stages
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "errors": e.errors}), 422
    except Exception as e:
        logger.error(f"Failed to fetch deployment stages: {e}")
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


@deployments_bp.route("/deployments/<int:deployment_id>/logs", methods=["GET"])
@deployments_bp.route("/api/deployments/<int:deployment_id>/logs", methods=["GET"])
@login_required
def get_deployment_logs(deployment_id):
    db = SessionLocal()
    try:
        logs = DeploymentService.get_deployment_logs(db, deployment_id, g.current_user.id)
        return jsonify({
            "success": True,
            "logs": logs
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "errors": e.errors}), 422
    except Exception as e:
        logger.error(f"Failed to fetch deployment logs: {e}")
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


@deployments_bp.route("/deployments/<int:deployment_id>/redeploy", methods=["POST"])
@deployments_bp.route("/api/deployments/<int:deployment_id>/redeploy", methods=["POST"])
@login_required
def redeploy_deployment(deployment_id):
    db = SessionLocal()
    try:
        new_dep = DeploymentService.redeploy_deployment(db, deployment_id, g.current_user.id)
        
        # Kickoff async orchestration via DeploymentExecutionService
        from services.deployment_execution_service import DeploymentExecutionService
        DeploymentExecutionService.execute_deployment_async(db, new_dep.id)

        return jsonify({
            "success": True,
            "message": "Deployment redeployment pipeline triggered",
            "data": {
                "deployment_id": new_dep.id,
                "status": "CREATED",
                "deployment_number": new_dep.deployment_number
            }
        }), 202
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "errors": e.errors}), 422
    except Exception as e:
        logger.error(f"Failed to redeploy deployment: {e}")
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


@deployments_bp.route("/deployments/<int:deployment_id>", methods=["DELETE"])
@deployments_bp.route("/api/deployments/<int:deployment_id>", methods=["DELETE"])
@login_required
def delete_deployment(deployment_id):
    db = SessionLocal()
    try:
        DeploymentService.delete_deployment(db, deployment_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Deployment deleted successfully"
        }), 200
    except ValidationError as e:
        return jsonify({"success": False, "message": "Validation failed", "errors": e.errors}), 422
    except Exception as e:
        logger.error(f"Failed to delete deployment: {e}")
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


