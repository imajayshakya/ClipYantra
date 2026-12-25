"""SEC-001 unit tests: security audit service (event recording, redaction)."""

import pytest

from app.services.audit_logger import AuditLogger
from app.services.security_audit import (
    SecurityAuditService,
    redact_sensitive_data,
)


class TestRedactSensitiveData:
    def test_redacts_api_key(self):
        result = redact_sensitive_data({"api_key": "sk-123456", "name": "test"})
        assert result["api_key"] == "[REDACTED]"
        assert result["name"] == "test"

    def test_redacts_access_token(self):
        result = redact_sensitive_data({"access_token": "abc-def", "foo": "bar"})
        assert result["access_token"] == "[REDACTED]"

    def test_redacts_password(self):
        result = redact_sensitive_data({"password": "secret123"})
        assert result["password"] == "[REDACTED]"

    def test_redacts_authorization_header(self):
        result = redact_sensitive_data({"authorization": "Bearer token123"})
        assert result["authorization"] == "[REDACTED]"

    def test_redacts_client_secret(self):
        result = redact_sensitive_data({"client_secret": "mysecret"})
        assert result["client_secret"] == "[REDACTED]"

    def test_redacts_nested_dict(self):
        result = redact_sensitive_data(
            {"api_key": "sk-123", "nested": {"password": "pw", "safe": "ok"}}
        )
        assert result["api_key"] == "[REDACTED]"
        assert result["nested"]["password"] == "[REDACTED]"
        assert result["nested"]["safe"] == "ok"

    def test_redacts_token_in_string_value(self):
        result = redact_sensitive_data({"header": "Authorization: Bearer mytoken123"})
        # The regex redacts field+value pair; Bearer token value after [REDACTED] should not appear
        assert "[REDACTED]" in result["header"]
        assert "Bearer" not in result["header"]

    def test_does_not_redact_non_sensitive(self):
        result = redact_sensitive_data({"event": "login", "ip": "1.2.3.4"})
        assert result["event"] == "login"
        assert result["ip"] == "1.2.3.4"


class TestSecurityAuditService:
    class _FakeAuditLogger:
        def __init__(self):
            self.entries = []

        def log(self, *, workspace_id, actor_user_id, event_type, severity,
                ip_address, user_agent, endpoint, details):
            self.entries.append({
                "workspace_id": workspace_id,
                "actor_user_id": actor_user_id,
                "event_type": event_type,
                "severity": severity,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "endpoint": endpoint,
                "details": details,
            })

    def _make_service(self):
        fake_logger = self._FakeAuditLogger()
        return SecurityAuditService(audit_logger=fake_logger), fake_logger

    def test_record_auth_failure(self):
        service, logger = self._make_service()
        service.record_auth_failure(
            workspace_id="ws-1",
            actor_user_id="user-1",
            ip_address="10.0.0.1",
            user_agent="Mozilla/5.0",
            endpoint="/auth/login",
            details={"password": "secret"},
        )
        assert len(logger.entries) == 1
        entry = logger.entries[0]
        assert entry["event_type"] == "auth_failure"
        assert entry["severity"] == "warning"
        assert entry["workspace_id"] == "ws-1"
        assert entry["details"]["password"] == "[REDACTED]"

    def test_record_rate_limit_hit(self):
        service, logger = self._make_service()
        service.record_rate_limit_hit(
            workspace_id="ws-1",
            ip_address="10.0.0.2",
            endpoint="/api/v1/drafts",
        )
        entry = logger.entries[0]
        assert entry["event_type"] == "rate_limit_hit"
        assert entry["severity"] == "warning"
        assert entry["workspace_id"] == "ws-1"

    def test_record_suspicious_activity(self):
        service, logger = self._make_service()
        service.record_suspicious_activity(
            workspace_id="ws-1",
            ip_address="10.0.0.3",
            endpoint="/api/v1/admin",
            details={"api_key": "sk-live"},
        )
        entry = logger.entries[0]
        assert entry["event_type"] == "suspicious_activity"
        assert entry["severity"] == "error"
        assert entry["details"]["api_key"] == "[REDACTED]"

    def test_record_generic_event(self):
        service, logger = self._make_service()
        service.record_event(
            workspace_id="ws-1",
            event_type="login_success",
            severity="info",
            actor_user_id="user-1",
        )
        entry = logger.entries[0]
        assert entry["event_type"] == "login_success"
        assert entry["severity"] == "info"

    def test_redacts_sensitive_in_record_event(self):
        service, logger = self._make_service()
        service.record_event(
            workspace_id="ws-1",
            event_type="auth_failure",
            details={"access_token": "tok-123"},
        )
        entry = logger.entries[0]
        assert entry["details"]["access_token"] == "[REDACTED]"

    def test_workspace_isolation_in_entries(self):
        service, logger = self._make_service()
        service.record_auth_failure(workspace_id="ws-a", ip_address="1.1.1.1")
        service.record_auth_failure(workspace_id="ws-b", ip_address="2.2.2.2")
        assert logger.entries[0]["workspace_id"] == "ws-a"
        assert logger.entries[1]["workspace_id"] == "ws-b"
