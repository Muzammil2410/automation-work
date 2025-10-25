"""
Main FastAPI application for YoMa Toons automation platform.
"""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os
from contextlib import asynccontextmanager

from backend.app.db import get_db, engine, Base
from backend.app.models import User, FileRecord, JobLog, Channel
from backend.app.api import auth, uploads, admin

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="YoMa Toons Automation Platform",
    description="Automate generation, rendering, metadata creation, thumbnail making, and uploading of kids' videos across multiple platforms",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
if not os.path.exists("uploads"):
    os.makedirs("uploads")

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Include API routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(uploads.router, prefix="/uploads", tags=["File Uploads"])
app.include_router(admin.router, prefix="/admin", tags=["Admin"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "YoMa Toons Automation Platform",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z"
    }


@app.get("/stats")
async def get_platform_stats(db: Session = Depends(get_db)):
    """Get platform statistics."""
    try:
        # Get basic stats
        total_files = db.query(FileRecord).count()
        total_users = db.query(User).count()
        total_channels = db.query(Channel).count()
        
        return {
            "total_files": total_files,
            "total_users": total_users,
            "total_channels": total_channels,
            "status": "operational"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get stats: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
