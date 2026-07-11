from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from app.database.connection import get_db

class User:
    """User representation and management in MongoDB."""
    def __init__(self, email, username, password_hash=None, _id=None, created_at=None, active=True, email_verified=False):
        self.id = _id or ObjectId()
        self.email = (email or "").lower().strip()
        self.username = (username or "").strip().lower()
        self.password_hash = password_hash
        self.created_at = created_at or datetime.utcnow()
        self.active = active
        self.email_verified = email_verified

    def set_password(self, password):
        """Hashes the password and sets password_hash."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verifies input password against hashed password."""
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Serializes user instance to dict."""
        return {
            "_id": self.id,
            "email": self.email,
            "username": self.username,
            "password_hash": self.password_hash,
            "created_at": self.created_at,
            "active": self.active,
            "email_verified": self.email_verified
        }

    @staticmethod
    def from_dict(data):
        """Deserializes user from dict."""
        if not data:
            return None
        return User(
            email=data.get("email"),
            username=data.get("username"),
            password_hash=data.get("password_hash"),
            _id=data.get("_id"),
            created_at=data.get("created_at"),
            active=data.get("active", True),
            email_verified=data.get("email_verified", False)
        )

    @classmethod
    def get_by_email(cls, email):
        """Finds a user in DB by email."""
        db = get_db()
        data = db.users.find_one({"email": (email or "").lower().strip()})
        return cls.from_dict(data)

    @classmethod
    def get_by_username(cls, username):
        """Finds a user in DB by username."""
        db = get_db()
        normalized = (username or "").strip().lower()
        data = db.users.find_one({"username": normalized})
        return cls.from_dict(data)

    @classmethod
    def get_by_id(cls, user_id):
        """Finds a user in DB by ObjectId or hex string id."""
        db = get_db()
        if isinstance(user_id, str):
            try:
                user_id = ObjectId(user_id)
            except Exception:
                return None
        data = db.users.find_one({"_id": user_id})
        return cls.from_dict(data)

    def save(self):
        """Saves or updates user state in database."""
        db = get_db()
        db.users.replace_one(
            {"_id": self.id},
            self.to_dict(),
            upsert=True
        )
        return self
