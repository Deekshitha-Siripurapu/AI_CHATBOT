import logging
from flask import jsonify
from app.models.settings import Settings
from app.models.user import User
from app.models.chat import Chat
from app.database.connection import get_db
from app.services.openrouter import SUPPORTED_MODELS

logger = logging.getLogger("database")

def get_settings(user_id):
    """Retrieve user settings, initializing default values if missing."""
    try:
        settings = Settings.get_by_user_id(user_id)
        return jsonify(settings.to_dict()), 200
    except Exception as e:
        logger.error(f"Error retrieving settings: {e}")
        return jsonify({"error": "Failed to load settings"}), 500

def update_settings(user_id, data):
    """Update user settings properties."""
    try:
        settings = Settings.get_by_user_id(user_id)
        if not settings:
            return jsonify({"error": "Settings not found"}), 404

        # Update attributes
        if "theme" in data:
            settings.theme = data["theme"]
        if "language" in data:
            settings.language = data["language"]
        if "preferred_model" in data:
            settings.preferred_model = data["preferred_model"]
        if "temperature" in data:
            try:
                settings.temperature = float(data["temperature"])
            except ValueError:
                pass
        if "voice_name" in data:
            settings.voice_name = data["voice_name"]
        if "voice_speed" in data:
            try:
                settings.voice_speed = float(data["voice_speed"])
            except ValueError:
                pass
        if "memory_enabled" in data:
            settings.memory_enabled = bool(data["memory_enabled"])

        settings.save()
        return jsonify({
            "message": "Settings updated successfully",
            "settings": settings.to_dict()
        }), 200
    except Exception as e:
        logger.error(f"Error updating settings: {e}")
        return jsonify({"error": "Failed to update settings"}), 500

def get_models_list():
    """Returns available models configuration."""
    return jsonify(SUPPORTED_MODELS), 200

def delete_user_account(user_id):
    """Permanently delete user account and all connected records."""
    try:
        db = get_db()
        user = User.get_by_id(user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404
            
        # 1. Delete all user chats (and cascading messages)
        user_chats = Chat.get_user_chats(user_id, include_archived=True)
        for chat in user_chats:
            chat.delete()
            
        # 2. Delete User Settings
        db.settings.delete_many({"user_id": user_id})
        
        # 3. Delete User Memories
        db.memory.delete_many({"user_id": user_id})
        
        # 4. Delete User Account
        db.users.delete_one({"_id": user_id})
        
        logger.info(f"User account '{user.username}' (ID: {user_id}) has been permanently deleted.")
        return jsonify({"message": "Account and all connected data deleted successfully"}), 200
    except Exception as e:
        logger.error(f"Error deleting account: {e}")
        return jsonify({"error": "Failed to delete account"}), 500
