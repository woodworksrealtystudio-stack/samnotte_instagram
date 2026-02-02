"""
Instagram Graph API Tool
Handles posting single images, carousels, and reels to Instagram
"""

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Optional, List, Literal
import requests
import os
import time
from datetime import datetime


class InstagramPostInput(BaseModel):
    """Input schema for Instagram posting"""
    image_urls: List[str] = Field(description="URLs of images to post (must be publicly accessible)")
    caption: str = Field(description="Post caption including hashtags")
    location_id: Optional[str] = Field(default=None, description="Instagram location ID for tagging")
    media_type: Literal["IMAGE", "CAROUSEL", "REELS"] = Field(default="IMAGE", description="Type of media to post")


class InstagramTool(BaseTool):
    """
    Tool for posting content to Instagram via the Graph API.
    Supports single images, carousels, and reels.
    """
    name: str = "Instagram Graph API Tool"
    description: str = """Posts content to Instagram via the Meta Graph API.
    Supports single images, carousels (up to 10 images), and reels.
    Handles media container creation and publishing workflow.
    Requires valid access token and Instagram Business Account ID."""
    args_schema: type[BaseModel] = InstagramPostInput

    def __init__(self):
        super().__init__()
        self.access_token = os.getenv("INSTAGRAM_ACCESS_TOKEN")
        self.instagram_account_id = os.getenv("INSTAGRAM_ACCOUNT_ID")
        self.base_url = "https://graph.facebook.com/v18.0"

    def _run(
        self,
        image_urls: List[str],
        caption: str,
        location_id: Optional[str] = None,
        media_type: str = "IMAGE"
    ) -> str:
        """Execute the Instagram post"""
        if not self.access_token or not self.instagram_account_id:
            return "Error: Instagram credentials not configured. Set INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID environment variables."

        try:
            if len(image_urls) == 0:
                return "Error: No images provided"

            if len(image_urls) == 1 and media_type != "REELS":
                return self._post_single_image(image_urls[0], caption, location_id)
            elif media_type == "REELS":
                return self._post_reel(image_urls[0], caption, location_id)
            else:
                return self._post_carousel(image_urls, caption, location_id)

        except Exception as e:
            return f"Error posting to Instagram: {str(e)}"

    def _post_single_image(self, image_url: str, caption: str, location_id: Optional[str]) -> str:
        """Post a single image to Instagram"""
        # Step 1: Create media container
        container_url = f"{self.base_url}/{self.instagram_account_id}/media"
        container_data = {
            "image_url": image_url,
            "caption": caption,
            "access_token": self.access_token
        }
        if location_id:
            container_data["location_id"] = location_id

        container_response = requests.post(container_url, data=container_data)
        container_result = container_response.json()

        if "error" in container_result:
            return f"Failed to create media container: {container_result['error'].get('message', 'Unknown error')}"

        if "id" not in container_result:
            return f"Failed to create media container: {container_result}"

        container_id = container_result["id"]

        # Step 2: Check container status (may need to wait for processing)
        status = self._wait_for_container(container_id)
        if status != "FINISHED":
            return f"Media processing failed with status: {status}"

        # Step 3: Publish the container
        publish_url = f"{self.base_url}/{self.instagram_account_id}/media_publish"
        publish_data = {
            "creation_id": container_id,
            "access_token": self.access_token
        }

        publish_response = requests.post(publish_url, data=publish_data)
        publish_result = publish_response.json()

        if "id" in publish_result:
            return f"Successfully posted! Instagram Post ID: {publish_result['id']}"
        else:
            error_msg = publish_result.get("error", {}).get("message", "Unknown error")
            return f"Failed to publish: {error_msg}"

    def _post_carousel(self, image_urls: List[str], caption: str, location_id: Optional[str]) -> str:
        """Post a carousel with multiple images (up to 10)"""
        # Limit to 10 images (Instagram maximum)
        urls = image_urls[:10]

        # Step 1: Create containers for each image
        children_ids = []
        for url in urls:
            container_url = f"{self.base_url}/{self.instagram_account_id}/media"
            container_data = {
                "image_url": url,
                "is_carousel_item": "true",
                "access_token": self.access_token
            }
            response = requests.post(container_url, data=container_data)
            result = response.json()

            if "id" in result:
                children_ids.append(result["id"])
            else:
                return f"Failed to create carousel item for {url}: {result}"

        if len(children_ids) < 2:
            return "Carousel requires at least 2 images"

        # Step 2: Create carousel container
        carousel_url = f"{self.base_url}/{self.instagram_account_id}/media"
        carousel_data = {
            "media_type": "CAROUSEL",
            "caption": caption,
            "children": ",".join(children_ids),
            "access_token": self.access_token
        }
        if location_id:
            carousel_data["location_id"] = location_id

        carousel_response = requests.post(carousel_url, data=carousel_data)
        carousel_result = carousel_response.json()

        if "id" not in carousel_result:
            error_msg = carousel_result.get("error", {}).get("message", "Unknown error")
            return f"Failed to create carousel: {error_msg}"

        # Step 3: Wait for processing
        status = self._wait_for_container(carousel_result["id"])
        if status != "FINISHED":
            return f"Carousel processing failed with status: {status}"

        # Step 4: Publish carousel
        publish_url = f"{self.base_url}/{self.instagram_account_id}/media_publish"
        publish_data = {
            "creation_id": carousel_result["id"],
            "access_token": self.access_token
        }

        publish_response = requests.post(publish_url, data=publish_data)
        publish_result = publish_response.json()

        if "id" in publish_result:
            return f"Carousel posted successfully! Instagram Post ID: {publish_result['id']}"
        else:
            error_msg = publish_result.get("error", {}).get("message", "Unknown error")
            return f"Failed to publish carousel: {error_msg}"

    def _post_reel(self, video_url: str, caption: str, location_id: Optional[str]) -> str:
        """Post a reel (video content)"""
        # Step 1: Create reel container
        container_url = f"{self.base_url}/{self.instagram_account_id}/media"
        container_data = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "access_token": self.access_token
        }
        if location_id:
            container_data["location_id"] = location_id

        container_response = requests.post(container_url, data=container_data)
        container_result = container_response.json()

        if "id" not in container_result:
            error_msg = container_result.get("error", {}).get("message", "Unknown error")
            return f"Failed to create reel container: {error_msg}"

        # Step 2: Wait for video processing (can take longer)
        status = self._wait_for_container(container_result["id"], max_attempts=30, delay=10)
        if status != "FINISHED":
            return f"Reel processing failed with status: {status}"

        # Step 3: Publish reel
        publish_url = f"{self.base_url}/{self.instagram_account_id}/media_publish"
        publish_data = {
            "creation_id": container_result["id"],
            "access_token": self.access_token
        }

        publish_response = requests.post(publish_url, data=publish_data)
        publish_result = publish_response.json()

        if "id" in publish_result:
            return f"Reel posted successfully! Instagram Post ID: {publish_result['id']}"
        else:
            error_msg = publish_result.get("error", {}).get("message", "Unknown error")
            return f"Failed to publish reel: {error_msg}"

    def _wait_for_container(self, container_id: str, max_attempts: int = 10, delay: int = 5) -> str:
        """Wait for media container to finish processing"""
        status_url = f"{self.base_url}/{container_id}"
        params = {
            "fields": "status_code",
            "access_token": self.access_token
        }

        for _ in range(max_attempts):
            response = requests.get(status_url, params=params)
            result = response.json()

            status = result.get("status_code", "UNKNOWN")
            if status == "FINISHED":
                return status
            elif status == "ERROR":
                return "ERROR"
            elif status in ["IN_PROGRESS", "PUBLISHED"]:
                time.sleep(delay)
            else:
                # For images, status might not be returned - assume ready
                return "FINISHED"

        return "TIMEOUT"

    def refresh_token(self) -> str:
        """
        Refresh the long-lived access token before it expires.
        Long-lived tokens expire after 60 days of non-use.
        Call this every 50-55 days to maintain access.
        """
        refresh_url = f"{self.base_url}/oauth/access_token"
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": os.getenv("FACEBOOK_APP_ID"),
            "client_secret": os.getenv("FACEBOOK_APP_SECRET"),
            "fb_exchange_token": self.access_token
        }

        response = requests.get(refresh_url, params=params)
        result = response.json()

        if "access_token" in result:
            expires_in = result.get("expires_in", "unknown")
            return f"Token refreshed successfully. New token expires in {expires_in} seconds. Update INSTAGRAM_ACCESS_TOKEN in your environment."
        else:
            error_msg = result.get("error", {}).get("message", "Unknown error")
            return f"Token refresh failed: {error_msg}"

    def get_account_info(self) -> str:
        """Get Instagram account information for verification"""
        url = f"{self.base_url}/{self.instagram_account_id}"
        params = {
            "fields": "username,name,profile_picture_url,followers_count,media_count",
            "access_token": self.access_token
        }

        response = requests.get(url, params=params)
        result = response.json()

        if "error" in result:
            return f"Error getting account info: {result['error'].get('message', 'Unknown error')}"

        return f"""
Instagram Account Info:
- Username: @{result.get('username', 'N/A')}
- Name: {result.get('name', 'N/A')}
- Followers: {result.get('followers_count', 'N/A')}
- Posts: {result.get('media_count', 'N/A')}
"""
