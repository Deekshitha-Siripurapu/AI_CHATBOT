from flask import Blueprint, request, jsonify, g
from app.controllers.auth_controller import register_user, authenticate_user, terminate_session
from app.controllers.auth_controller import verify_email, resend_verification
from app.middleware.auth import login_required, get_current_user
from app.models.settings import Settings

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/signup', methods=['POST'])
def signup():
    """Register a new account."""
    data = request.get_json() or {}
    return register_user(data)

@auth_bp.route('/login', methods=['POST'])
def login():
    """Log in and set cookie token."""
    data = request.get_json() or {}
    return authenticate_user(data)

@auth_bp.route('/logout', methods=['POST', 'GET'])
def logout():
    """Clear authorization cookie token."""
    return terminate_session()


@auth_bp.route('/verify-email', methods=['GET'])
def verify_email_route():
    """Endpoint visited from verification email link."""
    token = request.args.get('token')
    return verify_email(token)


@auth_bp.route('/resend-verification', methods=['POST'])
def resend_verification_route():
    data = request.get_json() or {}
    email = data.get('email')
    return resend_verification(email)

@auth_bp.route('/me', methods=['GET'])
@login_required
def me():
    """Retrieve logged-in user profile and settings."""
    user = g.user
    settings = Settings.get_by_user_id(user.id)
    return jsonify({
        "user": {
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "created_at": user.created_at.isoformat()
        },
        "settings": settings.to_dict()
    })
