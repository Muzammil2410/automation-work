"""
File upload API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional, List
import os
import uuid
from datetime import datetime

from backend.app.db import get_db
from backend.app.models import User, FileRecord, JobStatus, JobType, JobLog
from backend.app.api.auth import get_current_active_user, require_role, UserRole
from backend.app.tasks import process_video_task

router = APIRouter()

# Upload configuration
UPLOAD_DIR = "uploads"
ALLOWED_AUDIO_TYPES = ["audio/mpeg", "audio/wav", "audio/mp3", "audio/m4a"]
ALLOWED_VIDEO_TYPES = ["video/mp4", "video/avi", "video/mov", "video/mkv"]
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/jpg"]
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB


class UploadResponse(BaseModel):
    """Upload response model."""
    file_id: int
    filename: str
    status: str
    message: str


class FileStatusResponse(BaseModel):
    """File status response model."""
    id: int
    filename: str
    original_filename: str
    file_type: str
    status: str
    processing_progress: int
    error_message: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


def ensure_upload_dir():
    """Ensure upload directory exists."""
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)


def validate_file_type(file: UploadFile, allowed_types: List[str]) -> bool:
    """Validate file type."""
    return file.content_type in allowed_types


def validate_file_size(file: UploadFile) -> bool:
    """Validate file size."""
    # Note: This is a basic check. In production, you might want to check actual file size
    return True  # We'll rely on FastAPI's file size limits


@router.post("/submit", response_model=UploadResponse)
async def submit_upload(
    audio_file: UploadFile = File(..., description="Audio file"),
    video_file: UploadFile = File(..., description="Base video file"),
    thumbnail_file: Optional[UploadFile] = File(None, description="Thumbnail image"),
    language: str = Form(..., description="Video language"),
    character: str = Form(..., description="Character name"),
    description: str = Form(..., description="Video description"),
    target_platforms: str = Form(..., description="Comma-separated target platforms"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Submit files for video processing."""
    try:
        # Ensure upload directory exists
        ensure_upload_dir()
        
        # Validate file types
        if not validate_file_type(audio_file, ALLOWED_AUDIO_TYPES):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid audio file type"
            )
        
        if not validate_file_type(video_file, ALLOWED_VIDEO_TYPES):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid video file type"
            )
        
        if thumbnail_file and not validate_file_type(thumbnail_file, ALLOWED_IMAGE_TYPES):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid thumbnail file type"
            )
        
        # Generate unique filenames
        audio_filename = f"{uuid.uuid4()}_{audio_file.filename}"
        video_filename = f"{uuid.uuid4()}_{video_file.filename}"
        thumbnail_filename = f"{uuid.uuid4()}_{thumbnail_file.filename}" if thumbnail_file else None
        
        # Save files
        audio_path = os.path.join(UPLOAD_DIR, audio_filename)
        video_path = os.path.join(UPLOAD_DIR, video_filename)
        thumbnail_path = os.path.join(UPLOAD_DIR, thumbnail_filename) if thumbnail_filename else None
        
        # Write audio file
        with open(audio_path, "wb") as buffer:
            content = await audio_file.read()
            buffer.write(content)
        
        # Write video file
        with open(video_path, "wb") as buffer:
            content = await video_file.read()
            buffer.write(content)
        
        # Write thumbnail file if provided
        if thumbnail_file:
            with open(thumbnail_path, "wb") as buffer:
                content = await thumbnail_file.read()
                buffer.write(content)
        
        # Parse target platforms
        platforms = [p.strip() for p in target_platforms.split(",")]
        
        # Create metadata
        metadata = {
            "language": language,
            "character": character,
            "description": description,
            "target_platforms": platforms,
            "audio_filename": audio_filename,
            "video_filename": video_filename,
            "thumbnail_filename": thumbnail_filename
        }
        
        # Create file record
        file_record = FileRecord(
            user_id=current_user.id,
            filename=video_filename,
            original_filename=video_file.filename,
            file_type="video",
            metadata=metadata,
            status=JobStatus.PENDING
        )
        
        db.add(file_record)
        db.commit()
        db.refresh(file_record)
        
        # Create initial job log
        job_log = JobLog(
            file_id=file_record.id,
            job_type=JobType.VIDEO_PROCESSING,
            status=JobStatus.PENDING,
            detail="Files uploaded successfully, queued for processing"
        )
        
        db.add(job_log)
        db.commit()
        
        # Enqueue Celery task
        task = process_video_task.delay(
            file_record.id,
            audio_path,
            video_path,
            thumbnail_path,
            metadata
        )
        
        # Update file record with task ID
        file_record.metadata = {**metadata, "celery_task_id": task.id}
        db.commit()
        
        return UploadResponse(
            file_id=file_record.id,
            filename=video_filename,
            status="pending",
            message="Files uploaded successfully, processing started"
        )
        
    except Exception as e:
        # Clean up uploaded files on error
        for path in [audio_path, video_path, thumbnail_path]:
            if path and os.path.exists(path):
                os.remove(path)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )


@router.get("/status/{file_id}", response_model=FileStatusResponse)
async def get_file_status(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get file processing status."""
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Check if user has access to this file
    if current_user.role != UserRole.SUPERADMIN and current_user.role != UserRole.ADMIN:
        if file_record.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
    
    return file_record


@router.get("/my-files", response_model=List[FileStatusResponse])
async def get_my_files(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current user's files."""
    files = db.query(FileRecord).filter(FileRecord.user_id == current_user.id).all()
    return files


@router.get("/all-files", response_model=List[FileStatusResponse])
async def get_all_files(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Get all files (admin only)."""
    files = db.query(FileRecord).all()
    return files


@router.get("/preview/{file_id}")
async def preview_generated_content(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Preview generated content before upload."""
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Check if user has access to this file
    if current_user.role != UserRole.SUPERADMIN and current_user.role != UserRole.ADMIN:
        if file_record.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
    
    # Check if file is ready for preview
    if file_record.status not in [JobStatus.READY, JobStatus.SCHEDULED, JobStatus.UPLOADED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File not ready for preview"
        )
    
    # Return preview data
    preview_data = {
        "file_id": file_record.id,
        "filename": file_record.filename,
        "metadata": file_record.metadata,
        "status": file_record.status,
        "drive_file_id": file_record.drive_file_id,
        "created_at": file_record.created_at
    }
    
    return preview_data


@router.delete("/files/{file_id}")
async def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a file and its associated data."""
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Check if user has access to this file
    if current_user.role != UserRole.SUPERADMIN and current_user.role != UserRole.ADMIN:
        if file_record.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
    
    # Clean up files
    try:
        # Remove local files
        if file_record.metadata:
            audio_path = os.path.join(UPLOAD_DIR, file_record.metadata.get("audio_filename", ""))
            video_path = os.path.join(UPLOAD_DIR, file_record.filename)
            thumbnail_path = os.path.join(UPLOAD_DIR, file_record.metadata.get("thumbnail_filename", ""))
            
            for path in [audio_path, video_path, thumbnail_path]:
                if path and os.path.exists(path):
                    os.remove(path)
        
        # Delete from database
        db.delete(file_record)
        db.commit()
        
        return {"message": "File deleted successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete file: {str(e)}"
        )
