"""
OpenAI utilities for generating video metadata.
"""
import openai
import os
import logging
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)


class OpenAIMetadataGenerator:
    """OpenAI-powered metadata generation for videos."""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    def generate_video_metadata(
        self, 
        language: str,
        character: str,
        video_description: str,
        target_platform: str = "youtube"
    ) -> Dict[str, any]:
        """
        Generate comprehensive video metadata using OpenAI.
        
        Args:
            language: Video language (e.g., "English", "Spanish", "French")
            character: Character name or type
            video_description: Description of the video content
            target_platform: Target platform (youtube, tiktok, instagram, facebook)
            
        Returns:
            dict: Generated metadata including title, description, tags, hashtags
        """
        try:
            # Platform-specific prompts
            platform_prompts = {
                "youtube": {
                    "title_length": 100,
                    "description_length": 5000,
                    "tags_count": 15,
                    "hashtags_count": 5
                },
                "tiktok": {
                    "title_length": 100,
                    "description_length": 2200,
                    "tags_count": 5,
                    "hashtags_count": 10
                },
                "instagram": {
                    "title_length": 100,
                    "description_length": 2200,
                    "tags_count": 5,
                    "hashtags_count": 15
                },
                "facebook": {
                    "title_length": 100,
                    "description_length": 5000,
                    "tags_count": 10,
                    "hashtags_count": 5
                }
            }
            
            platform_config = platform_prompts.get(target_platform, platform_prompts["youtube"])
            
            prompt = f"""
            Generate engaging video metadata for a kids' educational video with the following specifications:
            
            Language: {language}
            Character: {character}
            Video Description: {video_description}
            Target Platform: {target_platform}
            
            Requirements:
            - Title: Maximum {platform_config['title_length']} characters, engaging and SEO-friendly
            - Description: Maximum {platform_config['description_length']} characters, include call-to-action
            - Tags: {platform_config['tags_count']} relevant tags for {target_platform} SEO
            - Hashtags: {platform_config['hashtags_count']} trending hashtags for {target_platform}
            
            Make the content:
            - Child-friendly and educational
            - Optimized for {target_platform} algorithm
            - Include relevant keywords for {language} speakers
            - Engaging for parents and children
            
            Return the response as a JSON object with the following structure:
            {{
                "title": "string",
                "description": "string",
                "tags": ["tag1", "tag2", ...],
                "hashtags": ["#hashtag1", "#hashtag2", ...],
                "language": "{language}",
                "character": "{character}",
                "platform": "{target_platform}"
            }}
            """
            
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert in creating engaging video metadata for kids' educational content across social media platforms."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Parse the response
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from the response
            try:
                # Remove any markdown formatting if present
                if content.startswith("```json"):
                    content = content[7:]
                if content.endswith("```"):
                    content = content[:-3]
                
                metadata = json.loads(content)
                
                # Validate required fields
                required_fields = ["title", "description", "tags", "hashtags"]
                for field in required_fields:
                    if field not in metadata:
                        logger.warning(f"Missing field {field} in OpenAI response")
                        metadata[field] = self._get_default_value(field, language, character)
                
                logger.info(f"Successfully generated metadata for {language} {character} video")
                return metadata
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse OpenAI JSON response: {e}")
                return self._get_fallback_metadata(language, character, target_platform)
                
        except Exception as e:
            logger.error(f"Error generating metadata with OpenAI: {str(e)}")
            return self._get_fallback_metadata(language, character, target_platform)
    
    def generate_multilingual_metadata(
        self, 
        base_metadata: Dict[str, any],
        target_languages: List[str]
    ) -> Dict[str, Dict[str, any]]:
        """
        Generate metadata in multiple languages.
        
        Args:
            base_metadata: Base metadata in original language
            target_languages: List of target languages
            
        Returns:
            dict: Metadata in multiple languages
        """
        multilingual_metadata = {}
        
        for language in target_languages:
            try:
                prompt = f"""
                Translate and adapt the following video metadata to {language}:
                
                Original Title: {base_metadata.get('title', '')}
                Original Description: {base_metadata.get('description', '')}
                
                Requirements:
                - Maintain the same engaging tone
                - Adapt cultural references for {language} speakers
                - Keep SEO optimization for {base_metadata.get('platform', 'youtube')}
                - Use appropriate {language} hashtags
                
                Return as JSON:
                {{
                    "title": "translated_title",
                    "description": "translated_description",
                    "tags": ["translated_tag1", "translated_tag2", ...],
                    "hashtags": ["#translated_hashtag1", "#translated_hashtag2", ...],
                    "language": "{language}"
                }}
                """
                
                response = self.client.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": f"You are a professional translator specializing in kids' educational content for {language} speakers."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.5,
                    max_tokens=800
                )
                
                content = response.choices[0].message.content.strip()
                
                # Parse JSON response
                if content.startswith("```json"):
                    content = content[7:]
                if content.endswith("```"):
                    content = content[:-3]
                
                translated_metadata = json.loads(content)
                multilingual_metadata[language] = translated_metadata
                
            except Exception as e:
                logger.error(f"Error translating to {language}: {str(e)}")
                multilingual_metadata[language] = self._get_fallback_metadata(
                    language, 
                    base_metadata.get('character', 'Character'), 
                    base_metadata.get('platform', 'youtube')
                )
        
        return multilingual_metadata
    
    def _get_default_value(self, field: str, language: str, character: str) -> any:
        """Get default value for missing fields."""
        defaults = {
            "title": f"{character} Educational Video in {language}",
            "description": f"Fun and educational content featuring {character} in {language}",
            "tags": ["kids", "education", language.lower(), character.lower()],
            "hashtags": [f"#{language.lower()}", f"#{character.lower()}", "#kids", "#education"]
        }
        return defaults.get(field, "")
    
    def _get_fallback_metadata(self, language: str, character: str, platform: str) -> Dict[str, any]:
        """Generate fallback metadata when OpenAI fails."""
        return {
            "title": f"{character} Educational Video in {language}",
            "description": f"Fun and educational content featuring {character} in {language}. Perfect for kids to learn and have fun!",
            "tags": ["kids", "education", language.lower(), character.lower(), "fun", "learning"],
            "hashtags": [f"#{language.lower()}", f"#{character.lower()}", "#kids", "#education", "#fun"],
            "language": language,
            "character": character,
            "platform": platform
        }
