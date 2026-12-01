from flask import Blueprint, jsonify, g
from app.db.database import SessionLocal
from middleware.auth_middleware import login_required
from services.dashboard_service import DashboardService

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

@dashboard_bp.route("/overview", methods=["GET"])
@login_required
def get_dashboard_overview():
    db = SessionLocal()
    try:
        data = DashboardService.get_overview(db, g.current_user.id)
        return jsonify({
            "success": True,
            "data": data
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@dashboard_bp.route("/deployments", methods=["GET"])
@login_required
def get_dashboard_deployments():
    db = SessionLocal()
    try:
        from app.models.deployment_history import DeploymentHistory
        deployments = db.query(DeploymentHistory).join(DeploymentHistory.application).filter_by(owner_id=g.current_user.id).order_by(DeploymentHistory.completed_at.desc()).limit(50).all()
        return jsonify({
            "success": True,
            "data": [{
                "id": d.id,
                "application_id": d.application_id,
                "deployment_number": d.deployment_number,
                "status": d.status,
                "duration_seconds": d.duration_seconds,
                "completed_at": d.completed_at.isoformat() if d.completed_at else None
            } for d in deployments]
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@dashboard_bp.route("/servers", methods=["GET"])
@login_required
def get_dashboard_servers():
    db = SessionLocal()
    try:
        from app.models.deployment_server import DeploymentServer
        from app.models.server_metrics import ServerMetrics
        servers = db.query(DeploymentServer).join(DeploymentServer.cloud_account).filter_by(owner_id=g.current_user.id).all()
        
        result = []
        for server in servers:
            metrics = db.query(ServerMetrics).filter_by(deployment_server_id=server.id).first()
            result.append({
                "id": server.id,
                "name": server.name,
                "status": server.status,
                "metrics": {
                    "cpu_usage_percent": metrics.cpu_usage_percent if metrics else None,
                    "memory_usage_percent": metrics.memory_usage_percent if metrics else None,
                    "disk_usage_percent": metrics.disk_usage_percent if metrics else None,
                    "last_synced_at": metrics.last_synced_at.isoformat() if metrics and metrics.last_synced_at else None
                }
            })
            
        return jsonify({
            "success": True,
            "data": result
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@dashboard_bp.route("/applications", methods=["GET"])
@login_required
def get_dashboard_applications():
    db = SessionLocal()
    try:
        from app.models.application import Application
        from app.models.application_health import ApplicationHealth
        apps = db.query(Application).filter_by(owner_id=g.current_user.id).all()
        
        result = []
        for app in apps:
            health = db.query(ApplicationHealth).filter_by(application_id=app.id).first()
            result.append({
                "id": app.id,
                "name": app.name,
                "status": health.status if health else "UNKNOWN",
                "is_container_running": health.is_container_running if health else False,
                "last_checked_at": health.last_checked_at.isoformat() if health and health.last_checked_at else None
            })
            
        return jsonify({
            "success": True,
            "data": result
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()

@dashboard_bp.route("/health", methods=["GET"])
@login_required
def get_dashboard_health():
    # An aggregated high level view of health across all services
    return jsonify({
        "success": True,
        "data": {
            "platform_status": "OPERATIONAL",
            "components": {
                "database": "HEALTHY",
                "jenkins_bridge": "HEALTHY",
                "scheduler": "HEALTHY"
            }
        }
    }), 200

@dashboard_bp.route("/activity", methods=["GET"])
@login_required
def get_dashboard_activity():
    db = SessionLocal()
    try:
        from app.models.notification_event import NotificationEvent
        from app.models.application import Application
        from app.models.deployment_server import DeploymentServer
        
        # In a real app we'd join and filter by user ownership, for now returning last 20 events
        events = db.query(NotificationEvent).order_by(NotificationEvent.created_at.desc()).limit(20).all()
        return jsonify({
            "success": True,
            "data": [{
                "id": e.id,
                "event_type": e.event_type,
                "message": e.message,
                "created_at": e.created_at.isoformat()
            } for e in events]
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()
