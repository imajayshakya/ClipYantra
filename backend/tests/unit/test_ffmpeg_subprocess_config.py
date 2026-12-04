"""Configuration tests for ING-004 FFmpeg resource limits."""

import pytest

from app.core.config import load_settings


class TestFFmpegSubprocessLimitSettings:
    """Test FFmpeg limit defaults, overrides, and validation."""

    def test_ffmpeg_detection_timeout_seconds_default_and_override(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        """ffmpeg_detection_timeout_seconds: default 300, ge=1, overridable via env."""
        # Default
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_detection_timeout_seconds == 300

        # Override via env var
        monkeypatch.setenv("FFMPEG_DETECTION_TIMEOUT_SECONDS", "600")
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_detection_timeout_seconds == 600

        # Uppercase alias works
        assert settings.FFMPEG_DETECTION_TIMEOUT_SECONDS == 600

    def test_ffmpeg_keyframe_timeout_seconds_default_and_override(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        """ffmpeg_keyframe_timeout_seconds: default 60, ge=1, overridable via env."""
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_keyframe_timeout_seconds == 60

        monkeypatch.setenv("FFMPEG_KEYFRAME_TIMEOUT_SECONDS", "120")
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_keyframe_timeout_seconds == 120

        assert settings.FFMPEG_KEYFRAME_TIMEOUT_SECONDS == 120

    def test_ffmpeg_probe_timeout_seconds_default_and_override(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        """ffmpeg_probe_timeout_seconds: default 30, ge=1, overridable via env."""
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_probe_timeout_seconds == 30

        monkeypatch.setenv("FFMPEG_PROBE_TIMEOUT_SECONDS", "45")
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_probe_timeout_seconds == 45

        assert settings.FFMPEG_PROBE_TIMEOUT_SECONDS == 45

    def test_ffmpeg_memory_limit_mb_default_and_override(self, monkeypatch: pytest.MonkeyPatch):
        """ffmpeg_memory_limit_mb: default 2048, ge=1, overridable via env."""
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_memory_limit_mb == 2048

        monkeypatch.setenv("FFMPEG_MEMORY_LIMIT_MB", "4096")
        settings = load_settings(env_file=None)
        assert settings.ffmpeg_memory_limit_mb == 4096

        assert settings.FFMPEG_MEMORY_LIMIT_MB == 4096

    def test_ffmpeg_detection_timeout_seconds_rejects_zero(self, monkeypatch: pytest.MonkeyPatch):
        """ge=1 validation rejects 0 for detection timeout."""
        monkeypatch.setenv("FFMPEG_DETECTION_TIMEOUT_SECONDS", "0")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        # pydantic ValidationError or our ConfigurationError
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_detection_timeout_seconds_rejects_negative(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        """ge=1 validation rejects negative for detection timeout."""
        monkeypatch.setenv("FFMPEG_DETECTION_TIMEOUT_SECONDS", "-1")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_keyframe_timeout_seconds_rejects_zero(self, monkeypatch: pytest.MonkeyPatch):
        """ge=1 validation rejects 0 for keyframe timeout."""
        monkeypatch.setenv("FFMPEG_KEYFRAME_TIMEOUT_SECONDS", "0")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_keyframe_timeout_seconds_rejects_negative(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        """ge=1 validation rejects negative for keyframe timeout."""
        monkeypatch.setenv("FFMPEG_KEYFRAME_TIMEOUT_SECONDS", "-5")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_probe_timeout_seconds_rejects_zero(self, monkeypatch: pytest.MonkeyPatch):
        """ge=1 validation rejects 0 for probe timeout."""
        monkeypatch.setenv("FFMPEG_PROBE_TIMEOUT_SECONDS", "0")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_probe_timeout_seconds_rejects_negative(self, monkeypatch: pytest.MonkeyPatch):
        """ge=1 validation rejects negative for probe timeout."""
        monkeypatch.setenv("FFMPEG_PROBE_TIMEOUT_SECONDS", "-10")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_memory_limit_mb_rejects_zero(self, monkeypatch: pytest.MonkeyPatch):
        """ge=1 validation rejects 0 for memory limit."""
        monkeypatch.setenv("FFMPEG_MEMORY_LIMIT_MB", "0")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_ffmpeg_memory_limit_mb_rejects_negative(self, monkeypatch: pytest.MonkeyPatch):
        """ge=1 validation rejects negative for memory limit."""
        monkeypatch.setenv("FFMPEG_MEMORY_LIMIT_MB", "-100")
        with pytest.raises(Exception) as exc_info:
            load_settings(env_file=None)
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_all_four_settings_exist_with_correct_defaults(self):
        """Verify all four settings exist with their exact documented defaults."""
        settings = load_settings(env_file=None)

        assert hasattr(settings, "ffmpeg_detection_timeout_seconds")
        assert settings.ffmpeg_detection_timeout_seconds == 300

        assert hasattr(settings, "ffmpeg_keyframe_timeout_seconds")
        assert settings.ffmpeg_keyframe_timeout_seconds == 60

        assert hasattr(settings, "ffmpeg_probe_timeout_seconds")
        assert settings.ffmpeg_probe_timeout_seconds == 30

        assert hasattr(settings, "ffmpeg_memory_limit_mb")
        assert settings.ffmpeg_memory_limit_mb == 2048

    def test_all_four_settings_have_uppercase_aliases(self):
        """Verify UPPERCASE property aliases exist for all four settings."""
        settings = load_settings(env_file=None)

        assert settings.FFMPEG_DETECTION_TIMEOUT_SECONDS == 300
        assert settings.FFMPEG_KEYFRAME_TIMEOUT_SECONDS == 60
        assert settings.FFMPEG_PROBE_TIMEOUT_SECONDS == 30
        assert settings.FFMPEG_MEMORY_LIMIT_MB == 2048

    def test_settings_overridable_via_kwargs_like_existing_tests(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        """Settings should support the integration-test model_copy pattern."""
        base_settings = load_settings(env_file=None)

        # This is the pattern used in integration/conftest.py seeded fixture
        updated_settings = base_settings.model_copy(
            update={
                "ffmpeg_detection_timeout_seconds": 5,
                "ffmpeg_keyframe_timeout_seconds": 3,
                "ffmpeg_probe_timeout_seconds": 2,
                "ffmpeg_memory_limit_mb": 1,
            }
        )

        assert updated_settings.ffmpeg_detection_timeout_seconds == 5
        assert updated_settings.ffmpeg_keyframe_timeout_seconds == 3
        assert updated_settings.ffmpeg_probe_timeout_seconds == 2
        assert updated_settings.ffmpeg_memory_limit_mb == 1
