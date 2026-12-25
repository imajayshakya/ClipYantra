"""Unit tests for PUB-002 PlatformPublisher adapters."""

import base64
import json
from unittest.mock import MagicMock, patch

import pytest
import requests

from app.services.encryption_service import EncryptionService
from app.services.platform_publisher import (
    MetaGraphPublisher,
    PlatformPublisherError,
    PlatformPublishResult,
    YouTubePublisher,
    get_publisher_registry,
)


@pytest.fixture
def encryption():
    return EncryptionService(key_material=b"k" * 32)


def test_meta_graph_publisher_success(encryption):
    """Meta Graph publisher: container creation + publish both succeed."""
    token = encryption.encrypt_token("fake-access-token")
    publisher = MetaGraphPublisher("instagram", encryption)

    container_response = MagicMock()
    container_response.status_code = 200
    container_response.json.return_value = {"id": "container-123"}

    publish_response = MagicMock()
    publish_response.status_code = 200
    publish_response.json.return_value = {"id": "post-456"}

    with patch.object(requests, "post", side_effect=[container_response, publish_response]) as mock_post:
        result = publisher.publish_video(
            encrypted_token_ref=token,
            account_id="123456789",
            video_url="https://example.com/video.mp4",
            caption="Hello world",
        )

    assert result.external_post_id == "post-456"
    assert result.permalink == "https://www.facebook.com/post-456"

    # Verify two POST calls were made
    assert len(mock_post.call_args_list) == 2
    first_call = mock_post.call_args_list[0]
    assert "graph.facebook.com/v19.0/123456789/media" in first_call.args[0]
    assert first_call.kwargs["data"]["video_url"] == "https://example.com/video.mp4"
    assert first_call.kwargs["data"]["caption"] == "Hello world"


def test_meta_graph_publisher_container_failure(encryption):
    token = encryption.encrypt_token("fake-access-token")
    publisher = MetaGraphPublisher("instagram", encryption)

    error_response = MagicMock()
    error_response.status_code = 400
    error_response.text = "Bad request"

    http_error = requests.HTTPError(response=error_response)
    http_error.response = error_response

    with patch.object(requests, "post", side_effect=http_error):
        with pytest.raises(PlatformPublisherError) as exc:
            publisher.publish_video(
                encrypted_token_ref=token,
                account_id="123456789",
                video_url="https://example.com/video.mp4",
            )
        assert exc.value.code == "CONTAINER_CREATION_FAILED"
        assert exc.value.platform == "instagram"


def test_meta_graph_publisher_missing_container_id(encryption):
    token = encryption.encrypt_token("fake-access-token")
    publisher = MetaGraphPublisher("instagram", encryption)

    container_response = MagicMock()
    container_response.status_code = 200
    container_response.json.return_value = {}  # no id

    with patch.object(requests, "post", return_value=container_response):
        with pytest.raises(PlatformPublisherError) as exc:
            publisher.publish_video(
                encrypted_token_ref=token,
                account_id="123456789",
                video_url="https://example.com/video.mp4",
            )
        assert exc.value.code == "MISSING_CONTAINER_ID"


def test_youtube_publisher_success(encryption):
    token = encryption.encrypt_token("fake-access-token")
    publisher = YouTubePublisher("youtube", encryption)

    # Session initiation response
    session_response = MagicMock()
    session_response.status_code = 200
    session_response.headers = {"X-Goog-Upload-URL": "https://upload.example.com/upload"}

    # Video fetch response
    video_response = MagicMock()
    video_response.status_code = 200
    video_response.content = b"fake-video-bytes"

    # Final upload response
    upload_response = MagicMock()
    upload_response.status_code = 200
    upload_response.json.return_value = {"id": "yt-video-789"}

    with patch.object(
        requests,
        "post",
        side_effect=[session_response, upload_response],
    ) as mock_post, patch.object(requests, "get", return_value=video_response):
        result = publisher.publish_video(
            encrypted_token_ref=token,
            account_id="yt-channel-id",
            video_url="https://example.com/video.mp4",
            title="My Video",
            description="A cool video",
        )

    assert result.external_post_id == "yt-video-789"
    assert result.permalink == "https://www.youtube.com/watch?v=yt-video-789"

    assert len(mock_post.call_args_list) == 2
    first_call = mock_post.call_args_list[0]
    assert "www.googleapis.com/upload/youtube/v3/videos" in first_call.args[0]
    assert first_call.kwargs["headers"]["Authorization"] == "Bearer fake-access-token"


def test_youtube_publisher_missing_upload_url(encryption):
    token = encryption.encrypt_token("fake-access-token")
    publisher = YouTubePublisher("youtube", encryption)

    session_response = MagicMock()
    session_response.status_code = 200
    session_response.headers = {}  # no upload URL

    with patch.object(requests, "post", return_value=session_response):
        with pytest.raises(PlatformPublisherError) as exc:
            publisher.publish_video(
                encrypted_token_ref=token,
                account_id="yt-channel-id",
                video_url="https://example.com/video.mp4",
            )
        assert exc.value.code == "MISSING_UPLOAD_URL"


def test_youtube_publisher_video_fetch_failure(encryption):
    token = encryption.encrypt_token("fake-access-token")
    publisher = YouTubePublisher("youtube", encryption)

    session_response = MagicMock()
    session_response.status_code = 200
    session_response.headers = {"X-Goog-Upload-URL": "https://upload.example.com/upload"}

    with patch.object(requests, "post", return_value=session_response), patch.object(
        requests, "get", side_effect=requests.RequestException("network down")
    ):
        with pytest.raises(PlatformPublisherError) as exc:
            publisher.publish_video(
                encrypted_token_ref=token,
                account_id="yt-channel-id",
                video_url="https://example.com/video.mp4",
            )
        assert exc.value.code == "VIDEO_FETCH_FAILED"


def test_platform_publisher_registry(encryption):
    registry = get_publisher_registry()
    # Registry should have instagram, facebook, youtube registered
    platforms = registry.platforms()
    assert "instagram" in platforms
    assert "facebook" in platforms
    assert "youtube" in platforms

    instagram_pub = registry.get("instagram")
    assert instagram_pub.platform == "instagram"

    youtube_pub = registry.get("youtube")
    assert youtube_pub.platform == "youtube"

    with pytest.raises(PlatformPublisherError) as exc:
        registry.get("tiktok")
    assert exc.value.code == "PROVIDER_NOT_FOUND"
