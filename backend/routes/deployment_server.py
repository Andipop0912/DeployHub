from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from middleware.auth_middleware import login_required
from services.deployment_server_service import DeploymentServerService
from schemas.deployment_server import (
    DeploymentServerCreate,
    DeploymentServerUpdate,
    DeploymentServerResponse,
    DeploymentServerWithApplicationsResponse
)
from schemas.auth import ValidationError
from services.deployment_server_provisioning import DeploymentServerProvisioningService

deployment_server_bp = Blueprint("deployment_servers", __name__, url_prefix="/deployment-servers")

@deployment_server_bp.route("", methods=["POST"])
@login_required
def create_deployment_server():
    """Register a new Deployment Server for a Cloud Account"""
    data = request.get_json() or {}
    try:
        req = DeploymentServerCreate(data)
        req.validate()
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400

    db = SessionLocal()
    try:
        server = DeploymentServerService.create_server(db, g.current_user.id, req)
        
        # Trigger background provisioning if requested
        if getattr(req, 'auto_provision', False):
            DeploymentServerProvisioningService.provision_server_async(server.id, g.current_user.id)
            
        return jsonify({
            "success": True,
            "message": "Deployment server registered successfully",
            "data": DeploymentServerResponse.serialize(server)
        }), 201
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 400
    finally:
        db.close()

