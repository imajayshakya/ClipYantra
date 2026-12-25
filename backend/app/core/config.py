"""ClipYantra Configuration Settings."""

import re
from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(ValueError):
    """Raised when configuration is invalid or malformed."""

    pass


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,  # Allow case-insensitive env vars
        extra="ignore",
    )

    # Application
    project_name: str = "ClipYantra"
    version: str = "0.1.0"
    description: str = "ClipYantra Backend API for video processing and publishing"
    app_env: str = "disabled"
    debug: bool = True
    workspace_timezone: str = "Asia/Kolkata"

    # API
    api_v1_str: str = "/api/v1"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4

    # CORS
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins",
    )

    # Database
    database_url: SecretStr | None = None
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_pool_timeout: int = 30

    # Redis
    redis_url: SecretStr | None = None
    redis_max_connections: int = 50

    # Security
    secret_key: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT tokens",
        repr=False,
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0, le=60)
    refresh_token_expire_days: int = 7
    auth_token_issuer: str = "clipyantra-local"
    auth_token_audience: str = "clipyantra-api"
    bootstrap_owner_email: str | None = None
    bootstrap_owner_password: str | None = Field(default=None, repr=False)

    @model_validator(mode="after")
    def validate_authentication_configuration(self) -> "Settings":
        if self.app_env.lower() == "production":
            if (
                self.secret_key == "your-secret-key-change-in-production"
                or len(self.secret_key) < 32
            ):
                raise ValueError(
                    "Production authentication requires a non-default secret "
                    "of at least 32 characters"
                )
            if self.bootstrap_owner_email or self.bootstrap_owner_password:
                raise ValueError("Development owner bootstrap is forbidden in production")
        return self

    # Storage
    storage_backend: str = Field(
        default="local",
        description="Storage backend: local, s3, gcs, azure",
    )
    local_storage_path: str = "./storage"
    storage_local_root: str = "./storage"  # Alias for local_storage_path
    s3_bucket: str | None = None
    s3_region: str | None = None
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_endpoint_url: str | None = None

    # App metadata
    app_name: str = "ClipYantra"

    # Celery
    celery_broker_url: str = Field(
        default="redis://localhost:6379/1",
        description="Celery broker URL",
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/2",
        description="Celery result backend URL",
    )
    celery_task_track_started: bool = True
    celery_task_time_limit: int = 3600

    # Media Processing
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    max_file_size_mb: int = 5000
    allowed_video_codecs: list[str] = Field(
        default=["h264", "hevc", "vp9", "av1"],
        description="Allowed video codecs",
    )
    allowed_audio_codecs: list[str] = Field(
        default=["aac", "mp3", "opus", "flac"],
        description="Allowed audio codecs",
    )
    allowed_containers: list[str] = Field(
        default=["mp4", "mov", "webm", "mkv"],
        description="Allowed container formats",
    )

    # Transcription (ING-003)
    transcription_routing_policy: str = "local_first"
    whisperx_model: str = "large-v3"
    whisperx_device: str = "auto"
    deepgram_api_key: str | None = None
    deepgram_model: str = "nova-2"
    groq_api_key: str | None = None
    groq_model: str = "whisper-large-v3"
    openai_api_key: str | None = None
    openai_whisper_model: str = "whisper-1"
    nvidia_nim_base_url: str | None = None
    nvidia_nim_model: str = "parakeet-rnnt-1.1b"
    nvidia_nim_api_key: str | None = None

    # Provider Evaluation (PROC-001-LIVE-01)
    gemini_api_key: str | None = None
    gemini_model_id: str = "gemini-4-hydrogen"
    openai_api_key: str | None = None  # For evaluation (different from whisper)
    openai_model_id: str = "gpt-4o-mini"
    default_eval_provider: str = "gemini-4-hydrogen"
    default_story_generation_provider: str = "gemini-4-hydrogen"

    # NVIDIA API Catalog (PROC-001-AI-EVAL) - distinct from NVIDIA_NIM_* (transcription)
    nvidia_api_catalog_api_key: str | None = None
    nvidia_api_catalog_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_api_catalog_model_id: str = "nvidia/nemotron-nano-12b-v2-vl"
    nvidia_api_catalog_timeout_seconds: int = 60
    nvidia_api_catalog_max_retries: int = 3

    # Custom Provider Integration (PROC-001-CUSTOM) - user-configured OpenAI-compatible endpoint
    custom_api_key: str | None = None
    custom_api_endpoint: str = "https://api.openai.com/v1"
    custom_model_id: str = "custom-model"
    custom_api_timeout_seconds: int = 60
    custom_api_max_retries: int = 3

    # Multi-Source Provider Evaluation (PROC-001-LIVE-02)
    # Azure OpenAI
    azure_openai_endpoint: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_api_version: str = "2024-12-01-preview"
    azure_openai_deployment_name: str | None = None  # Required: Azure deployment name
    # Google Cloud Vertex AI (Gemini)
    google_cloud_project: str | None = None
    google_cloud_location: str = "us-central1"
    google_application_credentials: str | None = None  # Path to service account JSON

    # AI-STORY-STUDIO-FOUNDATION-v1: Story Generation
    story_generation_default_provider: str = "gemini-4-hydrogen"
    story_generation_default_model: str = "gemini-4-hydrogen"
    story_generation_max_tokens: int = 8192
    story_generation_temperature: float = 0.7
    story_generation_top_p: float = 0.9
    story_generation_timeout_seconds: int = 120
    story_generation_max_retries: int = 3

    # CLIP-STUDIO-001: Editor Configuration
    editor_autosave_interval_seconds: int = Field(
        default=5,
        ge=1,
        le=60,
        description="Autosave debounce interval in seconds",
    )
    editor_max_versions: int = Field(
        default=100,
        ge=10,
        le=1000,
        description="Maximum versions to retain per draft",
    )
    editor_undo_stack_size: int = Field(
        default=50,
        ge=10,
        le=200,
        description="Maximum undo/redo stack size",
    )
    editor_timeline_max_tracks: int = Field(
        default=20,
        ge=1,
        le=50,
        description="Maximum tracks per timeline",
    )
    editor_timeline_max_clips_per_track: int = Field(
        default=500,
        ge=10,
        le=5000,
        description="Maximum clips per track",
    )

    # Audio Extraction
    audio_sample_rate: int = 16000
    audio_channels: int = 1
    chunk_duration_seconds: int = 1800  # 30 minutes
    chunk_overlap_seconds: int = 30

    # Scene Detection (ING-004)
    scene_default_threshold: float = Field(
        default=0.3,
        ge=0.1,
        le=1.0,
        description="Default scene detection threshold (0.1-1.0)",
    )
    scene_min_duration_ms: int = Field(
        default=1000,
        ge=500,
        description="Minimum scene duration in milliseconds",
    )
    keyframe_default_format: str = Field(
        default="jpeg",
        description="Default keyframe format (jpeg or png)",
    )
    keyframe_default_quality: int = Field(
        default=80,
        ge=50,
        le=100,
        description="Default keyframe quality (50-100)",
    )
    keyframe_url_ttl_seconds: int = Field(default=300, ge=1)
    keyframe_signing_key: SecretStr | None = None

    # FFmpeg subprocess resource limits (ING-004 §8; CR-ING-004-STORAGE v1)
    ffmpeg_detection_timeout_seconds: int = Field(
        default=300,
        ge=1,
        description="Timeout for the ffmpeg scene-detection subprocess",
    )
    ffmpeg_keyframe_timeout_seconds: int = Field(
        default=60,
        ge=1,
        description="Timeout for the ffmpeg keyframe-extraction subprocess",
    )
    ffmpeg_probe_timeout_seconds: int = Field(
        default=30,
        ge=1,
        description="Timeout for ffprobe metadata subprocesses",
    )
    ffmpeg_memory_limit_mb: int = Field(
        default=2048,
        ge=1,
        description="POSIX RLIMIT_AS ceiling per ffmpeg/ffprobe subprocess (no-op on Windows)",
    )

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"
    log_file: str | None = None

    # Monitoring (MON-001)
    sentry_dsn: str | None = None
    prometheus_metrics_enabled: bool = True
    metrics_endpoint_path: str = Field(
        default="/api/v1/metrics",
        description="Path for Prometheus metrics exposition",
    )
    health_endpoint_path: str = Field(
        default="/api/v1/health",
        description="Path for combined liveness + readiness health check",
    )
    alert_evaluation_interval_seconds: int = Field(
        default=60,
        ge=10,
        description="Interval in seconds between alert rule evaluations",
    )
    alert_error_rate_threshold_percent: float = Field(
        default=5.0,
        ge=0,
        description="Error rate threshold percentage over 5 minutes (critical)",
    )
    alert_queue_backlog_threshold: int = Field(
        default=100,
        ge=0,
        description="Celery queue depth threshold (warning)",
    )
    alert_failed_job_rate_threshold_percent: float = Field(
        default=10.0,
        ge=0,
        description="Failed job rate threshold percentage over 15 minutes (critical)",
    )
    alert_storage_usage_threshold_percent: float = Field(
        default=85.0,
        ge=0,
        le=100,
        description="Storage usage threshold percentage of capacity (warning)",
    )
    alert_db_pool_exhaustion_threshold_percent: float = Field(
        default=90.0,
        ge=0,
        le=100,
        description="DB connection pool usage threshold percentage (critical)",
    )
    alert_provider_outage_minutes: int = Field(
        default=5,
        ge=1,
        description="Minutes of provider unreachability before outage alert (critical)",
    )

    # Property aliases for uppercase access (backward compatibility)
    @property
    def PROJECT_NAME(self) -> str:
        return self.project_name

    @property
    def VERSION(self) -> str:
        return self.version

    @property
    def DESCRIPTION(self) -> str:
        return self.description

    @property
    def APP_ENV(self) -> str:
        return self.app_env

    @property
    def DEBUG(self) -> bool:
        return self.debug

    @property
    def WORKSPACE_TIMEZONE(self) -> str:
        return self.workspace_timezone

    @property
    def API_V1_STR(self) -> str:
        return self.api_v1_str

    @property
    def API_HOST(self) -> str:
        return self.api_host

    @property
    def API_PORT(self) -> int:
        return self.api_port

    @property
    def API_WORKERS(self) -> int:
        return self.api_workers

    @property
    def CORS_ORIGINS(self) -> list[str]:
        return self.cors_origins

    @property
    def DATABASE_URL(self) -> SecretStr | None:
        return self.database_url

    @property
    def DATABASE_POOL_SIZE(self) -> int:
        return self.database_pool_size

    @property
    def DATABASE_MAX_OVERFLOW(self) -> int:
        return self.database_max_overflow

    @property
    def DATABASE_POOL_TIMEOUT(self) -> int:
        return self.database_pool_timeout

    @property
    def REDIS_URL(self) -> SecretStr | None:
        return self.redis_url

    @property
    def REDIS_MAX_CONNECTIONS(self) -> int:
        return self.redis_max_connections

    @property
    def SECRET_KEY(self) -> str:
        return self.secret_key

    @property
    def ALGORITHM(self) -> str:
        return self.algorithm

    @property
    def ACCESS_TOKEN_EXPIRE_MINUTES(self) -> int:
        return self.access_token_expire_minutes

    @property
    def REFRESH_TOKEN_EXPIRE_DAYS(self) -> int:
        return self.refresh_token_expire_days

    @property
    def STORAGE_BACKEND(self) -> str:
        return self.storage_backend

    @property
    def LOCAL_STORAGE_PATH(self) -> str:
        return self.local_storage_path

    @property
    def S3_BUCKET(self) -> str | None:
        return self.s3_bucket

    @property
    def S3_REGION(self) -> str | None:
        return self.s3_region

    @property
    def S3_ACCESS_KEY(self) -> str | None:
        return self.s3_access_key

    @property
    def S3_SECRET_KEY(self) -> str | None:
        return self.s3_secret_key

    @property
    def S3_ENDPOINT_URL(self) -> str | None:
        return self.s3_endpoint_url

    @property
    def CELERY_BROKER_URL(self) -> str:
        return self.celery_broker_url

    @property
    def CELERY_RESULT_BACKEND(self) -> str:
        return self.celery_result_backend

    @property
    def CELERY_TASK_TRACK_STARTED(self) -> bool:
        return self.celery_task_track_started

    @property
    def CELERY_TASK_TIME_LIMIT(self) -> int:
        return self.celery_task_time_limit

    @property
    def FFMPEG_PATH(self) -> str:
        return self.ffmpeg_path

    @property
    def FFPROBE_PATH(self) -> str:
        return self.ffprobe_path

    @property
    def MAX_FILE_SIZE_MB(self) -> int:
        return self.max_file_size_mb

    @property
    def ALLOWED_VIDEO_CODECS(self) -> list[str]:
        return self.allowed_video_codecs

    @property
    def ALLOWED_AUDIO_CODECS(self) -> list[str]:
        return self.allowed_audio_codecs

    @property
    def ALLOWED_CONTAINERS(self) -> list[str]:
        return self.allowed_containers

    @property
    def LOG_LEVEL(self) -> str:
        return self.log_level

    @property
    def LOG_FORMAT(self) -> str:
        return self.log_format

    @property
    def LOG_FILE(self) -> str | None:
        return self.log_file

    @property
    def STORAGE_LOCAL_ROOT(self) -> str:
        return self.storage_local_root

    @property
    def APP_NAME(self) -> str:
        return self.app_name

    @property
    def SENTRY_DSN(self) -> str | None:
        return self.sentry_dsn

    @property
    def PROMETHEUS_METRICS_ENABLED(self) -> bool:
        return self.prometheus_metrics_enabled

    @property
    def METRICS_ENDPOINT_PATH(self) -> str:
        return self.metrics_endpoint_path

    @property
    def HEALTH_ENDPOINT_PATH(self) -> str:
        return self.health_endpoint_path

    @property
    def ALERT_EVALUATION_INTERVAL_SECONDS(self) -> int:
        return self.alert_evaluation_interval_seconds

    @property
    def ALERT_ERROR_RATE_THRESHOLD_PERCENT(self) -> float:
        return self.alert_error_rate_threshold_percent

    @property
    def ALERT_QUEUE_BACKLOG_THRESHOLD(self) -> int:
        return self.alert_queue_backlog_threshold

    @property
    def ALERT_FAILED_JOB_RATE_THRESHOLD_PERCENT(self) -> float:
        return self.alert_failed_job_rate_threshold_percent

    @property
    def ALERT_STORAGE_USAGE_THRESHOLD_PERCENT(self) -> float:
        return self.alert_storage_usage_threshold_percent

    @property
    def ALERT_DB_POOL_EXHAUSTION_THRESHOLD_PERCENT(self) -> float:
        return self.alert_db_pool_exhaustion_threshold_percent

    @property
    def ALERT_PROVIDER_OUTAGE_MINUTES(self) -> int:
        return self.alert_provider_outage_minutes

    # Transcription properties (ING-003)
    @property
    def TRANSCRIPTION_ROUTING_POLICY(self) -> str:
        return self.transcription_routing_policy

    @property
    def WHISPERX_MODEL(self) -> str:
        return self.whisperx_model

    @property
    def WHISPERX_DEVICE(self) -> str:
        return self.whisperx_device

    @property
    def DEEPGRAM_API_KEY(self) -> str | None:
        return self.deepgram_api_key

    @property
    def DEEPGRAM_MODEL(self) -> str:
        return self.deepgram_model

    @property
    def GROQ_API_KEY(self) -> str | None:
        return self.groq_api_key

    @property
    def GROQ_MODEL(self) -> str:
        return self.groq_model

    @property
    def OPENAI_API_KEY(self) -> str | None:
        return self.openai_api_key

    @property
    def OPENAI_WHISPER_MODEL(self) -> str:
        return self.openai_whisper_model

    @property
    def NVIDIA_NIM_BASE_URL(self) -> str | None:
        return self.nvidia_nim_base_url

    @property
    def NVIDIA_NIM_MODEL(self) -> str:
        return self.nvidia_nim_model

    @property
    def NVIDIA_NIM_API_KEY(self) -> str | None:
        return self.nvidia_nim_api_key

    @property
    def AUDIO_SAMPLE_RATE(self) -> int:
        return self.audio_sample_rate

    @property
    def AUDIO_CHANNELS(self) -> int:
        return self.audio_channels

    @property
    def CHUNK_DURATION_SECONDS(self) -> int:
        return self.chunk_duration_seconds

    @property
    def CHUNK_OVERLAP_SECONDS(self) -> int:
        return self.chunk_overlap_seconds

    # Scene Detection properties (ING-004)
    @property
    def SCENE_DEFAULT_THRESHOLD(self) -> float:
        return self.scene_default_threshold

    @property
    def SCENE_MIN_DURATION_MS(self) -> int:
        return self.scene_min_duration_ms

    @property
    def KEYFRAME_DEFAULT_FORMAT(self) -> str:
        return self.keyframe_default_format

    @property
    def KEYFRAME_DEFAULT_QUALITY(self) -> int:
        return self.keyframe_default_quality

    @property
    def KEYFRAME_URL_TTL_SECONDS(self) -> int:
        return self.keyframe_url_ttl_seconds

    # FFmpeg subprocess limit properties (ING-004 §8)
    @property
    def FFMPEG_DETECTION_TIMEOUT_SECONDS(self) -> int:
        return self.ffmpeg_detection_timeout_seconds

    @property
    def FFMPEG_KEYFRAME_TIMEOUT_SECONDS(self) -> int:
        return self.ffmpeg_keyframe_timeout_seconds

    @property
    def FFMPEG_PROBE_TIMEOUT_SECONDS(self) -> int:
        return self.ffmpeg_probe_timeout_seconds

    @property
    def FFMPEG_MEMORY_LIMIT_MB(self) -> int:
        return self.ffmpeg_memory_limit_mb

    # Provider Evaluation (PROC-001-LIVE-01)
    @property
    def GEMINI_API_KEY(self) -> str | None:
        return self.gemini_api_key

    @property
    def GEMINI_MODEL_ID(self) -> str:
        return self.gemini_model_id

    @property
    def OPENAI_API_KEY(self) -> str | None:
        return self.openai_api_key

    @property
    def OPENAI_MODEL_ID(self) -> str:
        return self.openai_model_id

    @property
    def DEFAULT_EVAL_PROVIDER(self) -> str:
        return self.default_eval_provider

    @property
    def DEFAULT_STORY_GENERATION_PROVIDER(self) -> str:
        return self.story_generation_default_provider

    # NVIDIA API Catalog (PROC-001-AI-EVAL)
    @property
    def NVIDIA_API_CATALOG_API_KEY(self) -> str | None:
        return self.nvidia_api_catalog_api_key

    @property
    def NVIDIA_API_CATALOG_BASE_URL(self) -> str:
        return self.nvidia_api_catalog_base_url

    @property
    def NVIDIA_API_CATALOG_MODEL_ID(self) -> str:
        return self.nvidia_api_catalog_model_id

    @property
    def NVIDIA_API_CATALOG_TIMEOUT_SECONDS(self) -> int:
        return self.nvidia_api_catalog_timeout_seconds

    @property
    def NVIDIA_API_CATALOG_MAX_RETRIES(self) -> int:
        return self.nvidia_api_catalog_max_retries

    # Custom Provider Integration (PROC-001-CUSTOM)
    @property
    def CUSTOM_API_KEY(self) -> str | None:
        return self.custom_api_key

    @property
    def CUSTOM_API_ENDPOINT(self) -> str:
        return self.custom_api_endpoint

    @property
    def CUSTOM_MODEL_ID(self) -> str:
        return self.custom_model_id

    @property
    def CUSTOM_API_TIMEOUT_SECONDS(self) -> int:
        return self.custom_api_timeout_seconds

    @property
    def CUSTOM_API_MAX_RETRIES(self) -> int:
        return self.custom_api_max_retries

    # Multi-Source Provider Evaluation (PROC-001-LIVE-02)
    @property
    def AZURE_OPENAI_ENDPOINT(self) -> str | None:
        return self.azure_openai_endpoint

    @property
    def AZURE_OPENAI_API_KEY(self) -> str | None:
        return self.azure_openai_api_key

    @property
    def AZURE_OPENAI_API_VERSION(self) -> str:
        return self.azure_openai_api_version

    @property
    def AZURE_OPENAI_DEPLOYMENT_NAME(self) -> str | None:
        return self.azure_openai_deployment_name

    @property
    def GOOGLE_CLOUD_PROJECT(self) -> str | None:
        return self.google_cloud_project

    @property
    def GOOGLE_CLOUD_LOCATION(self) -> str:
        return self.google_cloud_location

    @property
    def GOOGLE_APPLICATION_CREDENTIALS(self) -> str | None:
        return self.google_application_credentials

    # AI-STORY-STUDIO-FOUNDATION-v1: Story Generation
    @property
    def STORY_GENERATION_DEFAULT_PROVIDER(self) -> str:
        return self.story_generation_default_provider

    @property
    def STORY_GENERATION_DEFAULT_MODEL(self) -> str:
        return self.story_generation_default_model

    @property
    def STORY_GENERATION_MAX_TOKENS(self) -> int:
        return self.story_generation_max_tokens

    @property
    def STORY_GENERATION_TEMPERATURE(self) -> float:
        return self.story_generation_temperature

    @property
    def STORY_GENERATION_TOP_P(self) -> float:
        return self.story_generation_top_p

    @property
    def STORY_GENERATION_TIMEOUT_SECONDS(self) -> int:
        return self.story_generation_timeout_seconds

    @property
    def STORY_GENERATION_MAX_RETRIES(self) -> int:
        return self.story_generation_max_retries

    # CLIP-STUDIO-001: Editor Configuration
    @property
    def EDITOR_AUTOSAVE_INTERVAL_SECONDS(self) -> int:
        return self.editor_autosave_interval_seconds

    @property
    def EDITOR_MAX_VERSIONS(self) -> int:
        return self.editor_max_versions

    @property
    def EDITOR_UNDO_STACK_SIZE(self) -> int:
        return self.editor_undo_stack_size

    @property
    def EDITOR_TIMELINE_MAX_TRACKS(self) -> int:
        return self.editor_timeline_max_tracks

    @property
    def EDITOR_TIMELINE_MAX_CLIPS_PER_TRACK(self) -> int:
        return self.editor_timeline_max_clips_per_track

    @property
    def ENVIRONMENT(self) -> str:
        return self.app_env

    @field_validator("database_url", mode="before")
    @classmethod
    def validate_database_url(cls, v: str | None) -> SecretStr | None:
        if v is None or v == "":
            return None
        # Handle case where v is already a SecretStr (from pydantic model)
        if isinstance(v, SecretStr):
            v = v.get_secret_value()
        # Allow async SQLite (sqlite+aiosqlite://) for testing only
        if v.startswith("sqlite+aiosqlite://"):
            return SecretStr(v)
        # Validate postgresql URL format
        if v.startswith("postgresql://") or v.startswith("postgresql+psycopg://"):
            # Check for whitespace in port area (e.g., "5432 /clip")
            if re.search(r":\d+\s+/", v):
                raise ConfigurationError("DATABASE_URL has malformed port")
            # Basic validation for port range
            port_match = re.search(r":(\d+)/", v)
            if port_match:
                port_str = port_match.group(1)
                # Check for extremely long port
                if len(port_str) > 5:
                    raise ConfigurationError("DATABASE_URL has malformed port")
                try:
                    port = int(port_str)
                except ValueError as error:
                    raise ConfigurationError("DATABASE_URL has malformed port") from error
                if port < 1 or port > 65535:
                    raise ConfigurationError("DATABASE_URL has malformed port")
            else:
                # No valid port found
                raise ConfigurationError("DATABASE_URL has malformed port")
        else:
            # Not a recognized scheme (only postgresql and async sqlite allowed)
            raise ConfigurationError(
                "DATABASE_URL must be a postgresql URL (async database allowed for testing)"
            )
        return SecretStr(v)

    @field_validator("redis_url", mode="before")
    @classmethod
    def validate_redis_url(cls, v: str | None) -> SecretStr | None:
        if v is None or v == "":
            return None
        return SecretStr(v)


