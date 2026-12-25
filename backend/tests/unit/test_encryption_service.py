"""Unit tests for PUB-001 EncryptionService."""

import base64

import pytest

from app.services.encryption_service import EncryptionService


@pytest.fixture
def service():
    return EncryptionService()


def test_encrypt_decrypt_roundtrip(service):
    plaintext = "access-token-12345"
    encrypted = service.encrypt_token(plaintext)
    assert encrypted != plaintext
    assert service.decrypt_token(encrypted) == plaintext


def test_encrypted_output_is_base64(service):
    encrypted = service.encrypt_token("some-token")
    base64.b64decode(encrypted)


def test_different_keys_produce_different_ciphertext():
    a = EncryptionService(key_material=b"a" * 32)
    b = EncryptionService(key_material=b"b" * 32)
    assert a.encrypt_token("same-token") != b.encrypt_token("same-token")


def test_decrypt_invalid_blob_raises(service):
    with pytest.raises(Exception):
        service.decrypt_token("not-valid-base64!!!")