@deployment_server_bp.route("", methods=["GET"])
@login_required
def list_deployment_servers():
    """List Deployment Servers (optionally filtered by Cloud Account)"""
    cloud_account_id = request.args.get("cloud_account_id", type=int)
    db = SessionLocal()
    try:
        if cloud_account_id:
            servers = DeploymentServerService.get_servers_for_cloud_account(db, g.current_user.id, cloud_account_id)
        else:
            servers = DeploymentServerService.get_all_servers_for_user(db, g.current_user.id)
            
        return jsonify({
            "success": True,
            "data": [DeploymentServerResponse.serialize(s) for s in servers]
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>", methods=["GET"])
@login_required
def get_deployment_server(server_id):
    """Get specific Deployment Server details"""
    db = SessionLocal()
    try:
        server = DeploymentServerService.get_server(db, g.current_user.id, server_id)
        return jsonify({
            "success": True,
            "data": DeploymentServerResponse.serialize(server)
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 404
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>", methods=["PATCH", "PUT"])
@login_required
def update_deployment_server(server_id):
    """Update Deployment Server metadata"""
    data = request.get_json() or {}
    try:
        req = DeploymentServerUpdate(data)
        req.validate()
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400

    db = SessionLocal()
    try:
        server = DeploymentServerService.update_server(db, g.current_user.id, server_id, req)
        return jsonify({
            "success": True,
            "message": "Deployment server updated",
            "data": DeploymentServerResponse.serialize(server)
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>", methods=["DELETE"])
@login_required
def delete_deployment_server(server_id):
    """Delete a Deployment Server record"""
    db = SessionLocal()
    try:
        DeploymentServerService.delete_server(db, g.current_user.id, server_id)
        return jsonify({
            "success": True,
            "message": "Deployment server deleted successfully"
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/applications", methods=["GET"])
@login_required
def get_server_applications(server_id):
    """Get all applications hosted on this Deployment Server"""
    db = SessionLocal()
    try:
        server = DeploymentServerService.get_server(db, g.current_user.id, server_id)
        return jsonify({
            "success": True,
            "data": DeploymentServerWithApplicationsResponse.serialize(server).get("applications", [])
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 404
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/status", methods=["GET"])
@login_required
def get_server_status(server_id):
    """Get just the status of the Deployment Server"""
    db = SessionLocal()
    try:
        server = DeploymentServerService.get_server(db, g.current_user.id, server_id)
        return jsonify({
            "success": True,
            "data": {
                "id": server.id,
                "status": server.status,
                "last_heartbeat": server.last_heartbeat.isoformat() if server.last_heartbeat else None
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 404
    finally:
        db.close()

# --- Jenkins Integration Endpoints ---

from services.jenkins_service import JenkinsService

@deployment_server_bp.route("/<int:server_id>/jenkins", methods=["GET"])
@login_required
def get_jenkins_metadata(server_id):
    """Returns Jenkins metadata, status, and health."""
    db = SessionLocal()
    try:
        data = JenkinsService.get_jenkins_metadata(db, g.current_user.id, server_id)
        return jsonify({"success": True, "data": data}), 200
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/jenkins/test", methods=["POST"])
@login_required
def test_jenkins_connection(server_id):
    """Attempts authentication and returns connectivity result."""
    db = SessionLocal()
    try:
        result = JenkinsService.test_connection(db, g.current_user.id, server_id)
        return jsonify({"success": True, "data": result}), 200
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/jenkins/sync", methods=["POST"])
@login_required
def sync_jenkins_metadata(server_id):
    """Refreshes Jenkins metadata directly from the server."""
    db = SessionLocal()
    try:
        result = JenkinsService.sync_metadata(db, g.current_user.id, server_id)
        if result.get("success"):
            return jsonify(result), 200
        return jsonify(result), 400
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/jenkins/jobs", methods=["GET"])
@login_required
def get_jenkins_jobs(server_id):
    """Returns all configured Jenkins jobs."""
    db = SessionLocal()
    try:
        jobs = JenkinsService.get_jobs(db, g.current_user.id, server_id)
        return jsonify({"success": True, "data": jobs}), 200
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/restart", methods=["POST"])
@login_required
def restart_server(server_id):
    db = SessionLocal()
    try:
        from services.server_operations_service import ServerOperationsService
        if ServerOperationsService.restart_server(db, server_id, g.current_user.id):
            return jsonify({"success": True, "message": "Restart initiated"}), 200
        return jsonify({"success": False, "message": "Server not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/stop", methods=["POST"])
@login_required
def stop_server(server_id):
    db = SessionLocal()
    try:
        from services.server_operations_service import ServerOperationsService
        if ServerOperationsService.stop_server(db, server_id, g.current_user.id):
            return jsonify({"success": True, "message": "Server stopped"}), 200
        return jsonify({"success": False, "message": "Server not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/start", methods=["POST"])
@login_required
def start_server(server_id):
    db = SessionLocal()
    try:
        from services.server_operations_service import ServerOperationsService
        if ServerOperationsService.start_server(db, server_id, g.current_user.id):
            return jsonify({"success": True, "message": "Server started"}), 200
        return jsonify({"success": False, "message": "Server not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/sync", methods=["POST"])
@login_required
def sync_server(server_id):
    db = SessionLocal()
    try:
        from services.deployment_server_monitoring_service import DeploymentServerMonitoringService
        from app.models.deployment_server import DeploymentServer
        server = db.query(DeploymentServer).filter_by(id=server_id).first()
        if server:
            metrics = DeploymentServerMonitoringService.collect_metrics(db, server)
            return jsonify({"success": True, "message": "Sync complete"}), 200
        return jsonify({"success": False, "message": "Server not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@deployment_server_bp.route("/<int:server_id>/agent/heartbeat", methods=["POST"])
def agent_heartbeat(server_id):
    """
    Endpoint for the DeployHub Agent running on the EC2 instance to send heartbeats,
    report OS metrics, and report status of critical services (Docker, Nginx, Jenkins).
    """
    data = request.get_json() or {}
    db = SessionLocal()
    try:
        from app.models.deployment_server import DeploymentServer
        from app.models.server_metrics import ServerMetrics
        from datetime import datetime, timezone

        server = db.query(DeploymentServer).filter_by(id=server_id).first()
        if not server:
            return jsonify({"success": False, "message": "Server not found"}), 404

        # Update server status and last heartbeat
        server.last_heartbeat = datetime.now(timezone.utc)
        server.agent_status = "ONLINE"
        
        # If the server is in WAITING_FOR_AGENT state, transition it to READY since agent is now connected
        if server.status in ("WAITING_FOR_AGENT", "PROVISIONING", "CREATING"):
            server.status = "READY"
            
        # Update metrics
        metrics = db.query(ServerMetrics).filter_by(deployment_server_id=server.id).first()
        if not metrics:
            metrics = ServerMetrics(deployment_server_id=server.id)
            db.add(metrics)
            
        metrics.cpu_usage_percent = float(data.get("cpu_usage_percent", 0.0))
        metrics.memory_usage_percent = float(data.get("memory_usage_percent", 0.0))
        metrics.disk_usage_percent = float(data.get("disk_usage_percent", 0.0))
        metrics.network_rx_bytes = int(data.get("network_rx_bytes", 0))
        metrics.network_tx_bytes = int(data.get("network_tx_bytes", 0))
        metrics.os_uptime_seconds = int(data.get("os_uptime_seconds", 0))
        
        metrics.docker_service_status = data.get("docker_service_status", "active")
        metrics.nginx_service_status = data.get("nginx_service_status", "active")
        metrics.jenkins_service_status = data.get("jenkins_service_status", "active")
        metrics.last_synced_at = datetime.now(timezone.utc)
        
        db.commit()
        return jsonify({
            "success": True, 
            "message": "Heartbeat received",
            "server_status": server.status
        }), 200
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()
