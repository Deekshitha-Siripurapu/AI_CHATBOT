import logging
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ConfigurationError
from app.config import get_config

logger = logging.getLogger("database")

class Database:
    """Database client manager for MongoDB."""
    def __init__(self):
        self.client = None
        self._db = None

    def connect(self, app=None):
        """Initialize the client connection."""
        config = get_config()
        uri = config.MONGO_URI
        db_name = config.DB_NAME
        
        try:
            # Create a MongoClient with standard server selection timeouts
            self.client = MongoClient(
                uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000
            )
            # Access database to trigger validation
            self._db = self.client[db_name]
            
            # Force connection check
            self.client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB database: {db_name}")
            
            # Create indexing if needed
            self._create_indexes()
            
        except (ConnectionFailure, ConfigurationError) as e:
            logger.critical(f"MongoDB connection failed: {e}")
            self.client = None
            self._db = None
            config = get_config()
            if not config.DEBUG and not config.TESTING:
                raise e

    def get_db(self):
        """Retrieve database instance, connecting if needed."""
        if self._db is None:
            self.connect()
        if self._db is None:
            raise ConnectionFailure("Database client is not initialized. Please verify your MongoDB connection string in the .env file.")
        return self._db

    def _create_indexes(self):
        """Create database indexes for rapid queries and constraints."""
        try:
            db = self._db
            # Users indexes
            db.users.create_index("email", unique=True)
            db.users.create_index("username", unique=True)
            
            # Chats indexes
            db.chats.create_index("user_id")
            db.chats.create_index([("user_id", 1), ("is_archived", 1), ("is_pinned", -1)])
            
            # Messages indexes
            db.messages.create_index("chat_id")
            db.messages.create_index([("chat_id", 1), ("created_at", 1)])
            
            # Memory indexes
            db.memory.create_index("user_id")
            db.memory.create_index([("user_id", 1), ("key", 1)])
            
            logger.info("Database indexes verified and created.")
        except Exception as e:
            logger.error(f"Error creating database indexes: {e}")

# Global database manager instance
db_manager = Database()

def get_db():
    """Context helper to retrieve db instance."""
    return db_manager.get_db()
