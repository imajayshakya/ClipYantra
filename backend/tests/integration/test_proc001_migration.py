"""Integration tests for PROC-001 migration."""

import pytest
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session


class TestProc001Migration:
    """Test PROC-001 migration - create fresh database with migrations up to PROC-001."""
    
    @pytest.fixture
    def db_with_proc001(self, tmp_path):
        """Create a fresh database with migrations up to and including PROC-001."""
        db_path = tmp_path / "proc001_test.db"
        url = f"sqlite:///{db_path}"
        engine = create_engine(url)
        
        # Get project root
        root = tmp_path.parents[3]  # backend/tests/integration -> backend
        # Actually we need to go up to find the alembic directory
        import os
        project_root = Path(__file__).resolve().parents[2]  # backend
        
        # Run alembic migrations up to PROC-001
        cfg = Config(str(project_root / "alembic.ini"))
        cfg.set_main_option("script_location", str(project_root / "alembic"))
        cfg.set_main_option("sqlalchemy.url", url)
        
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            # Upgrade to the revision before PROC-001
            command.upgrade(cfg, "20261204_003")
            # Then upgrade to PROC-001
            command.upgrade(cfg, "20261206_proc001")
        
        yield engine
        
        engine.dispose()
    
    def test_tables_created(self, db_with_proc001):
        """Test that the PROC-001 migration creates all four tables."""
        inspector = inspect(db_with_proc001)
        tables = inspector.get_table_names()
        
        assert "clip_candidates" in tables
        assert "model_evaluations" in tables
        assert "routing_resolutions" in tables
        assert "job_checkpoints" in tables
    
    def test_clip_candidates_schema(self, db_with_proc001):
        """Test clip_candidates table schema."""
        inspector = inspect(db_with_proc001)
        columns = {c["name"]: c for c in inspector.get_columns("clip_candidates")}
        
        # Check required columns
        assert "candidate_id" in columns
        assert "source_video_id" in columns
        assert "start_source_ms" in columns
        assert "end_source_ms" in columns
        assert "category" in columns
        assert "status" in columns
        assert "score_breakdown" in columns
        assert "rationale" in columns
        assert "transcript_excerpt" in columns
        assert "provider_evaluations" in columns
        assert "analysis_job_id" in columns
        assert "created_at" in columns
        assert "updated_at" in columns
        
        # Check primary key
        pk = inspector.get_pk_constraint("clip_candidates")
        assert pk["constrained_columns"] == ["candidate_id"]
        
        # Check check constraint
        checks = inspector.get_check_constraints("clip_candidates")
        check_names = [c["name"] for c in checks]
        assert "ck_candidate_time_range" in check_names
        
        # Check indexes
        indexes = inspector.get_indexes("clip_candidates")
        index_names = [i["name"] for i in indexes]
        assert "ix_clip_candidates_source_video" in index_names
        assert "ix_clip_candidates_status" in index_names
        assert "ix_clip_candidates_analysis_job" in index_names
        assert "ix_clip_candidates_time_range" in index_names
    
    def test_model_evaluations_schema(self, db_with_proc001):
        """Test model_evaluations table schema."""
        inspector = inspect(db_with_proc001)
        columns = {c["name"]: c for c in inspector.get_columns("model_evaluations")}
        
        assert "evaluation_id" in columns
        assert "candidate_id" in columns
        assert "provider" in columns
        assert "model" in columns
        assert "prompt_version" in columns
        assert "rubric_scores" in columns
        assert "raw_output_ref" in columns
        assert "latency_ms" in columns
        assert "cost_estimate_usd" in columns
        assert "tokens_input" in columns
        assert "tokens_output" in columns
        assert "created_at" in columns
        
        pk = inspector.get_pk_constraint("model_evaluations")
        assert pk["constrained_columns"] == ["evaluation_id"]
        
        indexes = inspector.get_indexes("model_evaluations")
        index_names = [i["name"] for i in indexes]
        assert "ix_model_evaluations_candidate" in index_names
        assert "ix_model_evaluations_provider_model" in index_names
    
    def test_routing_resolutions_schema(self, db_with_proc001):
        """Test routing_resolutions table schema."""
        inspector = inspect(db_with_proc001)
        columns = {c["name"]: c for c in inspector.get_columns("routing_resolutions")}
        
        assert "resolution_id" in columns
        assert "workspace_id" in columns
        assert "content_profile" in columns
        assert "job_kind" in columns
        assert "selected_provider" in columns
        assert "selected_model" in columns
        assert "routing_mode" in columns
        assert "policy_version" in columns
        assert "created_at" in columns
        
        pk = inspector.get_pk_constraint("routing_resolutions")
        assert pk["constrained_columns"] == ["resolution_id"]
        
        indexes = inspector.get_indexes("routing_resolutions")
        index_names = [i["name"] for i in indexes]
        assert "ix_routing_resolutions_workspace_profile_job" in index_names
        assert "ix_routing_resolutions_provider_model" in index_names
    
    def test_job_checkpoints_schema(self, db_with_proc001):
        """Test job_checkpoints table schema."""
        inspector = inspect(db_with_proc001)
        columns = {c["name"]: c for c in inspector.get_columns("job_checkpoints")}
        
        assert "checkpoint_id" in columns
        assert "job_id" in columns
        assert "stage_name" in columns
        assert "stage_index" in columns
        assert "payload" in columns
        assert "status" in columns
        assert "error" in columns
        assert "created_at" in columns
        assert "completed_at" in columns
        
        pk = inspector.get_pk_constraint("job_checkpoints")
        assert pk["constrained_columns"] == ["checkpoint_id"]
        
        # Check unique constraint
        uniques = inspector.get_unique_constraints("job_checkpoints")
        unique_names = [u["name"] for u in uniques]
        assert "uq_job_checkpoint_stage" in unique_names
        
        indexes = inspector.get_indexes("job_checkpoints")
        index_names = [i["name"] for i in indexes]
        assert "ix_job_checkpoints_job" in index_names
        assert "ix_job_checkpoints_status" in index_names
    
    def test_downgrade_drops_tables(self, tmp_path):
        """Test that downgrade drops all four tables."""
        db_path = tmp_path / "proc001_downgrade.db"
        url = f"sqlite:///{db_path}"
        engine = create_engine(url)
        
        project_root = Path(__file__).resolve().parents[2]
        cfg = Config(str(project_root / "alembic.ini"))
        cfg.set_main_option("script_location", str(project_root / "alembic"))
        cfg.set_main_option("sqlalchemy.url", url)
        
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "20261204_003")
            command.upgrade(cfg, "20261206_proc001")
            command.downgrade(cfg, "20261204_003")
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        assert "clip_candidates" not in tables
        assert "model_evaluations" not in tables
        assert "routing_resolutions" not in tables
        assert "job_checkpoints" not in tables
        
        engine.dispose()
    
    def test_foreign_keys(self, db_with_proc001):
        """Test foreign key constraints."""
        inspector = inspect(db_with_proc001)
        
        # clip_candidates -> source_videos
        fks = inspector.get_foreign_keys("clip_candidates")
        fk_targets = [fk["referred_table"] for fk in fks]
        assert "source_videos" in fk_targets
        assert "processing_jobs" in fk_targets
        
        # model_evaluations -> clip_candidates
        fks = inspector.get_foreign_keys("model_evaluations")
        fk_targets = [fk["referred_table"] for fk in fks]
        assert "clip_candidates" in fk_targets
        
        # routing_resolutions -> workspaces
        fks = inspector.get_foreign_keys("routing_resolutions")
        fk_targets = [fk["referred_table"] for fk in fks]
        assert "workspaces" in fk_targets
        
        # job_checkpoints -> processing_jobs
        fks = inspector.get_foreign_keys("job_checkpoints")
        fk_targets = [fk["referred_table"] for fk in fks]
        assert "processing_jobs" in fk_targets


if __name__ == "__main__":
    pytest.main([__file__, "-v"])