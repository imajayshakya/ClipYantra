"""Real PROC-001 worker and API boundary regressions on the migrated database."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from app.api.dependencies import get_current_principal, get_current_workspace_id, get_db_session
from app.api.v1.endpoints import processing
from app.db.job_repository import JobRepository
from app.db.models import (
    ClipCandidate,
    JobCheckpoint,
    MediaAsset,
    ModelEvaluation,
    OutboxEvent,
    ProcessingJob,
    SourceRecord,
    SourceRights,
    Transcript,
    TranscriptSegment,
    User,
    Workspace,
    WorkspaceMember,
)
from app.db.session import get_db
from app.schemas.processing import ProcessingJobCreateRequest
from app.services.candidate_analysis_job import ClaimUnavailable, _consume
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def no_eval_provider(monkeypatch: pytest.MonkeyPatch):
    """Fixture to ensure no evaluation providers are configured."""
    from unittest.mock import MagicMock
    from app.core.config import Settings
    
    # Create a mock settings object with all API keys set to None
    settings = MagicMock(spec=Settings)
    settings.GEMINI_API_KEY = None
    settings.OPENAI_API_KEY = None
    settings.AZURE_OPENAI_ENDPOINT = None
    settings.GOOGLE_CLOUD_PROJECT = None
    settings.NVIDIA_API_CATALOG_API_KEY = None
    settings.DEFAULT_EVAL_PROVIDER = "gemini-4-hydrogen"
    settings.DEFAULT_STORY_GENERATION_PROVIDER = "gemini-4-hydrogen"
    
    # Patch get_settings to return our no-provider settings
    with patch('app.core.config.get_settings', return_value=settings):
        yield


@pytest.fixture
def sessions(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    engine = create_engine(f"sqlite:///{tmp_path / 'proc001-worker.db'}")
    root = Path(__file__).resolve().parents[2]
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "alembic"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    yield sessionmaker(engine)
    engine.dispose()


@pytest.fixture
def reserved(sessions: sessionmaker[Session]) -> tuple[str, str, str, str]:
    workspace_id = str(uuid4())
    user_id = str(uuid4())
    source_id = str(uuid4())
    media_id = str(uuid4())
    with sessions.begin() as db:
        db.add(User(id=user_id, email="owner@example.test", password_hash="fixture"))
        db.add(Workspace(id=workspace_id, name="PROC-001 fixture"))
        db.add(WorkspaceMember(workspace_id=workspace_id, user_id=user_id))
        db.add(
            SourceRecord(
                id=source_id,
                workspace_id=workspace_id,
                title="Authorized interview",
                source_type="local_upload",
                status="ready",
                checksum="fixture-source",
                media_asset_id=media_id,
            )
        )
        db.add(
            MediaAsset(
                id=media_id,
                source_id=source_id,
                workspace_id=workspace_id,
                storage_key="fixture/video.mp4",
                checksum="a" * 64,
                container="mp4",
                video_codec="h264",
                duration_ms=60_000,
                width=1920,
                height=1080,
                asset_role="original",
            )
        )
        db.add(SourceRights(source_id=source_id, rights_declaration="owned"))
        transcript = Transcript(
            id=str(uuid4()),
            source_id=source_id,
            workspace_id=workspace_id,
            media_asset_id=media_id,
            provider="fixture",
            model="fixture-v1",
            language="en",
            full_text="First complete thought. Second complete thought.",
            status="completed",
        )
        db.add(transcript)
        db.flush()
        db.add_all(
            [
                TranscriptSegment(
                    id=str(uuid4()),
                    transcript_id=transcript.id,
                    start_ms=0,
                    end_ms=10_000,
                    text="First complete thought.",
                ),
                TranscriptSegment(
                    id=str(uuid4()),
                    transcript_id=transcript.id,
                    start_ms=10_000,
                    end_ms=20_000,
                    text="Second complete thought.",
                ),
            ]
        )
    request = ProcessingJobCreateRequest(
        source_video_id=source_id,
        content_profile="podcast_interview",
        duration_policy={"min_seconds": 5, "max_seconds": 30},
    )
    job_id, _ = JobRepository(sessions).reserve_candidate_analysis(
        workspace_id=workspace_id,
        source_video_id=source_id,
        request=request,
        submitted_by_user_id=user_id,
    )
    return workspace_id, user_id, source_id, job_id


def dispatch_id(sessions: sessionmaker[Session], job_id: str) -> str:
    with sessions() as db:
        return db.scalar(
            select(OutboxEvent.event_id).where(
                OutboxEvent.aggregate_id == job_id,
                OutboxEvent.event_type == "job.dispatch",
            )
        )


def test_real_worker_persists_null_scored_candidates_and_replays(
    sessions: sessionmaker[Session], reserved: tuple[str, str, str, str], no_eval_provider
) -> None:
    _, _, source_id, job_id = reserved
    event_id = dispatch_id(sessions, job_id)

    receipt = _consume(sessions, job_id, event_id)
    replay = _consume(sessions, job_id, event_id)

    assert receipt == {
        "job_id": job_id,
        "status": "succeeded",
        "candidates_created": 1,
        "evaluation_status": "skipped",
        "idempotent": False,
    }
    assert replay["idempotent"] is True
    assert replay["status"] == "succeeded"
    with sessions() as db:
        job = db.get(ProcessingJob, job_id)
        candidates = db.scalars(
            select(ClipCandidate).where(ClipCandidate.analysis_job_id == job_id)
        ).all()
        assert job.status == "succeeded"
        assert job.attempt_count == 1
        assert job.lease_owner is None
        assert len(candidates) == 1
        assert candidates[0].source_video_id == source_id
        assert candidates[0].status == "discovered"
        assert candidates[0].score_breakdown == {
            "standalone": None,
            "context": None,
            "payoff": None,
        }
        assert candidates[0].provider_evaluations == []
        assert db.scalar(select(func.count(ModelEvaluation.evaluation_id))) == 0
        checkpoints = db.scalars(
            select(JobCheckpoint).where(JobCheckpoint.job_id == job_id)
        ).all()
        assert {checkpoint.stage_name for checkpoint in checkpoints} == {
            "propose",
            "evaluate",
            "finalize",
        }
        checkpoint_states = {checkpoint.stage_name: checkpoint.status for checkpoint in checkpoints}
        assert checkpoint_states == {"propose": "succeeded", "evaluate": "skipped", "finalize": "succeeded"}
        evaluation = next(checkpoint for checkpoint in checkpoints if checkpoint.stage_name == "evaluate")
        assert evaluation.payload["provider_evaluation_performed"] is False
        assert db.scalar(
            select(func.count(OutboxEvent.event_id)).where(
                OutboxEvent.aggregate_id == job_id,
                OutboxEvent.event_type == "job.completed",
            )
        ) == 1


def test_active_lease_is_not_reclaimed(
    sessions: sessionmaker[Session], reserved: tuple[str, str, str, str]
) -> None:
    _, _, _, job_id = reserved
    with sessions.begin() as db:
        db.execute(
            ProcessingJob.__table__.update()
            .where(ProcessingJob.id == job_id)
            .values(lease_owner="another-worker", lease_until=datetime(2999, 1, 1, tzinfo=UTC))
        )
    with pytest.raises(ClaimUnavailable):
        _consume(sessions, job_id, dispatch_id(sessions, job_id))
    with sessions() as db:
        assert db.get(ProcessingJob, job_id).attempt_count == 0


def test_process_api_uses_frozen_request_and_root_jobs_route(
    sessions: sessionmaker[Session], reserved: tuple[str, str, str, str]
) -> None:
    workspace_id, user_id, _, job_id = reserved
    app = FastAPI()
    app.include_router(processing.router, prefix="/api/v1")
    app.include_router(processing.jobs_router, prefix="/api/v1")

    class AsyncSessionAdapter:
        def __init__(self, db: Session):
            self.db = db

        async def get(self, model, identity):
            return self.db.get(model, identity)

        async def execute(self, statement):
            result = self.db.execute(statement)
            return SimpleNamespace(
                scalars=lambda: SimpleNamespace(
                    all=lambda: list(result.scalars().all()),
                    first=lambda: result.scalars().first(),
                ),
                scalar_one_or_none=result.scalar_one_or_none,
            )

    def override_db():
        with sessions() as db:
            yield AsyncSessionAdapter(db)

    principal = SimpleNamespace(user_id=user_id, workspace_id=workspace_id)
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_db_session] = lambda: sessions
    app.dependency_overrides[get_current_principal] = lambda: principal
    app.dependency_overrides[get_current_workspace_id] = lambda: workspace_id
    client = TestClient(app)

    # Use the existing source to test admission idempotency without a second fixture.
    with sessions() as db:
        source_id = db.get(ProcessingJob, job_id).source_video_id
    response = client.post(
        f"/api/v1/sources/{source_id}/process",
        json={
            "source_video_id": source_id,
            "content_profile": "podcast_interview",
            "language_policy": "auto",
            "duration_policy": {"min_seconds": 5, "max_seconds": 30},
            "routing_override": None,
            "output_presets": ["vertical_9_16"],
        },
    )
    assert response.status_code == 202, response.text
    assert response.json()["job_id"] == job_id
    assert response.json()["status_url"] == f"/api/v1/jobs/{job_id}"
    status_response = client.get(f"/api/v1/jobs/{job_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["source_video_id"] == source_id
