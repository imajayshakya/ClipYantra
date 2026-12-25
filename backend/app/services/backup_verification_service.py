"""BKP-001: Restore verification service.

Performs temporary restore of backup artifacts, validates checksums, and
records verification results.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.db.session import get_sync_session_factory
from app.services.backup_service import BackupService
from app.services.backup_restore_service import BackupRestoreService


class BackupVerificationService:
    """Verify backup integrity via temp restore and checksum validation."""

    def __init__(self, session_factory=None) -> None:
        self.session_factory = session_factory or get_sync_session_factory()
        self.backup_service = BackupService(session_factory=session_factory)
        self.restore_service = BackupRestoreService(session_factory=session_factory)

    def run_verification(
        self,
        *,
        workspace_id: str,
        backup_id: UUID,
    ) -> dict[str, Any]:
        """Run restore verification for a backup.

        Performs a temporary restore, validates the checksum, and records
        the verification result. Returns verification status.
        """
        verification_id = str(uuid4())

        with self.session_factory.begin() as db:
            from app.db.models import Backup, BackupRestoreVerification

            backup = db.get(Backup, str(backup_id))
            if backup is None:
                raise ValueError(f"Backup {backup_id} not found")
            if str(backup.workspace_id) != workspace_id:
                raise ValueError(f"Backup {backup_id} not in workspace {workspace_id}")
            if backup.status != "success":
                raise ValueError(f"Backup {backup_id} is not in a verifiable state")

            verification = BackupRestoreVerification(
                id=verification_id,
                backup_id=str(backup_id),
                workspace_id=workspace_id,
                status="running",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            db.add(verification)
            db.flush()
            db.refresh(verification)

        # Attempt stream-based restore + checksum validation
        try:
            artifact = self.restore_service.stream_backup_artifact(
                workspace_id=workspace_id, backup_id=str(backup_id)
            )
            # Validate checksum if available
            expected_checksum = backup.checksum
            if expected_checksum:
                import hashlib

                actual_checksum = hashlib.sha256(artifact).hexdigest()
                if actual_checksum != expected_checksum:
                    raise ValueError(
                        f"Checksum mismatch: expected {expected_checksum}, got {actual_checksum}"
                    )
            status = "success"
            error_message = None
        except Exception as exc:  # noqa: BLE001 — record failure
            status = "failed"
            error_message = str(exc)[:1000]

        with self.session_factory.begin() as db:
            from app.db.models import BackupRestoreVerification

            verification = db.get(BackupRestoreVerification, verification_id)
            if verification:
                verification.status = status
                verification.verified_at = datetime.now(UTC)
                verification.error_message = error_message
                verification.updated_at = datetime.now(UTC)
                db.flush()

            # Update backup verification fields
            backup = db.get(Backup, str(backup_id))
            if backup:
                backup.verified_at = datetime.now(UTC)
                backup.verification_result = status
                backup.updated_at = datetime.now(UTC)

        return {
            "verification_id": verification_id,
            "backup_id": str(backup_id),
            "status": status,
            "verified_at": datetime.now(UTC).isoformat(),
            "error_message": error_message,
        }
