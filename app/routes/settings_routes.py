from flask import Blueprint, request, g, make_response
from app.controllers.settings_controller import (
    get_settings, update_settings, get_models_list, delete_user_account
)
from app.middleware.auth import login_required

settings_bp = Blueprint('settings', __name__, url_prefix='/api/settings')

@settings_bp.route('', methods=['GET'])
@login_required
def get_user_settings():
    """Retrieve logged in user settings."""
    return get_settings(g.user.id)

@settings_bp.route('', methods=['PUT'])
@login_required
def update_user_settings():
    """Modify logged in user settings."""
    data = request.get_json() or {}
    return update_settings(g.user.id, data)

@settings_bp.route('/models', methods=['GET'])
def get_models():
    """Retrieve list of supported AI models."""
    return get_models_list()

@settings_bp.route('/account', methods=['DELETE'])
@login_required
def delete_account():
    """Permanently delete user account and clear session cookie."""
    response = delete_user_account(g.user.id)
    # The response is a Flask Response tuple or object. Let's handle both.
    if isinstance(response, tuple):
        resp_obj, status_code = response
        if status_code == 200:
            resp_obj.set_cookie("token", "", expires=0, path="/")
        return resp_obj, status_code
        
    if response.status_code == 200:
        response.set_cookie("token", "", expires=0, path="/")
    return response
