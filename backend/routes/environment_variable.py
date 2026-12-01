from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.environment_variable_service import EnvironmentVariableService
from schemas.environment_variable import (
    EnvironmentVariableCreateRequest,
    EnvironmentVariableUpdateRequest,
    EnvironmentVariableResponse
)
from schemas.auth import ValidationError
from middleware.auth_middleware import login_required

environment_bp = Blueprint("environment", __name__, url_prefix="/applications/<int:application_id>/environment")

@environment_bp.route("", methods=["GET"])
@login_required
def list_variables(application_id):
    """
    Lists all environment variables for the specified Application (values masked).
    """
    db = SessionLocal()
    try:
        vars_list = EnvironmentVariableService.list_variables(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Environment variables retrieved successfully",
            "data": [EnvironmentVariableResponse.serialize(v) for v in vars_list]
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@environment_bp.route("", methods=["POST"])
@login_required
def create_variable(application_id):
    """
    Creates a new environment variable.
    """
    data = request.get_json() or {}
    req = EnvironmentVariableCreateRequest(data)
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
        var = EnvironmentVariableService.create_variable(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            key=req.key,
            value=req.value,
            description=req.description,
            is_secret=req.is_secret,
            is_required=req.is_required,
            category=req.category
        )
        return jsonify({
            "success": True,
            "message": "Environment variable created successfully",
            "data": EnvironmentVariableResponse.serialize(var)
        }), 201
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to create environment variable",
            "error": e.errors
        }), 400
    finally:
        db.close()

@environment_bp.route("/<int:variable_id>", methods=["GET"])
@login_required
def get_variable(application_id, variable_id):
    """
    Retrieves detailed metadata for a single variable (value masked).
    """
    db = SessionLocal()
    try:
        var = EnvironmentVariableService.get_variable(db, application_id, g.current_user.id, variable_id)
        return jsonify({
            "success": True,
            "message": "Environment variable details retrieved successfully",
            "data": EnvironmentVariableResponse.serialize(var)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Variable not found or access denied",
            "error": e.errors
        }), 400
    finally:
        db.close()

@environment_bp.route("/<int:variable_id>", methods=["PUT"])
@login_required
def update_variable(application_id, variable_id):
    """
    Updates configuration attributes of an existing variable.
    """
    data = request.get_json() or {}
    req = EnvironmentVariableUpdateRequest(data)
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
        var = EnvironmentVariableService.update_variable(
            db=db,
            app_id=application_id,
            owner_id=g.current_user.id,
            var_id=variable_id,
            data=data
        )
        return jsonify({
            "success": True,
            "message": "Environment variable updated successfully",
            "data": EnvironmentVariableResponse.serialize(var)
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to update environment variable",
            "error": e.errors
        }), 400
    finally:
        db.close()

@environment_bp.route("/<int:variable_id>", methods=["DELETE"])
@login_required
def delete_variable(application_id, variable_id):
    """
    Deletes an environment variable from the database.
    """
    db = SessionLocal()
    try:
        success = EnvironmentVariableService.delete_variable(db, application_id, g.current_user.id, variable_id)
        return jsonify({
            "success": True,
            "message": "Environment variable deleted successfully",
            "data": {}
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Failed to delete variable",
            "error": e.errors
        }), 400
    finally:
        db.close()

@environment_bp.route("/generate-defaults", methods=["POST"])
@login_required
def generate_defaults(application_id):
    """
    Auto-populates framework-recommended environment placeholders.
    """
    db = SessionLocal()
    try:
        vars_list = EnvironmentVariableService.generate_defaults(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Default environment placeholders generated successfully",
            "data": [EnvironmentVariableResponse.serialize(v) for v in vars_list]
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Generation failed",
            "error": e.errors
        }), 400
    finally:
        db.close()

@environment_bp.route("/validate", methods=["POST"])
@login_required
def validate_environment(application_id):
    """
    Calculates environment config validation and readiness report.
    """
    db = SessionLocal()
    try:
        report = EnvironmentVariableService.validate_environment(db, application_id, g.current_user.id)
        return jsonify({
            "success": True,
            "message": "Environment configuration validation completed",
            "data": report
        }), 200
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Validation failed",
            "error": e.errors
        }), 400
    finally:
        db.close()
