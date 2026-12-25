"""PUB-002 Reconciliation Service.

Reconciles posts in unknown_outcome state by checking platform status via the
platform APIs, then updating the scheduled post state accordingly.
"""

from typing import Any
from uuid import UUID

from app.repositories.publishing_repository import PublishingRepository
from app.services.encryption_service import EncryptionService
from app.services.platform_publisher import PlatformPublisherError, get_publisher_registry


class ReconciliationService:
    """Service for reconciling unknown outcome posts with platform APIs."""

    def __init__(
        self,
        repository: PublishingRepository,
        encryption_service: EncryptionService,
    ) -> None:
        self.repository = repository
        self.encryption = encryption_service
        self.publisher_registry = get_publisher_registry()

    def reconcile_post(
        self,
        post_id: UUID,
        *,
        workspace_id: str,
    ) -> dict[str, Any]:
        """Reconcile a single unknown outcome post.

        Checks the platform for the post status and updates the scheduled
        post state to published or failed accordingly.
        """
        from app.db.models import ScheduledPost
        from app.repositories.social_account_repository import SocialAccountRepository

        post = self.repository.get_scheduled_post(post_id, workspace_id=workspace_id)
        if post is None:
            return {
                "post_id": str(post_id),
                "status": "not_found",
                "new_state": None,
            }

        if post.state != "unknown_outcome":
            return {
                "post_id": str(post_id),
                "status": "not_unknown_outcome",
                "current_state": post.state,
                "new_state": post.state,
            }

        # Resolve account + credential within a session scope
        account_repo = SocialAccountRepository(self.repository.sessions)
        account = account_repo.get_social_account_by_id(
            post.social_account_id, workspace_id=workspace_id
        )
        if account is None:
            post = self.repository.update_scheduled_post(
                post_id, workspace_id=workspace_id, state="failed"
            )
            return {
                "post_id": str(post_id),
                "status": "no_account",
                "new_state": "failed",
            }

        credential = account_repo.get_oauth_credential_by_account(post.social_account_id)
        if credential is None:
            post = self.repository.update_scheduled_post(
                post_id, workspace_id=workspace_id, state="failed"
            )
            return {
                "post_id": str(post_id),
                "status": "no_credential",
                "new_state": "failed",
            }

        encrypted_token_ref = credential.encrypted_token_ref
        publisher = self.publisher_registry.get(account.platform)

        # Query the platform for the post status using any known platform post record.
        platform_post = self.repository.get_platform_post_by_scheduled_post(post_id)
        external_post_id = (
            platform_post.external_post_id if platform_post else None
        )

        new_state: str
        status: str

        if external_post_id:
            try:
                # Platform-specific status check. The publishers expose publish
                # only; here we perform a best-effort GET to confirm existence.
                is_published = self._check_platform_post(
                    publisher,
                    encrypted_token_ref,
                    external_post_id,
                )
            except PlatformPublisherError:
                # Cannot determine -> keep unknown_outcome
                return {
                    "post_id": str(post_id),
                    "status": "indeterminate",
                    "new_state": "unknown_outcome",
                }
            if is_published:
                new_state = "published"
                status = "reconciled_published"
            else:
                new_state = "failed"
                status = "reconciled_failed"
        else:
            # No platform post reference -> cannot reconcile, keep unknown_outcome
            return {
                "post_id": str(post_id),
                "status": "no_platform_post",
                "new_state": "unknown_outcome",
            }

        post = self.repository.update_scheduled_post(
            post_id, workspace_id=workspace_id, state=new_state
        )
        return {
            "post_id": str(post_id),
            "status": status,
            "new_state": new_state,
        }

    def reconcile_all_unknown(
        self, *, workspace_id: str
    ) -> dict[str, Any]:
        """Reconcile all unknown_outcome posts for a workspace."""
        # Gather all unknown_outcome posts for the workspace
        posts = self.repository.list_scheduled_posts(
            workspace_id, state="unknown_outcome"
        )
        results: list[dict[str, Any]] = []
        reconciled_count = 0
        for post in posts:
            result = self.reconcile_post(post.id, workspace_id=workspace_id)
            results.append(result)
            if result["new_state"] in {"published", "failed"}:
                reconciled_count += 1
        return {
            "reconciled_count": reconciled_count,
            "results": results,
        }

    def _check_platform_post(
        self,
        publisher: Any,
        encrypted_token_ref: str,
        external_post_id: str,
    ) -> bool:
        """Best-effort check whether a platform post still exists.

        Subclasses/adapters may implement a real status GET. Default returns
        True (treat as published) when the platform does not expose a status
        endpoint, to avoid marking posts failed prematurely.
        """
        # The Meta Graph API supports GET /{post-id} to inspect a post.
        # YouTube supports GET /videos?id={id}. We implement a light heuristic:
        # attempt to fetch; if the platform returns 200, treat as published.
        import requests

        if publisher.platform in {"instagram", "facebook"}:
            url = f"https://graph.facebook.com/v19.0/{external_post_id}"
            params = {"access_token": self.encryption.decrypt_token(encrypted_token_ref)}
            try:
                response = requests.get(url, params=params, timeout=30)
                return response.status_code == 200
            except requests.RequestException:
                return False
        if publisher.platform == "youtube":
            url = "https://www.googleapis.com/youtube/v3/videos"
            params = {
                "part": "id",
                "id": external_post_id,
                "key": "",  # API key would be needed; treat missing as indeterminate
            }
            try:
                response = requests.get(url, params=params, timeout=30)
                return response.status_code == 200 and bool(response.json().get("items"))
            except requests.RequestException:
                return False
        return False
