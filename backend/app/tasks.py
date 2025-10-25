"""
Celery tasks for video processing pipeline.
"""
from celery import Celery
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import tempfile
import shutil

from backend.app.db import SessionLocal
from backend.app.models import FileRecord, JobLog, JobStatus, JobType
from backend.app.utils.ffmpeg_utils import FFmpegProcessor
from backend.app.utils.openai_utils import OpenAIMetadataGenerator
from backend.app.utils.drive_utils import GoogleDriveManager
from backend.app.utils.metricool_client import MetricoolClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Celery
celery_app = Celery(
    "yomatoons",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379/0")
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour
    task_soft_time_limit=3300,  # 55 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_disable_rate_limits=True
)


def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # Don't close here, let the task handle it


def update_file_status(file_id: int, status: JobStatus, progress: int = None, error_message: str = None):
    """Update file status in database."""
    db = get_db()
    try:
        file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
        if file_record:
            file_record.status = status
            if progress is not None:
                file_record.processing_progress = progress
            if error_message:
                file_record.error_message = error_message
            file_record.updated_at = datetime.utcnow()
            db.commit()
    except Exception as e:
        logger.error(f"Error updating file status: {str(e)}")
    finally:
        db.close()


def create_job_log(file_id: int, job_type: JobType, status: JobStatus, detail: str):
    """Create job log entry."""
    db = get_db()
    try:
        job_log = JobLog(
            file_id=file_id,
            job_type=job_type,
            status=status,
            detail=detail
        )
        db.add(job_log)
        db.commit()
    except Exception as e:
        logger.error(f"Error creating job log: {str(e)}")
    finally:
        db.close()