def normalize_database_url(url: str | None) -> str | None:
    """Normalize database URL for SQLAlchemy compatibility."""
    if url is None:
        return None
    if isinstance(url, SecretStr):
        url = url.get_secret_value()
    # Convert postgresql:// to postgresql+psycopg:// for SQLAlchemy
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def load_settings(env_file: str | None = None) -> Settings:
    """Load settings from environment and optional env file.

    If env_file is None, no .env file is loaded (only environment variables).
    """
    try:
        if env_file is not None:
            # Create a temporary Settings class with the specific env_file
            class TempSettings(Settings):
                model_config = SettingsConfigDict(
                    env_file=env_file,
                    env_file_encoding="utf-8",
                    case_sensitive=False,
                    extra="ignore",
                )

            return TempSettings()
        else:
            # No env_file - load from environment variables only, no .env file
            class EnvOnlySettings(Settings):
                model_config = SettingsConfigDict(
                    env_file=None,
                    env_file_encoding="utf-8",
                    case_sensitive=False,
                    extra="ignore",
                )

            return EnvOnlySettings()
    except Exception as e:
        # Re-raise ConfigurationError if it's the root cause
        if isinstance(e, ConfigurationError):
            raise
        # Convert pydantic ValidationError to ConfigurationError
        from pydantic import ValidationError

        if isinstance(e, ValidationError):
            # Extract the first error message
            errors = e.errors()
            if errors:
                msg = errors[0].get("msg", str(e))
                raise ConfigurationError(msg) from e
        raise


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
