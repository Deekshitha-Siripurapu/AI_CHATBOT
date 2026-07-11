from datetime import datetime
from bson import ObjectId
from app.database.connection import get_db

class Message:
    """Chat message content and metadata model."""
    def __init__(self, chat_id, role, content, token_count=0, cost=0.0, model_used=None, 
                 attachments=None, parent_message_id=None, _id=None, created_at=None):
        self.id = _id or ObjectId()
        self.chat_id = ObjectId(chat_id) if isinstance(chat_id, str) else chat_id
        self.role = role  # 'user' or 'assistant'
        self.content = content
        self.token_count = token_count
        self.cost = cost
        self.model_used = model_used
        self.attachments = attachments or []  # List of dicts: {'name': str, 'file_id': ObjectId, 'mimetype': str}
        self.parent_message_id = ObjectId(parent_message_id) if isinstance(parent_message_id, str) else parent_message_id
        self.created_at = created_at or datetime.utcnow()

    def to_dict(self):
        """Serializes message to dict."""
        return {
            "_id": self.id,
            "chat_id": self.chat_id,
            "role": self.role,
            "content": self.content,
            "token_count": self.token_count,
            "cost": self.cost,
            "model_used": self.model_used,
            "attachments": self.attachments,
            "parent_message_id": self.parent_message_id,
            "created_at": self.created_at
        }

    @staticmethod
    def from_dict(data):
        """Deserializes message from dict."""
        if not data:
            return None
        return Message(
            chat_id=data.get("chat_id"),
            role=data.get("role"),
            content=data.get("content"),
            token_count=data.get("token_count", 0),
            cost=data.get("cost", 0.0),
            model_used=data.get("model_used"),
            attachments=data.get("attachments"),
            parent_message_id=data.get("parent_message_id"),
            _id=data.get("_id"),
            created_at=data.get("created_at")
        )

    @classmethod
    def get_by_chat_id(cls, chat_id):
        """Retrieve all messages in a conversation sorted chronologically."""
        db = get_db()
        cid = ObjectId(chat_id) if isinstance(chat_id, str) else chat_id
        cursor = db.messages.find({"chat_id": cid}).sort("created_at", 1)
        return [cls.from_dict(doc) for doc in cursor]

    @classmethod
    def get_by_id(cls, message_id):
        """Retrieve a single message by its ObjectId."""
        db = get_db()
        mid = ObjectId(message_id) if isinstance(message_id, str) else message_id
        doc = db.messages.find_one({"_id": mid})
        return cls.from_dict(doc) if doc else None

    def save(self):
        """Save or update chat message."""
        db = get_db()
        db.messages.replace_one(
            {"_id": self.id},
            self.to_dict(),
            upsert=True
        )
        return self
