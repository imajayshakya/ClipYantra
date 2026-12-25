"""PUB-002 Platform Publisher.

Platform publishing adapters for Meta Graph API (Instagram/Facebook) and
YouTube Data API v3. All platform API calls are made server-side via HTTP.
Encrypted OAuth token references are decrypted via EncryptionService just
before each call; plaintext tokens are never persisted or logged.
"""

from typing import Any
from urllib.parse import urlencode

import requests

from app.services.encryption_service import EncryptionService


class PlatformPublisherError(Exception):
    """Raised when a platform publishing operation fails."""

    def __init__(
        self,
        message: str,
        platform: str,
        code: str = "PLATFORM_PUBLISH_ERROR",
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.platform = platform
        self.code = code
        self.status_code = status_code


class PlatformPublishResult:
    """Result of a successful platform publish."""

    def __init__(
        self,
        external_post_id: str,
        permalink: str | None = None,
        raw_response: dict[str, Any] | None = None,
    ) -> None:
        self.external_post_id = external_post_id
        self.permalink = permalink
        self.raw_response = raw_response or {}


class BasePlatformPublisher:
    """Base class for platform publishing adapters."""

    def __init__(
        self,
        platform: str,
        encryption_service: EncryptionService,
    ) -> None:
        self.platform = platform
        self.encryption = encryption_service

    def _decrypt_token(self, encrypted_token_ref: str) -> str:
        """Decrypt an encrypted OAuth token reference."""
        return self.encryption.decrypt_token(encrypted_token_ref)

    def publish_video(self, encrypted_token_ref: str, **kwargs: Any) -> PlatformPublishResult:
        """Publish a video to the platform. Must be implemented by subclasses."""
        raise NotImplementedError


class MetaGraphPublisher(BasePlatformPublisher):
    """Instagram/Facebook publisher via Meta Graph API v19.0.

    Flow:
      1. POST /{account_id}/media  -> video upload container (returns container id)
      2. POST /{container_id}/media_publish -> publishes the container
    """

    GRAPH_VERSION = "v19.0"
    MEDIA_URL = "https://graph.facebook.com/{version}/{account_id}/media"
    PUBLISH_URL = "https://graph.facebook.com/{version}/{container_id}/media_publish"

    def publish_video(
        self,
        encrypted_token_ref: str,
        account_id: str,
        video_url: str,
        caption: str = "",
        **kwargs: Any,
    ) -> PlatformPublishResult:
        """Upload a video container and publish it on Instagram/Facebook.

        Requires an accessible video_url (publicly fetchable by Meta).
        """
        access_token = self._decrypt_token(encrypted_token_ref)

        # Step 1: Create video container
        media_url = self.MEDIA_URL.format(version=self.GRAPH_VERSION, account_id=account_id)
        payload = {
            "access_token": access_token,
            "video_url": video_url,
        }
        if caption:
            payload["caption"] = caption

        try:
            response = requests.post(media_url, data=payload, timeout=60)
            response.raise_for_status()
        except requests.RequestException as exc:
            status_code = getattr(exc.response, "status_code", None) if exc.response else None
            raise PlatformPublisherError(
                f"Failed to create media container on {self.platform}",
                self.platform,
                code="CONTAINER_CREATION_FAILED",
                status_code=status_code,
            ) from exc

        container_data = response.json()
        container_id = container_data.get("id")
        if not container_id:
            raise PlatformPublisherError(
                f"No container id in response from {self.platform}",
                self.platform,
                code="MISSING_CONTAINER_ID",
            )

        # Step 2: Publish the container
        publish_url = self.PUBLISH_URL.format(
            version=self.GRAPH_VERSION, container_id=container_id
        )
        publish_payload = {"access_token": access_token}

        try:
            response = requests.post(publish_url, data=publish_payload, timeout=60)
            response.raise_for_status()
        except requests.RequestException as exc:
            status_code = getattr(exc.response, "status_code", None) if exc.response else None
            raise PlatformPublisherError(
                f"Failed to publish media container on {self.platform}",
                self.platform,
                code="MEDIA_PUBLISH_FAILED",
                status_code=status_code,
            ) from exc

        data = response.json()
        external_post_id = data.get("id", container_id)

        return PlatformPublishResult(
            external_post_id=external_post_id,
            permalink=f"https://www.facebook.com/{external_post_id}",
            raw_response=data,
        )


class YouTubePublisher(BasePlatformPublisher):
    """YouTube publisher via YouTube Data API v3 (resumable upload)."""

    UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
    VIDEO_URL = "https://www.googleapis.com/youtube/v3/videos"

    def publish_video(
        self,
        encrypted_token_ref: str,
        account_id: str,
        video_url: str,
        title: str = "",
        description: str = "",
        privacy_status: str = "private",
        **kwargs: Any,
    ) -> PlatformPublishResult:
        """Upload a video to YouTube using a resumable upload session.

        video_url should point to an accessible video file fetched server-side.
        """
        access_token = self._decrypt_token(encrypted_token_ref)

        # Initiate resumable upload session
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/*",
        }
        body = {
            "snippet": {
                "title": title or "ClipYantra Upload",
                "description": description,
            },
            "status": {"privacyStatus": privacy_status},
        }
        params = {"part": "snippet,status"}

        try:
            session_response = requests.post(
                self.UPLOAD_URL,
                params=params,
                headers=headers,
                json=body,
                timeout=60,
            )
            session_response.raise_for_status()
        except requests.RequestException as exc:
            status_code = getattr(exc.response, "status_code", None) if exc.response else None
            raise PlatformPublisherError(
                "Failed to initiate YouTube resumable upload session",
                self.platform,
                code="UPLOAD_SESSION_FAILED",
                status_code=status_code,
            ) from exc

        upload_url = session_response.headers.get("X-Goog-Upload-URL")
        if not upload_url:
            raise PlatformPublisherError(
                "No upload URL returned by YouTube",
                self.platform,
                code="MISSING_UPLOAD_URL",
            )

        # Fetch the video content server-side and upload it
        try:
            video_response = requests.get(video_url, timeout=120)
            video_response.raise_for_status()
            video_bytes = video_response.content
        except requests.RequestException as exc:
            raise PlatformPublisherError(
                f"Failed to fetch video from {video_url}",
                self.platform,
                code="VIDEO_FETCH_FAILED",
            ) from exc

        upload_headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Length": str(len(video_bytes)),
            "X-Upload-Content-Type": "video/*",
            "X-Upload-Command": "upload, finalize",
        }

        try:
            upload_response = requests.post(
                upload_url,
                headers=upload_headers,
                data=video_bytes,
                timeout=120,
            )
            upload_response.raise_for_status()
        except requests.RequestException as exc:
            status_code = getattr(exc.response, "status_code", None) if exc.response else None
            raise PlatformPublisherError(
                "Failed to upload video bytes to YouTube",
                self.platform,
                code="VIDEO_UPLOAD_FAILED",
                status_code=status_code,
            ) from exc

        data = upload_response.json()
        external_post_id = data.get("id", "")

        # Fetch permalink
        permalink = f"https://www.youtube.com/watch?v={external_post_id}" if external_post_id else None

        return PlatformPublishResult(
            external_post_id=external_post_id,
            permalink=permalink,
            raw_response=data,
        )


class PlatformPublisherRegistry:
    """Registry of platform publishers by platform name."""

    def __init__(self, encryption_service: EncryptionService | None = None) -> None:
        self.encryption = encryption_service or EncryptionService()
        self._publishers: dict[str, BasePlatformPublisher] = {}

    def register(self, publisher: BasePlatformPublisher) -> None:
        self._publishers[publisher.platform] = publisher

    def get(self, platform: str) -> BasePlatformPublisher:
        if platform not in self._publishers:
            raise PlatformPublisherError(
                f"No platform publisher registered for platform: {platform}",
                platform,
                code="PROVIDER_NOT_FOUND",
            )
        return self._publishers[platform]

    def platforms(self) -> list[str]:
        return sorted(self._publishers.keys())


# Module-level registry singleton.
_publisher_registry: PlatformPublisherRegistry | None = None


def get_publisher_registry() -> PlatformPublisherRegistry:
    """Return the shared platform publisher registry."""
    global _publisher_registry
    if _publisher_registry is None:
        _publisher_registry = PlatformPublisherRegistry()
        _publisher_registry.register(MetaGraphPublisher("instagram", _publisher_registry.encryption))
        _publisher_registry.register(MetaGraphPublisher("facebook", _publisher_registry.encryption))
        _publisher_registry.register(YouTubePublisher("youtube", _publisher_registry.encryption))
    return _publisher_registry
