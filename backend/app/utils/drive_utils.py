"""
Google Drive utilities for file storage and management.
"""
import os
import io
import logging
from typing import Optional, Dict, List
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


class GoogleDriveManager:
    """Google Drive file management utilities."""
    
    def __init__(self):
        self.service = self._initialize_service()
        self.base_folder_id = os.getenv("GOOGLE_DRIVE_BASE_FOLDER_ID")
    
    def _initialize_service(self):
        """Initialize Google Drive service with service account credentials."""
        try:
            # Load service account credentials from environment
            service_account_info = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
            
            if not service_account_info:
                raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON environment variable not set")
            
            # Parse JSON credentials
            import json
            credentials_info = json.loads(service_account_info)
            
            # Create credentials object
            credentials = service_account.Credentials.from_service_account_info(
                credentials_info,
                scopes=['https://www.googleapis.com/auth/drive']
            )
            
            # Build the service
            service = build('drive', 'v3', credentials=credentials)
            
            logger.info("Successfully initialized Google Drive service")
            return service
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Drive service: {str(e)}")
            raise
    
    def upload_file(
        self, 
        file_path: str, 
        filename: str,
        folder_id: Optional[str] = None,
        description: str = ""
    ) -> Optional[str]:
        """
        Upload file to Google Drive.
        
        Args:
            file_path: Local path to file
            filename: Name for the file in Drive
            folder_id: Target folder ID (uses base folder if None)
            description: File description
            
        Returns:
            str: File ID in Google Drive, None if failed
        """
        try:
            # Use base folder if no specific folder provided
            if not folder_id:
                folder_id = self.base_folder_id
            
            # Read file content
            with open(file_path, 'rb') as file:
                file_content = file.read()
            
            # Create file metadata
            file_metadata = {
                'name': filename,
                'description': description,
                'parents': [folder_id] if folder_id else None
            }
            
            # Create media upload
            media = MediaIoBaseUpload(
                io.BytesIO(file_content),
                mimetype=self._get_mime_type(filename),
                resumable=True
            )
            
            # Upload file
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            logger.info(f"Successfully uploaded {filename} to Drive with ID: {file_id}")
            
            return file_id
            
        except HttpError as e:
            logger.error(f"Google Drive API error uploading {filename}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error uploading {filename} to Drive: {str(e)}")
            return None
    
    def upload_file_from_bytes(
        self, 
        file_bytes: bytes, 
        filename: str,
        folder_id: Optional[str] = None,
        description: str = ""
    ) -> Optional[str]:
        """
        Upload file from bytes to Google Drive.
        
        Args:
            file_bytes: File content as bytes
            filename: Name for the file in Drive
            folder_id: Target folder ID
            description: File description
            
        Returns:
            str: File ID in Google Drive, None if failed
        """
        try:
            # Use base folder if no specific folder provided
            if not folder_id:
                folder_id = self.base_folder_id
            
            # Create file metadata
            file_metadata = {
                'name': filename,
                'description': description,
                'parents': [folder_id] if folder_id else None
            }
            
            # Create media upload
            media = MediaIoBaseUpload(
                io.BytesIO(file_bytes),
                mimetype=self._get_mime_type(filename),
                resumable=True
            )
            
            # Upload file
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            logger.info(f"Successfully uploaded {filename} to Drive with ID: {file_id}")
            
            return file_id
            
        except HttpError as e:
            logger.error(f"Google Drive API error uploading {filename}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error uploading {filename} to Drive: {str(e)}")
            return None
    
    def create_folder(self, folder_name: str, parent_folder_id: Optional[str] = None) -> Optional[str]:
        """
        Create a folder in Google Drive.
        
        Args:
            folder_name: Name of the folder
            parent_folder_id: Parent folder ID (uses base folder if None)
            
        Returns:
            str: Folder ID, None if failed
        """
        try:
            # Use base folder if no parent specified
            if not parent_folder_id:
                parent_folder_id = self.base_folder_id
            
            # Create folder metadata
            folder_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_folder_id] if parent_folder_id else None
            }
            
            # Create folder
            folder = self.service.files().create(
                body=folder_metadata,
                fields='id'
            ).execute()
            
            folder_id = folder.get('id')
            logger.info(f"Successfully created folder {folder_name} with ID: {folder_id}")
            
            return folder_id
            
        except HttpError as e:
            logger.error(f"Google Drive API error creating folder {folder_name}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error creating folder {folder_name}: {str(e)}")
            return None
    
    def get_file_info(self, file_id: str) -> Optional[Dict]:
        """
        Get file information from Google Drive.
        
        Args:
            file_id: Google Drive file ID
            
        Returns:
            dict: File information, None if failed
        """
        try:
            file = self.service.files().get(
                fileId=file_id,
                fields='id,name,size,createdTime,modifiedTime,webViewLink,webContentLink'
            ).execute()
            
            return file
            
        except HttpError as e:
            logger.error(f"Google Drive API error getting file info for {file_id}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error getting file info for {file_id}: {str(e)}")
            return None
    
    def delete_file(self, file_id: str) -> bool:
        """
        Delete file from Google Drive.
        
        Args:
            file_id: Google Drive file ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.service.files().delete(fileId=file_id).execute()
            logger.info(f"Successfully deleted file {file_id}")
            return True
            
        except HttpError as e:
            logger.error(f"Google Drive API error deleting file {file_id}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error deleting file {file_id}: {str(e)}")
            return False
    
    def list_files(self, folder_id: Optional[str] = None, query: str = "") -> List[Dict]:
        """
        List files in a folder.
        
        Args:
            folder_id: Folder ID to list files from
            query: Additional query parameters
            
        Returns:
            list: List of file information dictionaries
        """
        try:
            # Build query
            q = f"'{folder_id or self.base_folder_id}' in parents"
            if query:
                q += f" and {query}"
            
            # List files
            results = self.service.files().list(
                q=q,
                fields="files(id,name,size,createdTime,modifiedTime,webViewLink)"
            ).execute()
            
            files = results.get('files', [])
            logger.info(f"Found {len(files)} files in folder")
            
            return files
            
        except HttpError as e:
            logger.error(f"Google Drive API error listing files: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Error listing files: {str(e)}")
            return []
    
    def _get_mime_type(self, filename: str) -> str:
        """Get MIME type based on file extension."""
        import mimetypes
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type or 'application/octet-stream'
    
    def get_download_url(self, file_id: str) -> Optional[str]:
        """
        Get download URL for a file.
        
        Args:
            file_id: Google Drive file ID
            
        Returns:
            str: Download URL, None if failed
        """
        try:
            file_info = self.get_file_info(file_id)
            if file_info:
                return file_info.get('webContentLink')
            return None
            
        except Exception as e:
            logger.error(f"Error getting download URL for {file_id}: {str(e)}")
            return None
