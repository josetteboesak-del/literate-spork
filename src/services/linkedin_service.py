"""
LinkedIn API service for posting content
"""
import logging
from typing import Dict, Optional
import requests
from datetime import datetime

logger = logging.getLogger(__name__)


class LinkedInService:
    """Service for interacting with LinkedIn API"""
    
    BASE_URL = "https://api.linkedin.com/v2"
    
    def __init__(self, access_token: str):
        """
        Initialize LinkedIn service
        
        Args:
            access_token: LinkedIn OAuth 2.0 access token
        """
        if not access_token or access_token == "PASTED_ACCESS_TOKEN_HERE":
            logger.warning("LinkedIn access token not configured properly")
            self.access_token = None
        else:
            self.access_token = access_token
        
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        }
    
    def get_profile_info(self) -> Optional[Dict]:
        """
        Get authenticated user's profile information
        
        Returns:
            Profile information dictionary
        """
        if not self.access_token:
            logger.error("Access token not configured")
            return None
        
        try:
            url = f"{self.BASE_URL}/me"
            response = requests.get(url, headers=self.headers, timeout=5)
            response.raise_for_status()
            
            profile = response.json()
            logger.info(f"Retrieved profile: {profile.get('id')}")
            return profile
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching profile: {str(e)}")
            return None
    
    def post_text_update(
        self,
        text: str,
        profile_id: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Post a text update to LinkedIn
        
        Args:
            text: Content to post
            profile_id: Optional specific profile ID
            
        Returns:
            Response from LinkedIn API
        """
        if not self.access_token:
            logger.error("Access token not configured")
            return None
        
        try:
            # Get profile ID if not provided
            if not profile_id:
                profile = self.get_profile_info()
                if not profile:
                    logger.error("Could not retrieve profile ID")
                    return None
                profile_id = profile.get("id")
            
            url = f"{self.BASE_URL}/ugcPosts"
            
            payload = {
                "author": f"urn:li:person:{profile_id}",
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": text
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }
            
            response = requests.post(
                url,
                json=payload,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Successfully posted to LinkedIn: {result.get('id')}")
            return result
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                logger.error("Unauthorized - check access token validity")
            elif e.response.status_code == 403:
                logger.error("Forbidden - insufficient permissions")
            else:
                logger.error(f"HTTP Error {e.response.status_code}: {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Error posting to LinkedIn: {str(e)}")
            return None
    
    def post_with_image(
        self,
        text: str,
        image_url: str,
        profile_id: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Post content with an image to LinkedIn
        
        Args:
            text: Content text
            image_url: URL of image to attach
            profile_id: Optional specific profile ID
            
        Returns:
            Response from LinkedIn API
        """
        if not self.access_token:
            logger.error("Access token not configured")
            return None
        
        try:
            # Get profile ID if not provided
            if not profile_id:
                profile = self.get_profile_info()
                if not profile:
                    return None
                profile_id = profile.get("id")
            
            # Upload image first
            upload_url = self._upload_image(image_url, profile_id)
            if not upload_url:
                logger.warning("Image upload failed, posting text only")
                return self.post_text_update(text, profile_id)
            
            url = f"{self.BASE_URL}/ugcPosts"
            
            payload = {
                "author": f"urn:li:person:{profile_id}",
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": text
                        },
                        "shareMediaCategory": "IMAGE",
                        "media": [
                            {
                                "status": "READY",
                                "media": upload_url
                            }
                        ]
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }
            
            response = requests.post(
                url,
                json=payload,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            
            logger.info("Successfully posted with image to LinkedIn")
            return response.json()
            
        except Exception as e:
            logger.error(f"Error posting with image: {str(e)}")
            return None
    
    def _upload_image(
        self,
        image_url: str,
        profile_id: str
    ) -> Optional[str]:
        """
        Upload image to LinkedIn
        
        Args:
            image_url: URL of image to upload
            profile_id: LinkedIn profile ID
            
        Returns:
            Image URN for use in posts
        """
        try:
            # Request upload URL
            url = f"{self.BASE_URL}/assets?action=registerUpload"
            
            payload = {
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                    "owner": f"urn:li:person:{profile_id}",
                    "serviceRelationships": [
                        {
                            "relationshipType": "OWNER",
                            "identifier": "urn:li:userGeneratedContent"
                        }
                    ]
                }
            }
            
            response = requests.post(
                url,
                json=payload,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            
            upload_info = response.json()
            upload_url = upload_info["value"]["uploadMechanism"][
                "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"
            ]["uploadUrl"]
            asset_id = upload_info["value"]["asset"]
            
            # Download and upload image
            image_response = requests.get(image_url, timeout=10)
            image_response.raise_for_status()
            
            requests.put(
                upload_url,
                data=image_response.content,
                headers={"Content-Type": "image/jpeg"},
                timeout=10
            ).raise_for_status()
            
            logger.info(f"Image uploaded successfully: {asset_id}")
            return asset_id
            
        except Exception as e:
            logger.error(f"Error uploading image: {str(e)}")
            return None
    
    def get_analytics(
        self,
        profile_id: Optional[str] = None,
        days: int = 7
    ) -> Optional[Dict]:
        """
        Get basic analytics for profile
        
        Args:
            profile_id: Profile ID (optional)
            days: Number of days to look back
            
        Returns:
            Analytics data
        """
        if not self.access_token:
            logger.error("Access token not configured")
            return None
        
        try:
            # Note: Full analytics requires additional permissions
            # This is a basic implementation
            logger.info("Analytics retrieval requires additional permissions")
            return {
                "followers": "pending",
                "views": "pending",
                "engagement": "pending"
            }
            
        except Exception as e:
            logger.error(f"Error getting analytics: {str(e)}")
            return None


class LinkedInWebScraper:
    """
    Alternative LinkedIn interaction using web scraping
    Use only if API access is not available
    """
    
    def __init__(self):
        """Initialize web scraper"""
        logger.warning("Using web scraper - consider using official API for production")
    
    def post_update(self, text: str) -> bool:
        """
        Post update via web interface
        
        Args:
            text: Content to post
            
        Returns:
            Success status
        """
        logger.warning("Web scraping not implemented - use official API")
        return False
