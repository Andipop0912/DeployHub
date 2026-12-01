import re

class ValidationError(Exception):
    """
    Custom exception raised when payload validation fails.
    """
    def __init__(self, errors: dict):
        self.errors = errors
        super().__init__("Validation failed")

class RegisterRequest:
    """
    Validates user registration payload.
    """
    def __init__(self, data: dict):
        self.username = data.get("username")
        self.email = data.get("email")
        self.full_name = data.get("full_name")
        self.password = data.get("password")

    def validate(self):
        errors = {}
        
        # Username validation
        if not self.username:
            errors["username"] = "Username is required"
        else:
            self.username = str(self.username).strip()
            if len(self.username) < 3 or len(self.username) > 50:
                errors["username"] = "Username must be between 3 and 50 characters"
            elif not re.match(r"^[a-zA-Z0-9_-]+$", self.username):
                errors["username"] = "Username can only contain alphanumeric characters, underscores, and hyphens"

        # Email validation
        if not self.email:
            errors["email"] = "Email is required"
        else:
            self.email = str(self.email).strip().lower()
            if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", self.email):
                errors["email"] = "Invalid email format"
            elif len(self.email) > 120:
                errors["email"] = "Email must be less than 120 characters"

        # Password validation
        if not self.password:
            errors["password"] = "Password is required"
        else:
            if len(str(self.password)) < 6 or len(str(self.password)) > 128:
                errors["password"] = "Password must be between 6 and 128 characters long"

        if errors:
            raise ValidationError(errors)

class LoginRequest:
    """
    Validates user login payload.
    Accepts either:
    - username_or_email
    - username
    - email
    """

    def __init__(self, data: dict):
        self.username_or_email = (
            data.get("username_or_email")
            or data.get("username")
            or data.get("email")
        )

        self.password = data.get("password")

    def validate(self):
        errors = {}

        if not self.username_or_email:
            errors["username_or_email"] = "Username or email is required"

        if not self.password:
            errors["password"] = "Password is required"

        if errors:
            raise ValidationError(errors)

class UserResponse:
    """
    Serializes a database User object into a standard dictionary.
    Excludes hashed_password for security.
    """
    @staticmethod
    def serialize(user) -> dict:
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None
        }

class TokenResponse:
    """
    Serializes authentication success token responses.
    """
    @staticmethod
    def serialize(access_token: str, expires_in: int, user) -> dict:
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": UserResponse.serialize(user)
        }
