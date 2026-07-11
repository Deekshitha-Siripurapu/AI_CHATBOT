import os
import logging
from logging.handlers import RotatingFileHandler
from app.config import get_config

def setup_logger():
    """Sets up standard application-wide loggers."""
    config = get_config()
    
    # Create logs directory if it doesn't exist
    if not os.path.exists(config.LOG_DIR):
        os.makedirs(config.LOG_DIR, exist_ok=True)
        
    log_format = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s (%(threadName)s): %(message)s'
    )
    
    # Root Logger Config
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO if not config.DEBUG else logging.DEBUG)
    
    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_format)
    root_logger.addHandler(console_handler)
    
    # General App File Handler (max 10MB, keep 5 backups)
    app_log_path = os.path.join(config.LOG_DIR, "app.log")
    app_handler = RotatingFileHandler(app_log_path, maxBytes=10*1024*1024, backupCount=5)
    app_handler.setFormatter(log_format)
    app_handler.setLevel(logging.INFO)
    root_logger.addHandler(app_handler)
    
    # Error Log File Handler (max 10MB, keep 5 backups)
    error_log_path = os.path.join(config.LOG_DIR, "error.log")
    error_handler = RotatingFileHandler(error_log_path, maxBytes=10*1024*1024, backupCount=5)
    error_handler.setFormatter(log_format)
    error_handler.setLevel(logging.ERROR)
    root_logger.addHandler(error_handler)
    
    # Setup specific loggers for sub-modules
    loggers = ["auth", "database", "openrouter", "file_processor", "performance"]
    for logger_name in loggers:
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.DEBUG if config.DEBUG else logging.INFO)
        logger.propagate = True  # Propagate to root handlers
        
        # Specific file handler for granularity
        specific_log_path = os.path.join(config.LOG_DIR, f"{logger_name}.log")
        specific_handler = RotatingFileHandler(specific_log_path, maxBytes=5*1024*1024, backupCount=3)
        specific_handler.setFormatter(log_format)
        logger.addHandler(specific_handler)

    logging.info("Logging successfully configured.")
