import jwt
import datetime
import logging
from functools import wraps
from flask import request, jsonify, g, current_app, redirect, url_for
from app.models.user import User

logger = logging.getLogger("auth")

def generate_token(user_id):
    """Generate a JWT token for a user ID."""
    try:
        now = datetime.datetime.utcnow()
        payload = {
            "sub": str(user_id),
            "iat": now,
            "exp": now + current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
        }
        return jwt.encode(
            payload,
            current_app.config["JWT_SECRET_KEY"],
            algorithm="HS256"
        )
    except Exception as e:
        logger.error(f"Error generating token: {e}")
        return None

def verify_token(token):
    """Verify JWT token and return the user ID or None."""
    try:
        payload = jwt.decode(
            token,
            current_app.config["JWT_SECRET_KEY"],
            algorithms=["HS256"]
        )
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        logger.warning("JWT validation failed: Token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"JWT validation failed: Invalid token - {e}")
        return None

def get_current_user():
    """Retrieve logged-in user from token stored in cookie or Authorization header."""
    # Check if user already loaded in request context
    if hasattr(g, "user") and g.user is not None:
        return g.user
        
    token = None
    
    # 1. Check cookies first (convenient for UI renders)
    if "token" in request.cookies:
        token = request.cookies.get("token")
        
    # 2. Check Authorization header (standard for APIs)
    elif "Authorization" in request.headers:
        auth_header = request.headers.get("Authorization")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            
    if not token:
        g.user = None
        return None

    user_id = verify_token(token)
    if not user_id:
        g.user = None
        return None
        
    user = User.get_by_id(user_id)
    if not user or not user.active:
        g.user = None
        return None
        
    g.user = user
    return user

def login_required(f):
    """Decorator to enforce auth on API endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required", "code": 401}), 401
        return f(*args, **kwargs)
    return decorated

def ui_login_required(f):
    """Decorator to redirect users to login page if they are not authenticated."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return redirect(url_for("ui.login"))
        return f(*args, **kwargs)
    return decorated
