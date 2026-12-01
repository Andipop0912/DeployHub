from flask import Blueprint, request, jsonify, g
from app.db.database import SessionLocal
from services.auth_service import AuthService
from schemas.auth import RegisterRequest, LoginRequest, UserResponse, TokenResponse, ValidationError
from middleware.auth_middleware import login_required
from utils.security import create_access_token
from config import Config

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Registers a new user account.
    """
    data = request.get_json() or {}
    req = RegisterRequest(data)
    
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
        user = AuthService.register_user(
            db=db,
            username=req.username,
            email=req.email,
            password=req.password,
            full_name=req.full_name
        )
        return jsonify({
            "success": True,
            "message": "User registered successfully",
            "data": UserResponse.serialize(user)
        }), 201
    except ValidationError as e:
        return jsonify({
            "success": False,
            "message": "Registration failed",
            "error": e.errors
        }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "An unexpected error occurred during registration",
            "error": {"server": str(e)}
        }), 500
    finally:
        db.close()

@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Authenticates a user and returns a JWT access token.
    Accepts email or username along with the password.
    """
    data = request.get_json() or {}
    req = LoginRequest(data)
    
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
        user = AuthService.authenticate_user(db, req.username_or_email, req.password)
        if not user:
            return jsonify({
                "success": False,
                "message": "Invalid username/email or password",
                "error": {"credentials": "The credentials provided are invalid"}
            }), 401

        if not user.is_active:
            return jsonify({
                "success": False,
                "message": "User account is deactivated",
                "error": {"user": "This user account is inactive"}
            }), 403

        access_token = create_access_token({"sub": user.username})
        expires_in = Config.ACCESS_TOKEN_EXPIRE_MINUTES * 60

        return jsonify({
            "success": True,
            "message": "Login successful",
            "data": TokenResponse.serialize(access_token, expires_in, user)
        }), 200
    finally:
        db.close()

@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    """
    Retrieves the currently logged-in user details.
    """
    user = g.current_user
    return jsonify({
        "success": True,
        "message": "Current user retrieved successfully",
        "data": UserResponse.serialize(user)
    }), 200

@auth_bp.route("/logout", methods=["POST"])
def logout():
    """
    Stateless JWT logout placeholder (client should delete their token).
    """
    return jsonify({
        "success": True,
        "message": "Logout successful (token discarded client-side)",
        "data": {}
    }), 200
