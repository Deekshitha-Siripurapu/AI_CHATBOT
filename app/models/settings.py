from datetime import datetime
from bson import ObjectId
from app.database.connection import get_db

class Settings:
    """User preferences configuration model."""
    def __init__(self, user_id, theme="dark", language="en", preferred_model="openai/gpt-4o-mini", 
                 temperature=0.7, voice_name="default", voice_speed=1.0, memory_enabled=True, 
                 _id=None, updated_at=None):
        self.id = _id or ObjectId()
        self.user_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
        self.theme = theme
        self.language = language
        self.preferred_model = preferred_model
        self.temperature = temperature
        self.voice_name = voice_name
        self.voice_speed = voice_speed
        self.memory_enabled = memory_enabled
        self.updated_at = updated_at or datetime.utcnow()

    def to_dict(self):
        """Serializes preferences to dict."""
        return {
            "_id": self.id,
            "user_id": self.user_id,
            "theme": self.theme,
            "language": self.language,
            "preferred_model": self.preferred_model,
            "temperature": self.temperature,
            "voice_name": self.voice_name,
            "voice_speed": self.voice_speed,
            "memory_enabled": self.memory_enabled,
            "updated_at": self.updated_at
        }

    @staticmethod
    def from_dict(data):
        """Deserializes settings from dict."""
        if not data:
            return None
        return Settings(
            user_id=data.get("user_id"),
            theme=data.get("theme", "dark"),
            language=data.get("language", "en"),
            preferred_model=data.get("preferred_model", "openai/gpt-4o-mini"),
            temperature=data.get("temperature", 0.7),
            voice_name=data.get("voice_name", "default"),
            voice_speed=data.get("voice_speed", 1.0),
            memory_enabled=data.get("memory_enabled", True),
            _id=data.get("_id"),
            updated_at=data.get("updated_at")
        )

    @classmethod
    def get_by_user_id(cls, user_id):
        """Get or initialize default settings for a specific user."""
        db = get_db()
        if isinstance(user_id, str):
            try:
                user_id = ObjectId(user_id)
            except Exception:
                return None
        data = db.settings.find_one({"user_id": user_id})
        if not data:
            # Create default settings
            default_settings = Settings(user_id=user_id)
            default_settings.save()
            return default_settings
        return cls.from_dict(data)

    def save(self):
        """Persist user preferences state."""
        db = get_db()
        self.updated_at = datetime.utcnow()
        db.settings.replace_one(
            {"_id": self.id},
            self.to_dict(),
            upsert=True
        )
        return self
