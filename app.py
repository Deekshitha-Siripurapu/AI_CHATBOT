from app import create_app
import os

# Create the application instance
app = create_app()

if __name__ == "__main__":
    # Host and port configuration
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", 5000))
    app.run(host=host, port=port, debug=app.config.get("DEBUG", True))