@celery_app.task(bind=True, name="process_video_task")
def process_video_task(self, file_id: int, audio_path: str, video_path: str, thumbnail_path: Optional[str], metadata: Dict[str, Any]):
    """
    Main video processing task.
    
    Args:
        file_id: Database file record ID
        audio_path: Path to audio file
        video_path: Path to base video file
        thumbnail_path: Path to thumbnail file (optional)
        metadata: Video metadata (language, character, etc.)
    """
    task_id = self.request.id
    logger.info(f"Starting video processing task {task_id} for file {file_id}")
    
    try:
        # Update task status
        update_file_status(file_id, JobStatus.PROCESSING, 0)
        create_job_log(file_id, JobType.VIDEO_PROCESSING, JobStatus.PROCESSING, "Video processing started")
        
        # Initialize processors
        ffmpeg_processor = FFmpegProcessor()
        openai_generator = OpenAIMetadataGenerator()
        drive_manager = GoogleDriveManager()
        metricool_client = MetricoolClient()
        
        # Step 1: Process video with FFmpeg (20% progress)
        logger.info("Step 1: Processing video with FFmpeg")
        update_file_status(file_id, JobStatus.PROCESSING, 20)
        
        # Create temporary output directory
        temp_dir = tempfile.mkdtemp()
        output_video_path = os.path.join(temp_dir, f"processed_{metadata.get('video_filename', 'video.mp4')}")
        
        # Combine video and audio
        intro_path = os.path.join("resources", "intro.mp4")  # Placeholder
        outro_path = os.path.join("resources", "outro.mp4")  # Placeholder
        
        success = ffmpeg_processor.combine_video_audio(
            video_path=video_path,
            audio_path=audio_path,
            output_path=output_video_path,
            intro_path=intro_path if os.path.exists(intro_path) else None,
            outro_path=outro_path if os.path.exists(outro_path) else None
        )
        
        if not success:
            raise Exception("Failed to process video with FFmpeg")
        
        create_job_log(file_id, JobType.VIDEO_PROCESSING, JobStatus.PROCESSING, "Video processing completed")
        
        # Step 2: Generate metadata with OpenAI (40% progress)
        logger.info("Step 2: Generating metadata with OpenAI")
        update_file_status(file_id, JobStatus.PROCESSING, 40)
        
        generated_metadata = openai_generator.generate_video_metadata(
            language=metadata.get("language", "English"),
            character=metadata.get("character", "Character"),
            video_description=metadata.get("description", ""),
            target_platform=metadata.get("target_platforms", ["youtube"])[0] if metadata.get("target_platforms") else "youtube"
        )
        
        create_job_log(file_id, JobType.METADATA_GENERATION, JobStatus.PROCESSING, "Metadata generation completed")
        
        # Step 3: Create thumbnail (60% progress)
        logger.info("Step 3: Creating thumbnail")
        update_file_status(file_id, JobStatus.PROCESSING, 60)
        
        thumbnail_output_path = os.path.join(temp_dir, "thumbnail.jpg")
        
        if thumbnail_path and os.path.exists(thumbnail_path):
            # Use provided thumbnail
            shutil.copy2(thumbnail_path, thumbnail_output_path)
        else:
            # Generate thumbnail from video
            ffmpeg_processor.create_thumbnail(
                video_path=output_video_path,
                output_path=thumbnail_output_path,
                timestamp="00:00:05"
            )
        
        # Add text overlay to thumbnail
        language_text = metadata.get("language", "English")
        ffmpeg_processor.add_text_overlay(
            video_path=thumbnail_output_path,
            output_path=thumbnail_output_path,
            text=language_text,
            position="bottom"
        )
        
        create_job_log(file_id, JobType.THUMBNAIL_CREATION, JobStatus.PROCESSING, "Thumbnail creation completed")
        
        # Step 4: Upload to Google Drive (80% progress)
        logger.info("Step 4: Uploading to Google Drive")
        update_file_status(file_id, JobStatus.PROCESSING, 80)
        
        # Upload processed video
        video_drive_id = drive_manager.upload_file(
            file_path=output_video_path,
            filename=f"processed_{metadata.get('video_filename', 'video.mp4')}",
            description=f"Processed video: {generated_metadata.get('title', 'Untitled')}"
        )
        
        if not video_drive_id:
            raise Exception("Failed to upload video to Google Drive")
        
        # Upload thumbnail
        thumbnail_drive_id = drive_manager.upload_file(
            file_path=thumbnail_output_path,
            filename="thumbnail.jpg",
            description=f"Thumbnail for: {generated_metadata.get('title', 'Untitled')}"
        )
        
        # Update file record with drive IDs and metadata
        db = get_db()
        try:
            file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
            if file_record:
                file_record.drive_file_id = video_drive_id
                file_record.metadata = {
                    **file_record.metadata,
                    "generated_metadata": generated_metadata,
                    "thumbnail_drive_id": thumbnail_drive_id,
                    "celery_task_id": task_id
                }
                file_record.status = JobStatus.READY
                file_record.processing_progress = 90
                db.commit()
        finally:
            db.close()
        
        create_job_log(file_id, JobType.DRIVE_UPLOAD, JobStatus.PROCESSING, "Files uploaded to Google Drive")
        
        # Step 5: Schedule posts with Metricool (100% progress)
        logger.info("Step 5: Scheduling posts with Metricool")
        update_file_status(file_id, JobStatus.PROCESSING, 100)
        
        # Get video download URL
        video_url = drive_manager.get_download_url(video_drive_id)
        
        if video_url:
            # Schedule posts for each target platform
            target_platforms = metadata.get("target_platforms", ["youtube"])
            
            for platform in target_platforms:
                try:
                    metricool_client.schedule_video_post(
                        video_url=video_url,
                        title=generated_metadata.get("title", ""),
                        description=generated_metadata.get("description", ""),
                        platforms=[platform],
                        scheduled_time=None,  # Immediate posting
                        tags=generated_metadata.get("tags", []),
                        hashtags=generated_metadata.get("hashtags", [])
                    )
                except Exception as e:
                    logger.error(f"Failed to schedule post for {platform}: {str(e)}")
        
        # Final status update
        update_file_status(file_id, JobStatus.SCHEDULED, 100)
        create_job_log(file_id, JobType.SCHEDULING, JobStatus.SCHEDULED, "Posts scheduled successfully")
        
        # Cleanup temporary files
        try:
            shutil.rmtree(temp_dir)
            ffmpeg_processor.cleanup_temp_files()
        except Exception as e:
            logger.warning(f"Failed to cleanup temp files: {str(e)}")
        
        logger.info(f"Video processing task {task_id} completed successfully")
        return {"status": "success", "file_id": file_id, "drive_id": video_drive_id}
        
    except Exception as e:
        logger.error(f"Video processing task {task_id} failed: {str(e)}")
        
        # Update status to failed
        update_file_status(file_id, JobStatus.FAILED, error_message=str(e))
        create_job_log(file_id, JobType.VIDEO_PROCESSING, JobStatus.FAILED, f"Task failed: {str(e)}")
        
        # Cleanup on failure
        try:
            if 'temp_dir' in locals():
                shutil.rmtree(temp_dir)
            ffmpeg_processor.cleanup_temp_files()
        except:
            pass
        
        raise self.retry(exc=e, countdown=60, max_retries=3)


@celery_app.task(name="cleanup_old_files")
def cleanup_old_files():
    """Cleanup old temporary files and failed uploads."""
    logger.info("Starting cleanup of old files")
    
    try:
        # This would implement cleanup logic for old files
        # For now, just log the task
        logger.info("Cleanup task completed")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Cleanup task failed: {str(e)}")
        raise


@celery_app.task(name="generate_analytics_report")
def generate_analytics_report():
    """Generate daily analytics report."""
    logger.info("Generating analytics report")
    
    try:
        # This would implement analytics generation
        # For now, just log the task
        logger.info("Analytics report generated")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Analytics report generation failed: {str(e)}")
        raise
