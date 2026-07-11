import os
from flask import Flask, jsonify
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from flask_compress import Compress
from dotenv import load_dotenv
from bson import ObjectId

from app.config import get_config
from app.utils.logger import setup_logger

# Load environment variables early
load_dotenv()

# Initialize extensions
compress = Compress()

class CustomJSONProvider(DefaultJSONProvider):
    def default(self, o):
        if isinstance(o, ObjectId):
            return str(o)
        return super().default(o)

def create_app():
    """Application factory for the Flask app."""
    # Resolve the template and static folders relative to this file
    template_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates'))
    static_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static'))
    
    app = Flask(__name__, 
                template_folder=template_dir, 
                static_folder=static_dir)
    
    # Configure custom JSON serialization for ObjectId
    app.json = CustomJSONProvider(app)
    
    # Load configuration
    config_obj = get_config()
    app.config.from_object(config_obj)
    
    # Set up application-wide logger
    setup_logger()
    
    # Initialize Database Connection
    from app.database.connection import db_manager
    db_manager.connect(app)
    
    # Enable CORS and Gzip compression
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    compress.init_app(app)
    
    # Register Blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.chat_routes import chat_bp
    from app.routes.memory_routes import memory_bp
    from app.routes.file_routes import file_bp
    from app.routes.settings_routes import settings_bp
    from app.routes.ui_routes import ui_bp
    
    app.register_blueprint(ui_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(memory_bp)
    app.register_blueprint(file_bp)
    app.register_blueprint(settings_bp)
    
    # Global Error Handlers
    from pymongo.errors import PyMongoError

    @app.errorhandler(PyMongoError)
    def handle_db_error(e):
        import logging
        logging.error(f"Database error occurred: {e}", exc_info=True)
        return jsonify({
            "error": "Database connection error. Please verify your MongoDB connection string in the .env file.",
            "code": 500
        }), 500

    @app.errorhandler(Exception)
    def handle_generic_exception(e):
        import logging
        logging.error(f"Unhandled server exception: {e}", exc_info=True)
        return jsonify({
            "error": "An internal server error occurred. Please check the logs.",
            "code": 500
        }), 500

    @app.errorhandler(404)
    def page_not_found(e):
        import logging
        logging.warning(f"404 error: Page not found - {e}")
        return jsonify({"error": "Resource not found", "code": 404}), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        import logging
        logging.error(f"500 error: Internal server error - {e}", exc_info=True)
        return jsonify({"error": "An internal server error occurred", "code": 500}), 500
        
    return app
