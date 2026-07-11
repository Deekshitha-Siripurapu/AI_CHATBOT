import os
import logging
from flask import jsonify, current_app
from werkzeug.utils import secure_filename
from bson import ObjectId
from datetime import datetime

from app.database.connection import get_db
from app.services.file_processor import process_file

logger = logging.getLogger("file_processor")

def handle_upload(user_id, file_obj):
    """
    Processes the uploaded file object, saves it, extracts text content,
    and returns database metadata.
    """
    if not file_obj or file_obj.filename == '':
        return jsonify({"error": "No file uploaded"}), 400

    filename = secure_filename(file_obj.filename)
    
    # Check if format is allowed
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        return jsonify({"error": f"File extension .{ext} is not allowed"}), 400

    # Ensure upload directory exists
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir, exist_ok=True)

    # Prevent file overrides by prepending unique prefix
    unique_filename = f"{user_id}_{int(datetime.utcnow().timestamp())}_{filename}"
    filepath = os.path.join(upload_dir, unique_filename)
    
    try:
        # Save file to disk
        file_obj.save(filepath)
        file_size = os.path.getsize(filepath)
        
        # Extract text content
        extracted_text = process_file(filepath, filename)
        
        # Save metadata record in MongoDB
        db = get_db()
        file_record = {
            "_id": ObjectId(),
            "user_id": ObjectId(user_id),
            "filename": filename,
            "unique_filename": unique_filename,
            "filepath": filepath,
            "mimetype": file_obj.mimetype or "application/octet-stream",
            "size": file_size,
            "extracted_text": extracted_text,
            "created_at": datetime.utcnow()
        }
        db.files.insert_one(file_record)
        
        logger.info(f"File uploaded and processed: {filename} ({file_size} bytes)")
        
        return jsonify({
            "message": "File processed successfully",
            "file": {
                "id": str(file_record["_id"]),
                "name": file_record["filename"],
                "mimetype": file_record["mimetype"],
                "size": file_record["size"],
                # Return snippet to UI for visual confirmation
                "snippet": extracted_text[:200] + ("..." if len(extracted_text) > 200 else "")
            }
        }), 201

    except Exception as e:
        logger.error(f"Error handling file upload: {e}", exc_info=True)
        # Cleanup file if saved but failed after
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass
        return jsonify({"error": "Failed to upload and process file"}), 500

def get_file_content(user_id, file_id):
    """Retrieve full file metadata and text content."""
    try:
        db = get_db()
        fid = ObjectId(file_id) if isinstance(file_id, str) else file_id
        file_doc = db.files.find_one({"_id": fid})
        
        if not file_doc:
            return jsonify({"error": "File not found"}), 404
            
        if str(file_doc["user_id"]) != str(user_id):
            return jsonify({"error": "Unauthorized"}), 403
            
        return jsonify({
            "id": str(file_doc["_id"]),
            "name": file_doc["filename"],
            "size": file_doc["size"],
            "mimetype": file_doc["mimetype"],
            "extracted_text": file_doc["extracted_text"]
        }), 200
    except Exception as e:
        logger.error(f"Error reading file content: {e}")
        return jsonify({"error": "Failed to read file context"}), 500
