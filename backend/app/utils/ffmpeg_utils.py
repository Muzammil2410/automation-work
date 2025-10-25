"""
FFmpeg utilities for video processing.
"""
import subprocess
import os
import tempfile
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class FFmpegProcessor:
    """FFmpeg video processing utilities."""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def combine_video_audio(
        self, 
        video_path: str, 
        audio_path: str, 
        output_path: str,
        intro_path: Optional[str] = None,
        outro_path: Optional[str] = None
    ) -> bool:
        """
        Combine base video with audio and optional intro/outro.
        
        Args:
            video_path: Path to base video file
            audio_path: Path to audio file
            output_path: Path for output video
            intro_path: Optional path to intro video
            outro_path: Optional path to outro video
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Build FFmpeg command
            cmd = ["ffmpeg", "-y"]  # -y to overwrite output
            
            # Add intro if provided
            if intro_path and os.path.exists(intro_path):
                cmd.extend(["-i", intro_path])
            
            # Add base video and audio
            cmd.extend(["-i", video_path, "-i", audio_path])
            
            # Add outro if provided
            if outro_path and os.path.exists(outro_path):
                cmd.extend(["-i", outro_path])
            
            # Complex filter for combining videos
            filter_complex = []
            
            if intro_path and outro_path:
                # Intro + base + outro
                filter_complex.append(
                    f"[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[outv][outa]"
                )
            elif intro_path:
                # Intro + base
                filter_complex.append(
                    f"[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[outv][outa]"
                )
            elif outro_path:
                # Base + outro
                filter_complex.append(
                    f"[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[outv][outa]"
                )
            else:
                # Just base video + audio
                filter_complex.append(
                    f"[0:v][0:a]concat=n=1:v=1:a=1[outv][outa]"
                )
            
            cmd.extend(["-filter_complex", ";".join(filter_complex)])
            cmd.extend(["-map", "[outv]", "-map", "[outa]"])
            cmd.extend(["-c:v", "libx264", "-c:a", "aac"])
            cmd.extend(["-preset", "fast", "-crf", "23"])
            cmd.append(output_path)
            
            logger.info(f"Running FFmpeg command: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Successfully created video: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg error: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error combining video and audio: {str(e)}")
            return False
    
    def create_thumbnail(
        self, 
        video_path: str, 
        output_path: str, 
        timestamp: str = "00:00:05",
        size: Tuple[int, int] = (1280, 720)
    ) -> bool:
        """
        Create thumbnail from video at specified timestamp.
        
        Args:
            video_path: Path to video file
            output_path: Path for output thumbnail
            timestamp: Time to extract frame (HH:MM:SS)
            size: Thumbnail dimensions (width, height)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            cmd = [
                "ffmpeg", "-y",
                "-i", video_path,
                "-ss", timestamp,
                "-vframes", "1",
                "-vf", f"scale={size[0]}:{size[1]}",
                "-q:v", "2",
                output_path
            ]
            
            logger.info(f"Creating thumbnail: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Successfully created thumbnail: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg thumbnail error: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating thumbnail: {str(e)}")
            return False
    
    def add_text_overlay(
        self, 
        video_path: str, 
        output_path: str, 
        text: str,
        position: str = "bottom",
        font_size: int = 48,
        font_color: str = "white"
    ) -> bool:
        """
        Add text overlay to video.
        
        Args:
            video_path: Path to input video
            output_path: Path for output video
            text: Text to overlay
            position: Position of text (top, center, bottom)
            font_size: Font size in pixels
            font_color: Font color
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Map position to FFmpeg coordinates
            position_map = {
                "top": "x=(w-text_w)/2:y=50",
                "center": "x=(w-text_w)/2:y=(h-text_h)/2",
                "bottom": "x=(w-text_w)/2:y=h-text_h-50"
            }
            
            pos = position_map.get(position, position_map["bottom"])
            
            cmd = [
                "ffmpeg", "-y",
                "-i", video_path,
                "-vf", f"drawtext=text='{text}':fontsize={font_size}:fontcolor={font_color}:{pos}",
                "-c:a", "copy",
                output_path
            ]
            
            logger.info(f"Adding text overlay: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Successfully added text overlay: {output_path}")
                return True
            else:
                logger.error(f"FFmpeg text overlay error: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error adding text overlay: {str(e)}")
            return False
    
    def get_video_info(self, video_path: str) -> dict:
        """
        Get video information using ffprobe.
        
        Args:
            video_path: Path to video file
            
        Returns:
            dict: Video information
        """
        try:
            cmd = [
                "ffprobe", "-v", "quiet", "-print_format", "json",
                "-show_format", "-show_streams", video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                import json
                return json.loads(result.stdout)
            else:
                logger.error(f"FFprobe error: {result.stderr}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting video info: {str(e)}")
            return {}
    
    def cleanup_temp_files(self):
        """Clean up temporary files."""
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                logger.info("Cleaned up temporary files")
        except Exception as e:
            logger.error(f"Error cleaning up temp files: {str(e)}")
