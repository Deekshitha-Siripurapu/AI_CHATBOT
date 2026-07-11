import logging
import re
from flask import jsonify, make_response
from app.models.user import User
from app.models.settings import Settings
from app.middleware.auth import generate_token
from flask import request

logger = logging.getLogger("auth")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def register_user(data):
    """Business logic to register a new user."""
    email = data.get("email", "").strip().lower()
    username = data.get("username", "").strip().lower()
    password = data.get("password", "")

    if not email or not username or not password:
        return jsonify({"error": "Email, username, and password are required"}), 400

    if not EMAIL_REGEX.match(email):
        return jsonify({"error": "A valid email address is required"}), 400

    # Email format validation only; allow personal and custom domains without DNS MX checks
    
    # Check for existing email or username
    if User.get_by_email(email):
        return jsonify({"error": "Email already registered"}), 400
    if User.get_by_username(username):
        return jsonify({"error": "Username already taken"}), 400

    try:
        user = User(email=email, username=username)
        user.set_password(password)
        # Mark the account as verified immediately per user preference
        user.email_verified = True
        user.save()

        # Initialize default user preferences
        Settings.get_by_user_id(user.id)

        # Auto-login: generate access token and set cookie
        token = generate_token(user.id)
        response = make_response(jsonify({
            "message": "User registered and authenticated successfully",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username
            }
        }), 201)
        response.set_cookie("token", token, httponly=True, secure=False, path="/")
        logger.info(f"User '{username}' registered and auto-verified.")
        return response

    except Exception as e:
        logger.error(f"Error during registration: {e}", exc_info=True)
        return jsonify({"error": "Registration failed"}), 500

def authenticate_user(data):
    """Business logic to authenticate an existing user."""
    username_or_email = data.get("identity", "").strip()
    password = data.get("password", "")

    if not username_or_email or not password:
        return jsonify({"error": "Username/Email and password are required"}), 400

    normalized_identity = username_or_email.lower()

    # Try lookup by email first, then username
    user = None
    if "@" in username_or_email:
        user = User.get_by_email(normalized_identity)
    
    if not user:
        user = User.get_by_username(normalized_identity)

    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    if not user.active:
        return jsonify({"error": "User account is suspended"}), 403

    if not getattr(user, 'email_verified', False):
        return jsonify({"error": "Email address not verified. Please verify your email before logging in."}), 403

    try:
        token = generate_token(user.id)
        
        response = make_response(jsonify({
            "message": "Authenticated successfully",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username
            }
        }), 200)
        
        response.set_cookie("token", token, httponly=True, secure=False, path="/")
        logger.info(f"User '{user.username}' authenticated successfully.")
        return response
    except Exception as e:
        logger.error(f"Error during authentication: {e}", exc_info=True)
        return jsonify({"error": "Login failed"}), 500

def terminate_session():
    """Clear cookies to log user out."""
    response = make_response(jsonify({"message": "Logged out successfully"}), 200)
    response.set_cookie("token", "", expires=0, path="/")
    return response


def verify_email(token):
    """Verify a user's email using a token from an email link."""
    if not token:
        return jsonify({"error": "Verification token is required"}), 400

    ev = EmailVerification.get_by_token(token)
    if not ev:
        return jsonify({"error": "Invalid or expired verification token"}), 400

    if ev.is_expired():
        EmailVerification.delete_by_token(token)
        return jsonify({"error": "Verification token expired"}), 400

    user = User.get_by_id(ev.user_id)
    if not user:
        EmailVerification.delete_by_token(token)
        return jsonify({"error": "User not found for token"}), 400

    user.email_verified = True
    user.save()
    EmailVerification.delete_for_user(user.id)

    # Auto-login after verification: generate token and set cookie
    try:
        jwt = generate_token(user.id)
        response = make_response(jsonify({"message": "Email verified successfully", "user": {"id": str(user.id), "email": user.email, "username": user.username}}), 200)
        response.set_cookie("token", jwt, httponly=True, secure=False, path="/")
        return response
    except Exception as e:
        logger.error(f"Error while setting login cookie after verification: {e}")
        return jsonify({"message": "Email verified successfully. Please log in."}), 200


def resend_verification(email):
    """Resend verification email to a given address if the user exists and is not verified."""
    if not email:
        return jsonify({"error": "Email is required"}), 400

    user = User.get_by_email(email)
    if not user:
        return jsonify({"error": "No account found with that email"}), 404

    if getattr(user, 'email_verified', False):
        return jsonify({"message": "Email already verified"}), 200

    token = EmailVerification.create_for_user(user.id)
    host = request.host_url.rstrip("/")
    verify_url = f"{host}/api/auth/verify-email?token={token}"
    send_verification_email(user.email, user.username, verify_url)
    return jsonify({"message": "Verification email resent"}), 200
