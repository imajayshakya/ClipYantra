"""Shared FFmpeg subprocess resource limits (ING-004 §8; CR-ING-004-STORAGE v1).

The enforcement environment is the Linux Docker worker, where a POSIX
``resource.setrlimit(RLIMIT_AS)`` preexec callable bounds each FFmpeg/FFprobe
child process. On Windows development machines the module returns ``None`` so
callers fall back to plain subprocess behaviour; the timeout limits still apply
there, but the memory ceiling is not enforceable and must be verified on the
worker platform before claiming this check passed.
"""

import sys
from collections.abc import Callable

try:
    import resource
except ImportError:  # POSIX-only module; absent on Windows.
    resource = None  # type: ignore[assignment]


def get_ffmpeg_preexec_fn(memory_limit_mb: int) -> Callable[[], None] | None:
    """Return a preexec callable applying RLIMIT_AS on POSIX, else ``None``.

    The callable is passed to ``subprocess.run``/``Popen`` as ``preexec_fn``;
    the child is killed by the OS once its address space exceeds the ceiling,
    surfacing as a nonzero exit (``CalledProcessError``/``RuntimeError``) in
    the parent — the observed over-limit outcome.
    """
    if sys.platform == "win32" or resource is None:
        return None

    def apply_limits() -> None:
        limit_bytes = memory_limit_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))

    return apply_limits
