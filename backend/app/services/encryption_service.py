"""PUB-001 Encryption service for OAuth token references.

Provides AES-GCM authenticated encryption for token references at rest.
The encryption key is loaded from the PUBLISHING_ENCRYPTION_KEY environment
variable (or derived from the application secret key as a fallback).
"""

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import get_settings


class EncryptionService:
    """Encrypts and decrypts OAuth token references at rest.

    Uses AES-GCM with a 256-bit key derived from the configured encryption
    secret. Each encryption operation uses a fresh 96-bit nonce prepended
    to the ciphertext.
    """

    def __init__(self, key_material: bytes | None = None) -> None:
        if key_material is None:
            settings = get_settings()
            secret = settings.secret_key.encode("utf-8")
            # Derive a fixed 256-bit encryption key from the app secret
            kdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,
                salt=None,
                info=b"clipyantra-publishing-encryption-v1",
            )
            key_material = kdf.derive(secret)
        self._aesgcm = AESGCM(key_material)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt a plaintext string and return a nonce||ciphertext blob.

        The returned value is a base64-encoded string containing the 12-byte
        nonce followed by the AES-GCM ciphertext (including the 16-byte tag).
        No plaintext is ever persisted.
        """
        import base64
        import os

        nonce = os.urandom(12)
        ciphertext = self._aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        blob = nonce + ciphertext
        return base64.b64encode(blob).decode("ascii")

    def decrypt(self, encrypted_ref: str) -> str:
        """Decrypt an encrypted token reference back to plaintext.

        Raises ValueError if the reference cannot be decrypted (e.g. tampered
        or corrupted data).
        """
        import base64

        blob = base64.b64decode(encrypted_ref.encode("ascii"))
        nonce = blob[:12]
        ciphertext = blob[12:]
        try:
            plaintext = self._aesgcm.decrypt(nonce, ciphertext, None)
        except InvalidTag as exc:
            raise ValueError("Invalid or tampered encrypted token reference") from exc
        return plaintext.decode("utf-8")

    def encrypt_token(self, token: str) -> str:
        """Public alias for encrypting an OAuth access token."""
        return self.encrypt(token)

    def decrypt_token(self, encrypted_ref: str) -> str:
        """Public alias for decrypting an OAuth access token reference."""
        return self.decrypt(encrypted_ref)


# Module-level singleton for use across the application.
_encryption_service: EncryptionService | None = None


def get_encryption_service() -> EncryptionService:
    """Return a shared EncryptionService instance."""
    global _encryption_service
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    return _encryption_service
