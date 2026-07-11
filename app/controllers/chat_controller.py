import logging
from flask import jsonify, Response, stream_with_context
from bson import ObjectId
from app.models.chat import Chat
from app.models.message import Message
from app.models.memory import Memory
from app.database.connection import get_db
import re
from app.services.openrouter import stream_chat, get_openai_client

logger = logging.getLogger("database")

def create_chat(user_id, title="New Chat"):
    """Create a new empty chat thread."""
    try:
        chat = Chat(user_id=user_id, title=title)
        chat.save()
        return jsonify({
            "message": "Chat created successfully",
            "chat": chat.to_dict()
        }), 201
    except Exception as e:
        logger.error(f"Error creating chat: {e}")
        return jsonify({"error": "Failed to create chat"}), 500

def list_chats(user_id, include_archived=False):
    """List all chats for a specific user."""
    try:
        chats = Chat.get_user_chats(user_id, include_archived=include_archived)
        return jsonify([c.to_dict() for c in chats]), 200
    except Exception as e:
        logger.error(f"Error listing chats: {e}")
        return jsonify({"error": "Failed to retrieve chats"}), 500

def get_chat_history(chat_id, user_id):
    """Retrieve all messages belonging to a chat."""
    try:
        chat = Chat.get_by_id(chat_id)
        if not chat:
            return jsonify({"error": "Chat session not found"}), 404
            
        # Verify ownership
        if str(chat.user_id) != str(user_id):
            return jsonify({"error": "Unauthorized to access this chat"}), 403
            
        messages = Message.get_by_chat_id(chat_id)
        return jsonify({
            "chat": chat.to_dict(),
            "messages": [m.to_dict() for m in messages]
        }), 200
    except Exception as e:
        logger.error(f"Error retrieving chat history: {e}")
        return jsonify({"error": "Failed to load chat history"}), 500

def update_chat(chat_id, user_id, data):
    """Update metadata (title, pinned, archived, settings) for a chat."""
    try:
        chat = Chat.get_by_id(chat_id)
        if not chat:
            return jsonify({"error": "Chat session not found"}), 404
            
        if str(chat.user_id) != str(user_id):
            return jsonify({"error": "Unauthorized"}), 403

        # Update valid fields
        if "title" in data:
            chat.title = data["title"].strip() or "Untitled Chat"
        if "is_pinned" in data:
            chat.is_pinned = bool(data["is_pinned"])
        if "is_archived" in data:
            chat.is_archived = bool(data["is_archived"])
        if "model" in data:
            chat.model = data["model"]
        if "system_prompt" in data:
            chat.system_prompt = data["system_prompt"]

        chat.save()
        return jsonify({
            "message": "Chat updated successfully",
            "chat": chat.to_dict()
        }), 200
    except Exception as e:
        logger.error(f"Error updating chat: {e}")
        return jsonify({"error": "Failed to update chat"}), 500

def remove_chat(chat_id, user_id):
    """Delete a chat and its messages."""
    try:
        chat = Chat.get_by_id(chat_id)
        if not chat:
            return jsonify({"error": "Chat session not found"}), 404
            
        if str(chat.user_id) != str(user_id):
            return jsonify({"error": "Unauthorized"}), 403

        chat.delete()
        return jsonify({"message": "Chat and messages deleted successfully"}), 200
    except Exception as e:
        logger.error(f"Error deleting chat: {e}")
        return jsonify({"error": "Failed to delete chat"}), 500


def clear_chat_messages(chat_id, user_id):
    """Remove all messages within a chat while keeping the chat session."""
    try:
        chat = Chat.get_by_id(chat_id)
        if not chat:
            return jsonify({"error": "Chat session not found"}), 404
            
        if str(chat.user_id) != str(user_id):
            return jsonify({"error": "Unauthorized"}), 403

        chat.delete_messages()
        return jsonify({"message": "Chat history cleared successfully"}), 200
    except Exception as e:
        logger.error(f"Error clearing chat messages: {e}")
        return jsonify({"error": "Failed to clear chat history"}), 500


