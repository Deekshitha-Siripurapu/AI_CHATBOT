from flask import Blueprint, request, g, jsonify
from app.controllers.chat_controller import (
    create_chat,
    list_chats,
    get_chat_history,
    update_chat,
    remove_chat,
    clear_chat_messages,
    post_message
)
from app.controllers.chat_controller import migrate_chat_titles_for_user
from app.middleware.auth import login_required

chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

@chat_bp.route('/list', methods=['GET'])
@login_required
def list_user_chats():
    """Retrieve list of user chats."""
    include_archived = request.args.get('include_archived', 'false').lower() == 'true'
    return list_chats(g.user.id, include_archived=include_archived)

@chat_bp.route('/new', methods=['POST'])
@login_required
def new_chat():
    """Create a new chat thread."""
    data = request.get_json() or {}
    title = data.get('title', 'New Chat')
    return create_chat(g.user.id, title)

@chat_bp.route('/<chat_id>', methods=['GET'])
@login_required
def chat_detail(chat_id):
    """Get chat history and session details."""
    return get_chat_history(chat_id, g.user.id)

@chat_bp.route('/<chat_id>', methods=['PUT'])
@login_required
def chat_update(chat_id):
    """Update metadata for a chat session (pinned, archived, model)."""
    data = request.get_json() or {}
    return update_chat(chat_id, g.user.id, data)

@chat_bp.route('/<chat_id>', methods=['DELETE'])
@login_required
def chat_delete(chat_id):
    """Delete a chat session and cascade delete all its messages."""
    return remove_chat(chat_id, g.user.id)

@chat_bp.route('/<chat_id>/messages', methods=['DELETE'])
@login_required
def chat_clear_messages(chat_id):
    """Clear all messages for a chat without deleting the chat."""
    return clear_chat_messages(chat_id, g.user.id)

@chat_bp.route('/<chat_id>/message', methods=['POST'])
@login_required
def chat_message(chat_id):
    """Send a user message, trigger title generation and stream response."""
    data = request.get_json() or {}
    return post_message(chat_id, g.user.id, data)

@chat_bp.route('/migrate-titles', methods=['POST'])
@login_required
def migrate_titles():
    """Run migration to populate chat titles for current user."""
    return migrate_chat_titles_for_user(g.user.id)
