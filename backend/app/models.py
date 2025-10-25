"""
Database models for YoMa Toons automation platform.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.app.db import Base
import enum


class UserRole(str, enum.Enum):
    """User role enumeration."""
    SUPERADMIN = "superadmin"
    ADMIN = "admin"
    USER = "user"


class JobStatus(str, enum.Enum):
    """Job status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    SCHEDULED = "scheduled"
    UPLOADED = "uploaded"
    FAILED = "failed"


class JobType(str, enum.Enum):
    """Job type enumeration."""
    VIDEO_PROCESSING = "video_processing"
    METADATA_GENERATION = "metadata_generation"
    THUMBNAIL_CREATION = "thumbnail_creation"
    DRIVE_UPLOAD = "drive_upload"
    SCHEDULING = "scheduling"


class User(Base):
    """User model for authentication and authorization."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    file_records = relationship("FileRecord", back_populates="user")
    channels = relationship("Channel", back_populates="user")


class Channel(Base):
    """Channel model for platform credentials."""
    __tablename__ = "channels"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    platform = Column(String, nullable=False)  # youtube, tiktok, instagram, facebook
    credentials = Column(JSON, nullable=True)  # Encrypted platform credentials
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="channels")


class FileRecord(Base):
    """File record model for tracking uploads and processing."""
    __tablename__ = "file_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # audio, video, thumbnail
    metadata = Column(JSON, nullable=True)  # Language, character, etc.
    drive_file_id = Column(String, nullable=True)
    status = Column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    processing_progress = Column(Integer, default=0, nullable=False)  # 0-100
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="file_records")
    job_logs = relationship("JobLog", back_populates="file_record")


class JobLog(Base):
    """Job log model for tracking processing steps."""
    __tablename__ = "job_logs"

    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("file_records.id"), nullable=False)
    job_type = Column(Enum(JobType), nullable=False)
    status = Column(Enum(JobStatus), nullable=False)
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    file_record = relationship("FileRecord", back_populates="job_logs")
