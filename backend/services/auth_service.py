from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from app.models import User
from utils.security import hash_password, verify_password, decode_access_token
from schemas.auth import ValidationError

class AuthService:
    """
    Business logic layer for user registration, login authentication,
    and retrieving the currently logged-in user from JWT.
    """
    @staticmethod
    def register_user(db: Session, username: str, email: str, password: str, full_name: str | None = None) -> User:
        """
        Registers a new user record. Checks for duplicate username or email first.
        """
        # Check duplicate username
        if db.query(User).filter(func.lower(User.username) == func.lower(username)).first():
            raise ValidationError({"username": "Username is already taken"})

        # Check duplicate email
        if db.query(User).filter(func.lower(User.email) == func.lower(email)).first():
            raise ValidationError({"email": "Email is already registered"})

        # Hash password and create record
        hashed = hash_password(password)
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            hashed_password=hashed,
            role="user",
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def authenticate_user(db: Session, login_id: str, password: str) -> User | None:
        """
        Authenticates a user using their username or email, verifying the bcrypt hash.
        """
        # Find user by username OR email (case-insensitive)
        login_id_clean = login_id.strip()
        user = db.query(User).filter(
            or_(
                func.lower(User.username) == func.lower(login_id_clean),
                func.lower(User.email) == func.lower(login_id_clean)
            )
        ).first()

        if not user:
            return None

        # Verify password
        if not verify_password(password, user.hashed_password):
            return None

        return user

    @staticmethod
    def get_current_user(db: Session, token: str) -> User | None:
        """
        Decodes a JWT access token and fetches the corresponding User object.
        """
        payload = decode_access_token(token)
        if not payload:
            return None
        
        username = payload.get("sub")
        if not username:
            return None

        return db.query(User).filter(User.username == username).first()
