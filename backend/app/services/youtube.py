import os
import json
from pathlib import Path
from typing import Dict, Optional
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from app.config import settings

class YouTubeService:
    SCOPES = ["https://www.googleapis.com/auth/youtube.upload", 
              "https://www.googleapis.com/auth/youtube.readonly"]
    API_SERVICE_NAME = "youtube"
    API_VERSION = "v3"
    
    def __init__(self):
        self.credentials_file = settings.YOUTUBE_CREDENTIALS_FILE
        self.client_secrets_file = settings.YOUTUBE_CLIENT_SECRETS_FILE
    
    def authenticate(self, auth_code: str = None, redirect_uri: str = "http://localhost:8080") -> Dict:
        """Authenticate with YouTube via OAuth."""
        creds = None
        
        # Load existing credentials
        if self.credentials_file.exists():
            creds = Credentials.from_authorized_user_file(str(self.credentials_file), self.SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.client_secrets_file.exists():
                    return {"status": "error", "message": "client_secrets.json not found. Please download it from Google Cloud Console."}
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.client_secrets_file), self.SCOPES)
                if auth_code:
                    flow.fetch_token(code=auth_code)
                    creds = flow.credentials
                else:
                    auth_url, _ = flow.authorization_url(prompt='consent')
                    return {"status": "needs_auth", "auth_url": auth_url}
            
            # Save credentials
            self.credentials_file.write_text(creds.to_json())
        
        return {"status": "success", "message": "Authenticated"}
    
    def get_authenticated_service(self):
        """Get YouTube API service with current credentials."""
        if not self.credentials_file.exists():
            return None
        
        creds = Credentials.from_authorized_user_file(str(self.credentials_file), self.SCOPES)
        if not creds.valid:
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                self.credentials_file.write_text(creds.to_json())
            else:
                return None
        
        return build(self.API_SERVICE_NAME, self.API_VERSION, credentials=creds, cache_discovery=False)
    
    def upload_video(self, video_path: str, title: str, description: str,
                     tags: list, category_id: str = "22",
                     privacy_status: str = "private",
                     publish_at: str = None,
                     thumbnail_path: str = None) -> Dict:
        """Upload video to YouTube with metadata."""
        youtube = self.get_authenticated_service()
        if not youtube:
            return {"status": "error", "message": "Not authenticated"}
        
        try:
            body = {
                "snippet": {
                    "title": title,
                    "description": description,
                    "tags": tags,
                    "categoryId": category_id
                },
                "status": {
                    "privacyStatus": privacy_status,
                    "selfDeclaredMadeForKids": False
                }
            }
            
            if publish_at:
                body["status"]["publishAt"] = publish_at
                body["status"]["privacyStatus"] = "private"  # Must be private until publish time
            
            media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
            
            request = youtube.videos().insert(
                part=",".join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = request.execute()
            video_id = response["id"]
            
            # Upload thumbnail if provided
            if thumbnail_path and Path(thumbnail_path).exists():
                try:
                    youtube.thumbnails().set(
                        videoId=video_id,
                        media_body=MediaFileUpload(thumbnail_path, mimetype="image/png")
                    ).execute()
                except Exception as e:
                    print(f"Thumbnail upload error: {e}")
            
            return {
                "status": "success",
                "video_id": video_id,
                "url": f"https://youtube.com/shorts/{video_id}",
                "privacy_status": privacy_status
            }
            
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def get_channel_info(self) -> Dict:
        """Get basic channel info."""
        youtube = self.get_authenticated_service()
        if not youtube:
            return {"status": "error", "message": "Not authenticated"}
        
        try:
            response = youtube.channels().list(part="snippet,statistics", mine=True).execute()
            items = response.get("items", [])
            if items:
                return {"status": "success", "channel": items[0]}
            return {"status": "error", "message": "No channel found"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def revoke_auth(self) -> Dict:
        """Revoke YouTube authentication."""
        try:
            if self.credentials_file.exists():
                self.credentials_file.unlink()
            return {"status": "success", "message": "Authentication revoked"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

youtube_service = YouTubeService()
