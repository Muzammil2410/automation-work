"""
Admin API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Dict, Any
from datetime import datetime, timedelta

from backend.app.db import get_db
from backend.app.models import User, FileRecord, JobLog, JobStatus, JobType
from backend.app.api.auth import require_role, UserRole

router = APIRouter()


class AdminStatsResponse(BaseModel):
    """Admin statistics response model."""
    total_files: int
    files_by_status: Dict[str, int]
    files_today: int
    files_this_week: int
    files_this_month: int
    processing_success_rate: float
    average_processing_time: float


class JobLogResponse(BaseModel):
    """Job log response model."""
    id: int
    job_type: str
    status: str
    detail: str
    created_at: datetime

    class Config:
        from_attributes = True


class FileRecordResponse(BaseModel):
    """File record response model."""
    id: int
    user_id: int
    filename: str
    original_filename: str
    file_type: str
    status: str
    processing_progress: int
    error_message: str
    created_at: datetime
    updated_at: datetime
    user_email: str

    class Config:
        from_attributes = True


@router.get("/files", response_model=List[FileRecordResponse])
async def list_all_files(
    skip: int = 0,
    limit: int = 100,
    status_filter: str = None,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """List all files with pagination and filtering."""
    query = db.query(FileRecord, User.email).join(User, FileRecord.user_id == User.id)
    
    if status_filter:
        try:
            status_enum = JobStatus(status_filter)
            query = query.filter(FileRecord.status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid status filter"
            )
    
    files = query.offset(skip).limit(limit).all()
    
    return [
        FileRecordResponse(
            id=file.id,
            user_id=file.user_id,
            filename=file.filename,
            original_filename=file.original_filename,
            file_type=file.file_type,
            status=file.status.value,
            processing_progress=file.processing_progress,
            error_message=file.error_message,
            created_at=file.created_at,
            updated_at=file.updated_at,
            user_email=email
        )
        for file, email in files
    ]


@router.get("/logs/{file_id}", response_model=List[JobLogResponse])
async def get_file_logs(
    file_id: int,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Get detailed logs for a specific file."""
    # Check if file exists
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Get logs for this file
    logs = db.query(JobLog).filter(JobLog.file_id == file_id).order_by(JobLog.created_at).all()
    
    return [
        JobLogResponse(
            id=log.id,
            job_type=log.job_type.value,
            status=log.status.value,
            detail=log.detail,
            created_at=log.created_at
        )
        for log in logs
    ]


@router.get("/stats", response_model=AdminStatsResponse)
async def get_admin_stats(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Get admin statistics."""
    # Total files
    total_files = db.query(FileRecord).count()
    
    # Files by status
    status_counts = db.query(
        FileRecord.status,
        func.count(FileRecord.id)
    ).group_by(FileRecord.status).all()
    
    files_by_status = {status.value: count for status, count in status_counts}
    
    # Files today
    today = datetime.now().date()
    files_today = db.query(FileRecord).filter(
        func.date(FileRecord.created_at) == today
    ).count()
    
    # Files this week
    week_ago = datetime.now() - timedelta(days=7)
    files_this_week = db.query(FileRecord).filter(
        FileRecord.created_at >= week_ago
    ).count()
    
    # Files this month
    month_ago = datetime.now() - timedelta(days=30)
    files_this_month = db.query(FileRecord).filter(
        FileRecord.created_at >= month_ago
    ).count()
    
    # Processing success rate
    successful_files = db.query(FileRecord).filter(
        FileRecord.status == JobStatus.UPLOADED
    ).count()
    
    failed_files = db.query(FileRecord).filter(
        FileRecord.status == JobStatus.FAILED
    ).count()
    
    total_processed = successful_files + failed_files
    processing_success_rate = (successful_files / total_processed * 100) if total_processed > 0 else 0
    
    # Average processing time (simplified calculation)
    # In a real implementation, you'd calculate this based on job logs
    average_processing_time = 0.0  # Placeholder
    
    return AdminStatsResponse(
        total_files=total_files,
        files_by_status=files_by_status,
        files_today=files_today,
        files_this_week=files_this_week,
        files_this_month=files_this_month,
        processing_success_rate=processing_success_rate,
        average_processing_time=average_processing_time
    )


@router.get("/users", response_model=List[Dict[str, Any]])
async def get_user_stats(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Get user statistics."""
    # Get file counts per user
    user_stats = db.query(
        User.id,
        User.email,
        User.role,
        func.count(FileRecord.id).label('file_count'),
        func.count(FileRecord.id).filter(FileRecord.status == JobStatus.UPLOADED).label('successful_files'),
        func.count(FileRecord.id).filter(FileRecord.status == JobStatus.FAILED).label('failed_files')
    ).outerjoin(FileRecord, User.id == FileRecord.user_id).group_by(User.id, User.email, User.role).all()
    
    return [
        {
            "user_id": user_id,
            "email": email,
            "role": role.value,
            "total_files": file_count,
            "successful_files": successful_files,
            "failed_files": failed_files
        }
        for user_id, email, role, file_count, successful_files, failed_files in user_stats
    ]


@router.get("/recent-activity")
async def get_recent_activity(
    limit: int = 50,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Get recent system activity."""
    # Get recent job logs
    recent_logs = db.query(JobLog).order_by(desc(JobLog.created_at)).limit(limit).all()
    
    # Get recent file uploads
    recent_files = db.query(FileRecord).order_by(desc(FileRecord.created_at)).limit(limit).all()
    
    return {
        "recent_logs": [
            {
                "id": log.id,
                "file_id": log.file_id,
                "job_type": log.job_type.value,
                "status": log.status.value,
                "detail": log.detail,
                "created_at": log.created_at
            }
            for log in recent_logs
        ],
        "recent_files": [
            {
                "id": file.id,
                "filename": file.filename,
                "status": file.status.value,
                "created_at": file.created_at
            }
            for file in recent_files
        ]
    }


@router.post("/retry/{file_id}")
async def retry_file_processing(
    file_id: int,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Retry processing a failed file."""
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    if file_record.status != JobStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is not in failed status"
        )
    
    # Reset file status
    file_record.status = JobStatus.PENDING
    file_record.processing_progress = 0
    file_record.error_message = None
    
    # Create retry log
    retry_log = JobLog(
        file_id=file_id,
        job_type=JobType.VIDEO_PROCESSING,
        status=JobStatus.PENDING,
        detail="File retry initiated by admin"
    )
    
    db.add(retry_log)
    db.commit()
    
    # Re-queue the task (you'd need to implement this based on your Celery setup)
    # For now, just update the status
    file_record.status = JobStatus.PROCESSING
    db.commit()
    
    return {"message": "File retry initiated successfully"}


@router.delete("/files/{file_id}/force-delete")
async def force_delete_file(
    file_id: int,
    current_user: User = Depends(require_role(UserRole.SUPERADMIN)),
    db: Session = Depends(get_db)
):
    """Force delete a file and all associated data (superadmin only)."""
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Delete associated job logs
    db.query(JobLog).filter(JobLog.file_id == file_id).delete()
    
    # Delete file record
    db.delete(file_record)
    db.commit()
    
    return {"message": "File and all associated data deleted successfully"}