def migrate_chat_titles_for_user(user_id):
    """One-time utility: populate chat titles from first message snippet for chats
    that currently have the default title or a generic 'Conversation Hub' title."""
    try:
        chats = Chat.get_user_chats(user_id, include_archived=True)
        updated = 0
        for chat in chats:
            if not chat.title or chat.title.strip().lower() == 'conversation hub' or chat.title.strip().lower() == 'new chat':
                # get first user message for this chat
                msgs = Message.get_by_chat_id(chat.id)
                first_user_msg = None
                for m in msgs:
                    if m.role == 'user' and m.content and m.content.strip():
                        first_user_msg = m.content.strip()
                        break
                if first_user_msg:
                    # create a short title from first message
                    snippet = first_user_msg.replace('\n', ' ').strip()
                    snippet = (snippet[:45] + '...') if len(snippet) > 45 else snippet
                    chat.title = snippet
                    chat.save()
                    updated += 1
        return jsonify({"message": "Migration completed", "updated": updated}), 200
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return jsonify({"error": "Migration failed"}), 500

def post_message(chat_id, user_id, data):
    """Add user message and return token-by-token streaming connection."""
    content = data.get("message", "").strip()
    model_name = data.get("model")
    attachments = data.get("attachments", [])
    
    if not content and not attachments:
        return jsonify({"error": "Message content is required"}), 400
    
    if not content and attachments:
        content = "Please analyze the attached file(s) and explain what they contain."

    chat = Chat.get_by_id(chat_id)
    if not chat:
        return jsonify({"error": "Chat session not found"}), 404
        
    if str(chat.user_id) != str(user_id):
        return jsonify({"error": "Unauthorized"}), 403

    try:
        attachments = data.get("attachments", [])
        # Determine if this is the very first message in the chat
        existing_messages = Message.get_by_chat_id(chat_id)
        first_message_check = len(existing_messages) == 0

        # Create and save user message
        user_message = Message(
            chat_id=chat_id,
            role="user",
            content=content,
            attachments=attachments
        )
        user_message.save()

        # Auto-detect simple profile facts (e.g., user's name) and store as Memory
        try:
            # Look for patterns like "my name is <name>", "i am <name>", "call me <name>", "I'm <name>"
            name_pattern = re.compile(r"\b(?:my name is|i am|i'm|im|call me)\s+([A-Za-z][A-Za-z\- '\"]{0,80})", re.I)
            m = name_pattern.search(content)
            if m:
                detected_name = m.group(1).strip().strip(' .,!?\"')
                if detected_name:
                    db = get_db()
                    existing = db.memory.find_one({"user_id": ObjectId(user_id), "key": "name"})
                    if existing:
                        mem = Memory.from_dict(existing)
                        mem.content = f"Name: {detected_name}"
                        mem.updated_at = None
                        mem.save()
                    else:
                        mem = Memory(user_id=user_id, content=f"Name: {detected_name}", key="name")
                        mem.save()
        except Exception as mem_e:
            logger.debug(f"Memory extraction failed: {mem_e}")

        # Create assistant placeholder to preserve conversation state during streaming
        assistant_message = Message(
            chat_id=chat_id,
            role="assistant",
            content="[AI response is being generated...]",
            model_used=model_name,
            token_count=0,
            cost=0.0
        )
        assistant_message.save()

        # Trigger title generation in backend if this was the first message and title is default
        if first_message_check and chat.title in ["New Chat", "Conversation Hub"]:
            try:
                generate_and_save_summary(chat, content)
            except Exception as se:
                logger.error(f"Title summary generation failed: {se}")

        # Stream response and update the assistant placeholder on completion or failure
        return Response(
            stream_with_context(stream_chat(chat_id, user_id, user_message.id, assistant_message.id, model_name)),
            mimetype="text/event-stream"
        )
    except Exception as e:
        logger.error(f"Error posting chat message: {e}", exc_info=True)
        return jsonify({"error": "Failed to process chat message"}), 500

def generate_and_save_summary(chat, content):
    """Generate a brief 3-5 word summary of the first prompt synchronously."""
    client = get_openai_client()
    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a summarizing utility. Create a concise, 3 to 4 word title representing the topic of the user's prompt. Do not use quotes, punctuation, or explanations. Respond with just the title words."},
                {"role": "user", "content": content}
            ],
            max_tokens=10,
            temperature=0.3
        )
        summary = response.choices[0].message.content.strip()
        if summary:
            # Clean up any trailing dots or quotes
            summary = summary.replace('"', '').replace("'", "").strip(". ")
            chat.title = summary
            chat.save()
    except Exception as e:
        logger.error(f"Synchronous title summarization failed: {e}")
