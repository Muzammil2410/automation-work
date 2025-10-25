"""
Metricool API client for social media scheduling.
"""
import requests
import os
import logging
from typing import Dict, List, Optional, Any
import json
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class MetricoolClient:
    """Metricool API client for social media scheduling."""
    
    def __init__(self):
        self.api_key = os.getenv("METRICOOL_API_KEY")
        self.base_url = "https://api.metricool.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def create_post(
        self,
        content: str,
        platforms: List[str],
        scheduled_time: Optional[datetime] = None,
        media_urls: Optional[List[str]] = None,
        hashtags: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a scheduled post across multiple platforms.
        
        Args:
            content: Post content/text
            platforms: List of target platforms (youtube, tiktok, instagram, facebook)
            scheduled_time: When to publish (default: immediate)
            media_urls: List of media URLs to attach
            hashtags: List of hashtags to include
            
        Returns:
            dict: Post creation response, None if failed
        """
        try:
            if not self.api_key:
                logger.warning("Metricool API key not configured, logging post instead")
                return self._log_post_instead(content, platforms, scheduled_time, media_urls, hashtags)
            
            # Prepare post data
            post_data = {
                "content": content,
                "platforms": platforms,
                "media_urls": media_urls or [],
                "hashtags": hashtags or [],
                "scheduled_time": scheduled_time.isoformat() if scheduled_time else None
            }
            
            # Make API request
            response = requests.post(
                f"{self.base_url}/posts",
                headers=self.headers,
                json=post_data,
                timeout=30
            )
            
            if response.status_code == 201:
                result = response.json()
                logger.info(f"Successfully created post for platforms: {platforms}")
                return result
            else:
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating Metricool post: {str(e)}")
            return self._log_post_instead(content, platforms, scheduled_time, media_urls, hashtags)
    
    def schedule_video_post(
        self,
        video_url: str,
        title: str,
        description: str,
        platforms: List[str],
        scheduled_time: Optional[datetime] = None,
        tags: Optional[List[str]] = None,
        hashtags: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Schedule a video post with metadata.
        
        Args:
            video_url: URL to the video file
            title: Video title
            description: Video description
            platforms: Target platforms
            scheduled_time: When to publish
            tags: SEO tags
            hashtags: Social media hashtags
            
        Returns:
            dict: Scheduling response, None if failed
        """
        try:
            if not self.api_key:
                logger.warning("Metricool API key not configured, logging video post instead")
                return self._log_video_post_instead(
                    video_url, title, description, platforms, scheduled_time, tags, hashtags
                )
            
            # Prepare video post data
            post_data = {
                "type": "video",
                "title": title,
                "description": description,
                "video_url": video_url,
                "platforms": platforms,
                "tags": tags or [],
                "hashtags": hashtags or [],
                "scheduled_time": scheduled_time.isoformat() if scheduled_time else None
            }
            
            # Make API request
            response = requests.post(
                f"{self.base_url}/posts/video",
                headers=self.headers,
                json=post_data,
                timeout=30
            )
            
            if response.status_code == 201:
                result = response.json()
                logger.info(f"Successfully scheduled video post for platforms: {platforms}")
                return result
            else:
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error scheduling video post: {str(e)}")
            return self._log_video_post_instead(
                video_url, title, description, platforms, scheduled_time, tags, hashtags
            )
    
    def get_scheduled_posts(
        self,
        platform: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get scheduled posts.
        
        Args:
            platform: Filter by platform
            start_date: Filter posts from this date
            end_date: Filter posts until this date
            
        Returns:
            list: List of scheduled posts
        """
        try:
            if not self.api_key:
                logger.warning("Metricool API key not configured")
                return []
            
            # Build query parameters
            params = {}
            if platform:
                params["platform"] = platform
            if start_date:
                params["start_date"] = start_date.isoformat()
            if end_date:
                params["end_date"] = end_date.isoformat()
            
            # Make API request
            response = requests.get(
                f"{self.base_url}/posts",
                headers=self.headers,
                params=params,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("posts", [])
            else:
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting scheduled posts: {str(e)}")
            return []
    
    def cancel_post(self, post_id: str) -> bool:
        """
        Cancel a scheduled post.
        
        Args:
            post_id: ID of the post to cancel
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if not self.api_key:
                logger.warning("Metricool API key not configured")
                return False
            
            # Make API request
            response = requests.delete(
                f"{self.base_url}/posts/{post_id}",
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully cancelled post {post_id}")
                return True
            else:
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error cancelling post {post_id}: {str(e)}")
            return False
    
    def get_analytics(
        self,
        platform: str,
        start_date: datetime,
        end_date: datetime
    ) -> Optional[Dict[str, Any]]:
        """
        Get analytics data for a platform.
        
        Args:
            platform: Platform to get analytics for
            start_date: Start date for analytics
            end_date: End date for analytics
            
        Returns:
            dict: Analytics data, None if failed
        """
        try:
            if not self.api_key:
                logger.warning("Metricool API key not configured")
                return None
            
            # Prepare parameters
            params = {
                "platform": platform,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }
            
            # Make API request
            response = requests.get(
                f"{self.base_url}/analytics",
                headers=self.headers,
                params=params,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting analytics: {str(e)}")
            return None
    
    def _log_post_instead(
        self,
        content: str,
        platforms: List[str],
        scheduled_time: Optional[datetime],
        media_urls: Optional[List[str]],
        hashtags: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Log post details when API key is not configured."""
        log_data = {
            "content": content,
            "platforms": platforms,
            "scheduled_time": scheduled_time.isoformat() if scheduled_time else "immediate",
            "media_urls": media_urls or [],
            "hashtags": hashtags or [],
            "status": "logged_only",
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"POST LOGGED (API not configured): {json.dumps(log_data, indent=2)}")
        return log_data
    
    def _log_video_post_instead(
        self,
        video_url: str,
        title: str,
        description: str,
        platforms: List[str],
        scheduled_time: Optional[datetime],
        tags: Optional[List[str]],
        hashtags: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Log video post details when API key is not configured."""
        log_data = {
            "type": "video",
            "title": title,
            "description": description,
            "video_url": video_url,
            "platforms": platforms,
            "scheduled_time": scheduled_time.isoformat() if scheduled_time else "immediate",
            "tags": tags or [],
            "hashtags": hashtags or [],
            "status": "logged_only",
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"VIDEO POST LOGGED (API not configured): {json.dumps(log_data, indent=2)}")
        return log_data
