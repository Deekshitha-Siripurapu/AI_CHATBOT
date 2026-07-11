import logging
from flask import jsonify
from app.models.memory import Memory

logger = logging.getLogger("database")

def get_memories(user_id):
    """Retrieve all memory records for a user."""
    try:
        memories = Memory.get_user_memories(user_id, include_inactive=True)
        return jsonify([m.to_dict() for m in memories]), 200
    except Exception as e:
        logger.error(f"Error listing memories: {e}")
        return jsonify({"error": "Failed to load memory context"}), 500

def create_memory(user_id, data):
    """Insert a new memory record."""
    content = data.get("content", "").strip()
    key = data.get("key", "").strip() or None
    
    if not content:
        return jsonify({"error": "Memory content cannot be empty"}), 400
        
    try:
        memory = Memory(user_id=user_id, content=content, key=key)
        memory.save()
        return jsonify({
            "message": "Memory saved successfully",
            "memory": memory.to_dict()
        }), 201
    except Exception as e:
        logger.error(f"Error creating memory: {e}")
        return jsonify({"error": "Failed to save memory context"}), 500

def update_memory(memory_id, user_id, data):
    """Edit or toggle activity status of a memory record."""
    try:
        memory = Memory.get_by_id(memory_id)
        if not memory:
            return jsonify({"error": "Memory record not found"}), 404
            
        if str(memory.user_id) != str(user_id):
            return jsonify({"error": "Unauthorized"}), 403
            
        if "content" in data:
            memory.content = data["content"].strip()
        if "key" in data:
            memory.key = data["key"].strip().lower() or None
        if "is_active" in data:
            memory.is_active = bool(data["is_active"])
            
        memory.save()
        return jsonify({
            "message": "Memory updated successfully",
            "memory": memory.to_dict()
        }), 200
    except Exception as e:
        logger.error(f"Error updating memory: {e}")
        return jsonify({"error": "Failed to update memory"}), 500

def remove_memory(memory_id, user_id):
    """Delete a memory record permanently."""
    try:
        memory = Memory.get_by_id(memory_id)
        if not memory:
            return jsonify({"error": "Memory record not found"}), 404
            
        if str(memory.user_id) != str(user_id):
            return jsonify({"error": "Unauthorized"}), 403
            
        memory.delete()
        return jsonify({"message": "Memory record deleted successfully"}), 200
    except Exception as e:
        logger.error(f"Error deleting memory: {e}")
        return jsonify({"error": "Failed to delete memory record"}), 500
