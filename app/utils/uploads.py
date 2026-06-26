import os
import shutil
import uuid
from fastapi import UploadFile
from app.core.config import settings

def save_uploaded_file(upload_file: UploadFile) -> str:
    # Ensure directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    # Create unique name
    file_ext = os.path.splitext(upload_file.filename)[1] if upload_file.filename else ".jpg"
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
    
    # Write file content
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)
        
    # Return relative URL
    return f"/uploads/{unique_filename}"
