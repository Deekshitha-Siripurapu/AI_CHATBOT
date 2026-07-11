from datetime import datetime, timedelta
from uuid import uuid4
from bson import ObjectId
from app.database.connection import get_db
from app.config import get_config

class EmailVerification:
    """Model to manage email verification tokens."""
    def __init__(self, user_id, token, expires_at, _id=None):
        self.id = _id or ObjectId()
        self.user_id = ObjectId(user_id) if not isinstance(user_id, ObjectId) else user_id
        self.token = token
        self.expires_at = expires_at

    @classmethod
    def create_for_user(cls, user_id):
        db = get_db()
        cfg = get_config()
        hours = getattr(cfg, "EMAIL_VERIFICATION_EXPIRY_HOURS", 24)
        token = uuid4().hex
        expires = datetime.utcnow() + timedelta(hours=hours)
        ev = {
            "user_id": ObjectId(user_id),
            "token": token,
            "expires_at": expires
        }
        db.email_verifications.replace_one({"user_id": ObjectId(user_id)}, ev, upsert=True)
        return token

    @classmethod
    def get_by_token(cls, token):
        db = get_db()
        data = db.email_verifications.find_one({"token": token})
        if not data:
            return None
        return cls(user_id=data.get("user_id"), token=data.get("token"), expires_at=data.get("expires_at"), _id=data.get("_id"))

    @classmethod
    def delete_for_user(cls, user_id):
        db = get_db()
        db.email_verifications.delete_many({"user_id": ObjectId(user_id)})

    @classmethod
    def delete_by_token(cls, token):
        db = get_db()
        db.email_verifications.delete_many({"token": token})

    def is_expired(self):
        return datetime.utcnow() > self.expires_at
