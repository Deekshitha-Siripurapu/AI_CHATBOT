from datetime import datetime
from bson import ObjectId
from app.database.connection import get_db

class Chat:
    """Chat session metadata model."""
    def __init__(self, user_id, title="New Chat", is_pinned=False, is_archived=False, 
                 system_prompt=None, model=None, _id=None, created_at=None, updated_at=None):
        self.id = _id or ObjectId()
        self.user_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
        self.title = title
        self.is_pinned = is_pinned
        self.is_archived = is_archived
        self.system_prompt = system_prompt
        self.model = model  # specific model for this chat, overrides global preferences if set
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    def to_dict(self):
        """Serializes chat to dict."""
        return {
            "_id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "is_pinned": self.is_pinned,
            "is_archived": self.is_archived,
            "system_prompt": self.system_prompt,
            "model": self.model,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @staticmethod
    def from_dict(data):
        """Deserializes chat from dict."""
        if not data:
            return None
        return Chat(
            user_id=data.get("user_id"),
            title=data.get("title", "New Chat"),
            is_pinned=data.get("is_pinned", False),
            is_archived=data.get("is_archived", False),
            system_prompt=data.get("system_prompt"),
            model=data.get("model"),
            _id=data.get("_id"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )

    @classmethod
    def get_by_id(cls, chat_id):
        """Retrieve a specific chat by ObjectId or hex string id."""
        db = get_db()
        if isinstance(chat_id, str):
            try:
                chat_id = ObjectId(chat_id)
            except Exception:
                return None
        data = db.chats.find_one({"_id": chat_id})
        return cls.from_dict(data)

    @classmethod
    def get_user_chats(cls, user_id, include_archived=False):
        """Retrieve all active chats for a user, sorted by pinned (desc) and updated_at (desc)."""
        db = get_db()
        uid = ObjectId(user_id) if isinstance(user_id, str) else user_id
        
        query = {"user_id": uid}
        if not include_archived:
            query["is_archived"] = False
            
        cursor = db.chats.find(query).sort([("is_pinned", -1), ("updated_at", -1)])
        return [cls.from_dict(doc) for doc in cursor]

    def save(self):
        """Persist or update chat session metadata."""
        db = get_db()
        self.updated_at = datetime.utcnow()
        db.chats.replace_one(
            {"_id": self.id},
            self.to_dict(),
            upsert=True
        )
        return self

    def delete(self):
        """Delete this chat and all of its associated messages."""
        db = get_db()
        # Delete messages in chat first
        db.messages.delete_many({"chat_id": self.id})
        # Delete chat itself
        db.chats.delete_one({"_id": self.id})

    def delete_messages(self):
        """Delete all messages for this chat without removing the chat."""
        db = get_db()
        db.messages.delete_many({"chat_id": self.id})
