"""Unit tests for FFmpeg subprocess limits helper (POSIX resource.setrlimit preexec)."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from app.services.subprocess_limits import get_ffmpeg_preexec_fn


class TestFFmpegSubprocessLimits:
    """Tests for the subprocess limits helper module."""

    def test_module_exists_and_exports_get_ffmpeg_preexec_fn(self):
        """Helper module should exist and export the expected function."""
        from app.services import subprocess_limits

        assert hasattr(subprocess_limits, "get_ffmpeg_preexec_fn")
        assert callable(subprocess_limits.get_ffmpeg_preexec_fn)

    @pytest.mark.skipif(sys.platform == "win32", reason="resource.setrlimit is POSIX-only")
    def test_get_ffmpeg_preexec_fn_returns_callable_on_posix(self):
        """On POSIX, should return a callable that sets RLIMIT_AS."""
        preexec_fn = get_ffmpeg_preexec_fn(memory_limit_mb=2048)
        assert callable(preexec_fn)
        # The returned function should be callable without arguments
        # (it's used as preexec_fn in subprocess.run)

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows-specific test")
    def test_get_ffmpeg_preexec_fn_returns_none_on_windows(self):
        """On Windows, should return None since resource.setrlimit is unavailable."""
        preexec_fn = get_ffmpeg_preexec_fn(memory_limit_mb=2048)
        assert preexec_fn is None

    def test_get_ffmpeg_preexec_fn_accepts_memory_limit_mb(self):
        """Should accept memory_limit_mb parameter and use it in the closure."""
        # Just verify the function accepts the parameter without error
        # The actual resource.setrlimit behavior is tested in integration tests
        preexec_fn = get_ffmpeg_preexec_fn(memory_limit_mb=1024)
        if sys.platform != "win32":
            assert callable(preexec_fn)
        else:
            assert preexec_fn is None

    def test_get_ffmpeg_preexec_fn_handles_zero_memory_limit(self):
        """Should handle edge case of very low memory limit (validation is in settings)."""
        # The helper itself doesn't validate; settings does (ge=1)
        # This just ensures no crash on low values
        preexec_fn = get_ffmpeg_preexec_fn(memory_limit_mb=1)
        if sys.platform != "win32":
            assert callable(preexec_fn)
        else:
            assert preexec_fn is None

    @patch("app.services.subprocess_limits.resource")
    def test_preexec_fn_closes_over_memory_limit(self, mock_resource: MagicMock):
        """The returned preexec_fn should close over the memory_limit_mb value."""
        # This test mocks resource to verify the closure captures the value
        import app.services.subprocess_limits as sl

        # Re-import to get fresh module with mock
        if sys.platform != "win32":
            preexec_fn = sl.get_ffmpeg_preexec_fn(memory_limit_mb=512)
            if preexec_fn:
                # Call it to trigger the resource.setrlimit call
                preexec_fn()
                # Verify RLIMIT_AS was set with 512 MB in bytes
                mock_resource.setrlimit.assert_called_once()
                args = mock_resource.setrlimit.call_args[0]
                assert args[0] == mock_resource.RLIMIT_AS
                assert args[1][0] == 512 * 1024 * 1024  # soft limit
                assert args[1][1] == 512 * 1024 * 1024  # hard limit
