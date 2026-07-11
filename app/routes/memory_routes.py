from flask import Blueprint, request, g
from app.controllers.memory_controller import (
    get_memories, create_memory, update_memory, remove_memory
)
from app.middleware.auth import login_required

memory_bp = Blueprint('memory', __name__, url_prefix='/api/memory')

@memory_bp.route('', methods=['GET'])
@login_required
def list_memories():
    """Retrieve list of user memory records."""
    return get_memories(g.user.id)

@memory_bp.route('', methods=['POST'])
@login_required
def add_memory():
    """Create a user memory fact."""
    data = request.get_json() or {}
    return create_memory(g.user.id, data)

@memory_bp.route('/<memory_id>', methods=['PUT'])
@login_required
def edit_memory(memory_id):
    """Modify details or toggle status of a memory fact."""
    data = request.get_json() or {}
    return update_memory(memory_id, g.user.id, data)

@memory_bp.route('/<memory_id>', methods=['DELETE'])
@login_required
def delete_memory(memory_id):
    """Permanently delete a memory record."""
    return remove_memory(memory_id, g.user.id)
