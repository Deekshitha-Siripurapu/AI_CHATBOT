from flask import Blueprint, request, g
from app.controllers.file_controller import handle_upload, get_file_content
from app.middleware.auth import login_required

file_bp = Blueprint('file', __name__, url_prefix='/api/file')

@file_bp.route('/upload', methods=['POST'])
@login_required
def upload_file_endpoint():
    """Upload a file, extract its text content, and store details."""
    if 'file' not in request.files:
        return {"error": "No file part in the request"}, 400
    file = request.files['file']
    return handle_upload(g.user.id, file)

@file_bp.route('/<file_id>', methods=['GET'])
@login_required
def file_detail_endpoint(file_id):
    """Retrieve full details and text content of a processed file."""
    return get_file_content(g.user.id, file_id)
