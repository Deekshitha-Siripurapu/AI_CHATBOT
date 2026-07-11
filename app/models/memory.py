from datetime import datetime
from bson import ObjectId
from app.database.connection import get_db

class Memory:
    """User facts and preferences memory representation."""
    def __init__(self, user_id, content, key=None, is_active=True, _id=None, created_at=None, updated_at=None):
        self.id = _id or ObjectId()
        self.user_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
        self.content = content.strip()
        self.key = key.strip().lower() if key else None
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    def to_dict(self):
        """Serializes memory item to dict."""
        return {
            "_id": self.id,
            "user_id": self.user_id,
            "content": self.content,
            "key": self.key,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @staticmethod
    def from_dict(data):
        """Deserializes memory item from dict."""
        if not data:
            return None
        return Memory(
            user_id=data.get("user_id"),
            content=data.get("content"),
            key=data.get("key"),
            is_active=data.get("is_active", True),
            _id=data.get("_id"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )

    @classmethod
    def get_user_memories(cls, user_id, include_inactive=False):
        """Get all active/inactive memories for a specific user."""
        db = get_db()
        uid = ObjectId(user_id) if isinstance(user_id, str) else user_id
        query = {"user_id": uid}
        if not include_inactive:
            query["is_active"] = True
        cursor = db.memory.find(query).sort("created_at", -1)
        return [cls.from_dict(doc) for doc in cursor]

    @classmethod
    def get_by_id(cls, memory_id):
        """Retrieve memory item by ObjectId or hex string id."""
        db = get_db()
        if isinstance(memory_id, str):
            try:
                memory_id = ObjectId(memory_id)
            except Exception:
                return None
        data = db.memory.find_one({"_id": memory_id})
        return cls.from_dict(data)

    def save(self):
        """Persist user memory item."""
        db = get_db()
        self.updated_at = datetime.utcnow()
        db.memory.replace_one(
            {"_id": self.id},
            self.to_dict(),
            upsert=True
        )
        return self

    def delete(self):
        """Remove memory item permanently."""
        db = get_db()
        db.memory.delete_one({"_id": self.id})
