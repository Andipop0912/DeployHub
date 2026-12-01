from functools import wraps
from flask import request, jsonify, g
from app.db.database import SessionLocal
from services.auth_service import AuthService
from jose import jwt, ExpiredSignatureError, JWTError
from config import Config

def get_token_from_header() -> tuple[str | None, str | None]:
    """
    Parses and extracts the Bearer token from the Authorization header.
    Returns (token, error_message).
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return None, "Authorization header is missing"
    
    parts = auth_header.split()
    if len(parts) == 0:
        return None, "Authorization header is empty"
    elif parts[0].lower() != "bearer":
        return None, "Authorization header must start with Bearer"
    elif len(parts) == 1:
        return None, "Token missing in Bearer header"
    elif len(parts) > 2:
        return None, "Authorization header must be Bearer <token>"
        
    return parts[1], None

def login_required(f):
    """
    Route decorator requiring valid JWT authentication.
    Injects the authenticated user object into `g.current_user`.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token, err = get_token_from_header()
        if err:
            return jsonify({
                "success": False,
                "message": err,
                "error": {"code": "UNAUTHORIZED", "detail": "Missing or malformed Authorization header"}
            }), 401

        # Check signature validation and expiration status explicitly
        try:
            jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.ALGORITHM])
        except ExpiredSignatureError:
            return jsonify({
                "success": False,
                "message": "Token has expired",
                "error": {"code": "UNAUTHORIZED", "detail": "Signature has expired"}
            }), 401
        except JWTError:
            return jsonify({
                "success": False,
                "message": "Invalid token signature or payload",
                "error": {"code": "UNAUTHORIZED", "detail": "Invalid token"}
            }), 401

        db = SessionLocal()
        try:
            user = AuthService.get_current_user(db, token)
            if not user:
                return jsonify({
                    "success": False,
                    "message": "User associated with token does not exist",
                    "error": {"code": "UNAUTHORIZED", "detail": "User not found"}
                }), 401

            if not user.is_active:
                return jsonify({
                    "success": False,
                    "message": "User account is deactivated",
                    "error": {"code": "FORBIDDEN", "detail": "Account inactive"}
                }), 403

            # Bind to Flask request context global
            g.current_user = user
        finally:
            db.close()

        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """
    Route decorator requiring valid JWT authentication AND 'admin' role.
    Injects the authenticated admin user object into `g.current_user`.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token, err = get_token_from_header()
        if err:
            return jsonify({
                "success": False,
                "message": err,
                "error": {"code": "UNAUTHORIZED", "detail": "Missing or malformed Authorization header"}
            }), 401

        try:
            jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.ALGORITHM])
        except ExpiredSignatureError:
            return jsonify({
                "success": False,
                "message": "Token has expired",
                "error": {"code": "UNAUTHORIZED", "detail": "Signature has expired"}
            }), 401
        except JWTError:
            return jsonify({
                "success": False,
                "message": "Invalid token signature or payload",
                "error": {"code": "UNAUTHORIZED", "detail": "Invalid token"}
            }), 401

        db = SessionLocal()
        try:
            user = AuthService.get_current_user(db, token)
            if not user:
                return jsonify({
                    "success": False,
                    "message": "User associated with token does not exist",
                    "error": {"code": "UNAUTHORIZED", "detail": "User not found"}
                }), 401

            if not user.is_active:
                return jsonify({
                    "success": False,
                    "message": "User account is deactivated",
                    "error": {"code": "FORBIDDEN", "detail": "Account inactive"}
                }), 403

            if user.role != "admin":
                return jsonify({
                    "success": False,
                    "message": "Admin privileges required",
                    "error": {"code": "FORBIDDEN", "detail": "Requires admin role"}
                }), 403

            # Bind to Flask request context global
            g.current_user = user
        finally:
            db.close()

        return f(*args, **kwargs)
    return decorated_function
