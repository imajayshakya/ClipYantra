"""Integration tests for PROC-001 candidate proposal - matching actual implementation."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from app.db.models import TranscriptSegment, Scene, Transcript
from app.services.candidate_proposer import (
    CandidateProposer,
    ProposalCandidate,
    create_candidate_proposer,
)


class TestCandidateProposer:
    """Test CandidateProposer deterministic windowing."""
    
    @pytest.fixture
    def proposer(self):
        """Create proposer with default podcast_interview profile."""
        return CandidateProposer(
            content_profile="podcast_interview",
            min_duration_ms=15000,
            max_duration_ms=180000,
            max_candidates=5,
        )
    
    @pytest.fixture
    def sample_segments(self):
        """Create sample transcript segments."""
        return [
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=0,
                end_ms=5000,
                text="Welcome to my channel everyone.",
                speaker="speaker_1",
                confidence=0.95,
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=5000,
                end_ms=10000,
                text="Today we're going to talk about Python.",
                speaker="speaker_1",
                confidence=0.93,
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=10000,
                end_ms=15000,
                text="Let's start with the basics.",
                speaker="speaker_1",
                confidence=0.94,
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=15000,
                end_ms=20000,
                text="Python is a versatile language.",
                speaker="speaker_1",
                confidence=0.92,
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=20000,
                end_ms=25000,
                text="You can use it for web development.",
                speaker="speaker_1",
                confidence=0.91,
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=25000,
                end_ms=30000,
                text="Data science and AI too.",
                speaker="speaker_1",
                confidence=0.90,
            ),
        ]
    
    @pytest.fixture
    def sample_scenes(self):
        """Create sample scene boundaries."""
        media_asset_id = str(uuid4())
        return [
            Scene(
                id=str(uuid4()),
                media_asset_id=media_asset_id,
                start_ms=0,
                end_ms=12000,
            ),
            Scene(
                id=str(uuid4()),
                media_asset_id=media_asset_id,
                start_ms=12000,
                end_ms=25000,
            ),
            Scene(
                id=str(uuid4()),
                media_asset_id=media_asset_id,
                start_ms=25000,
                end_ms=40000,
            ),
        ]
    
    @pytest.fixture
    def sample_transcript(self):
        """Create sample transcript."""
        return Transcript(
            id=str(uuid4()),
            source_id=str(uuid4()),
            workspace_id=str(uuid4()),
            media_asset_id=str(uuid4()),
            provider="test",
            model="test-model",
            language="en",
            full_text="",
            status="completed",
        )
    
    def test_create_segment_windows_basic(self, proposer, sample_segments):
        """Test basic window creation from segments."""
        windows = proposer._create_segment_windows(sample_segments, source_duration_ms=30000)
        
        assert len(windows) > 0
        for start, end, text in windows:
            assert end > start
            assert end - start >= 5000  # min_duration_ms
            assert len(text) > 0
    
    def test_create_segment_windows_respects_min_duration(self, proposer, sample_segments):
        """Test windows respect minimum duration."""
        # Create segments that are too short individually but can be combined
        short_segments = [
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=0,
                end_ms=2000,
                text="Hi.",
                speaker="speaker_1",
                confidence=0.9,
            ),
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=2000,
                end_ms=4000,
                text="Hello.",
                speaker="speaker_1",
                confidence=0.9,
            ),
        ]
        
        windows = proposer._create_segment_windows(short_segments, source_duration_ms=10000)
        
        # Should combine into windows >= min_duration
        for start, end, text in windows:
            assert end - start >= 5000
    
    def test_create_segment_windows_respects_max_duration(self, proposer, sample_segments):
        """Test windows respect maximum duration."""
        # Create segments that would exceed max if combined
        long_segments = [
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=0,
                end_ms=15000,
                text="Long segment.",
                speaker="speaker_1",
                confidence=0.9,
            ),
        ]
        
        proposer.max_duration_ms = 10000  # Override for test
        windows = proposer._create_segment_windows(long_segments, source_duration_ms=30000)
        
        for start, end, text in windows:
            assert end - start <= 10000
    
    def test_align_to_scenes(self, proposer, sample_scenes):
        """Test alignment to scene boundaries with tolerance."""
        # Use windows with sufficient duration for podcast_interview (min 15000ms)
        windows = [
            (1000, 20000, "Test window 1"),   # Near scene 1 start (0), duration 19000ms
            (11500, 30000, "Test window 2"),  # Near scene 2 start (12000), duration 18500ms
            (24500, 40000, "Test window 3"),  # Near scene 3 start (25000), duration 15500ms
        ]
        
        aligned = proposer._align_to_scenes(windows, sample_scenes, source_duration_ms=40000)
        
        assert len(aligned) == len(windows)
        # First window should align to scene 1 start (0)
        assert aligned[0][0] == 0
        # Second window should align to scene 2 start (12000)
        assert aligned[1][0] == 12000
        # Third window should align to scene 3 start (25000)
        assert aligned[2][0] == 25000
    
    def test_align_to_scenes_no_scenes(self, proposer):
        """Test alignment with no scenes returns original windows."""
        windows = [(1000, 11000, "Test")]
        aligned = proposer._align_to_scenes(windows, [], source_duration_ms=40000)
        assert aligned == windows
    
    def test_validate_bounds_clamps_to_source(self, proposer):
        """Test bounds validation clamps to source duration."""
        windows = [
            (-1000, 5000, "Negative start"),
            (35000, 45000, "Beyond source"),
            (10000, 20000, "Valid"),
        ]
        
        validated = proposer._validate_bounds(windows, source_duration_ms=30000)
        
        assert len(validated) == 2  # Invalid ones removed or clamped
        for start, end, text in validated:
            assert start >= 0
            assert end <= 30000
    
    def test_validate_bounds_expands_short_windows(self, proposer):
        """Test short windows are expanded to min duration."""
        windows = [
            (10000, 12000, "Too short"),  # 2000ms, min is 5000
        ]
        
        validated = proposer._validate_bounds(windows, source_duration_ms=30000)
        
        assert len(validated) == 1
        start, end, text = validated[0]
        assert end - start >= 5000
    
    def test_validate_bounds_shrinks_long_windows(self, proposer):
        """Test long windows are shrunk to max duration."""
        proposer.max_duration_ms = 10000
        windows = [
            (5000, 25000, "Too long"),  # 20000ms, max is 10000
        ]
        
        validated = proposer._validate_bounds(windows, source_duration_ms=30000)
        
        assert len(validated) == 1
        start, end, text = validated[0]
        assert end - start <= 10000
    
    def test_deduplicate_overlaps(self, proposer):
        """Test overlap deduplication (>50% threshold)."""
        # Note: The actual implementation sorts by start time then by duration descending
        # and keeps the longer window when overlap > 50%
        windows = [
            (0, 30000, "Window 1"),      # 30s duration
            (10000, 25000, "Window 2"),  # 15s, fully inside window 1 - overlap 15s/15s = 100%
            (35000, 50000, "Window 3"),  # No overlap with window 1
        ]
        
        deduped = proposer._deduplicate_overlaps(windows)
        
        # Window 2 is fully inside window 1 (100% overlap) so it should be removed
        # Window 3 has no overlap so it should be kept
        assert len(deduped) == 2
        assert deduped[0][2] == "Window 1"
        assert deduped[1][2] == "Window 3"
    
    def test_deduplicate_overlaps_keeps_longer(self, proposer):
        """Test deduplication keeps the longer window when overlap > 50%."""
        windows = [
            (0, 10000, "Short"),
            (2000, 20000, "Longer"),  # Overlap 8000ms, short=10000 (80% > 50%)
        ]
        
        deduped = proposer._deduplicate_overlaps(windows)
        
        assert len(deduped) == 1
        assert deduped[0][2] == "Longer"
    
    def test_assign_categories_podcast_interview(self, proposer, sample_segments):
        """Test category assignment for podcast_interview profile."""
        windows = [
            (0, 10000, "Window 1"),
            (10000, 20000, "Window 2"),
            (20000, 30000, "Window 3"),
            (30000, 40000, "Window 4"),
        ]
        
        proposals = proposer._assign_categories(windows, sample_segments)
        
        categories = [p.category for p in proposals]
        # podcast_interview categories: transcript_window
        expected = ["transcript_window"]
        # Round-robin with single category
        assert categories == expected * 4
    
    def test_assign_categories_educational_technical(self):
        """Test category assignment for educational_technical profile."""
        proposer = CandidateProposer(
            content_profile="educational_technical",
            min_duration_ms=15000,
            max_duration_ms=180000,
        )
        
        windows = [
            (0, 20000, "Window 1"),
            (20000, 40000, "Window 2"),
            (40000, 60000, "Window 3"),
            (60000, 80000, "Window 4"),
        ]
        
        proposals = proposer._assign_categories(windows, [])
        
        categories = [p.category for p in proposals]
        # educational_technical categories: transcript_window
        expected = ["transcript_window"]
        # Round-robin with single category
        assert categories == expected * 4
    
    def test_assign_categories_entertainment_funny(self):
        """Test category assignment for entertainment_funny profile."""
        proposer = CandidateProposer(
            content_profile="entertainment_funny",
            min_duration_ms=10000,
            max_duration_ms=120000,
        )
        
        windows = [
            (0, 15000, "Window 1"),
            (15000, 30000, "Window 2"),
            (30000, 45000, "Window 3"),
            (45000, 60000, "Window 4"),
        ]
        
        proposals = proposer._assign_categories(windows, [])
        
        categories = [p.category for p in proposals]
        # entertainment_funny categories: transcript_window
        expected = ["transcript_window"]
        # Round-robin with single category
        assert categories == expected * 4
    
    def test_assign_categories_gaming(self):
        """Test category assignment for gaming profile."""
        proposer = CandidateProposer(
            content_profile="gaming",
            min_duration_ms=5000,
            max_duration_ms=60000,
        )
        
        windows = [
            (0, 10000, "Window 1"),
            (10000, 20000, "Window 2"),
            (20000, 30000, "Window 3"),
            (30000, 40000, "Window 4"),
        ]
        
        proposals = proposer._assign_categories(windows, [])
        
        categories = [p.category for p in proposals]
        # gaming categories: transcript_window
        expected = ["transcript_window"]
        # Round-robin with single category
        assert categories == expected * 4
    
    @pytest.mark.asyncio
    async def test_propose_full_pipeline(
        self, proposer, sample_transcript, sample_segments, sample_scenes
    ):
        """Test full propose pipeline."""
        candidates = proposer.propose(
            transcript=sample_transcript,
            segments=sample_segments,
            scenes=sample_scenes,
            source_duration_ms=30000,
        )
        
        assert len(candidates) > 0
        assert len(candidates) <= 5  # max_candidates
        for c in candidates:
            assert isinstance(c, ProposalCandidate)
            assert c.start_source_ms >= 0
            assert c.end_source_ms <= 30000
            assert c.end_source_ms > c.start_source_ms
            assert c.category in proposer.categories
            assert c.rationale
            assert c.transcript_excerpt
            assert c.score_breakdown is not None
    
    @pytest.mark.asyncio
    async def test_empty_transcript(self, proposer, sample_transcript):
        """Test empty transcript returns empty list."""
        candidates = proposer.propose(
            transcript=sample_transcript,
            segments=[],
            scenes=[],
            source_duration_ms=10000,
        )
        
        assert candidates == []
    
    @pytest.mark.asyncio
    async def test_short_transcript(self, proposer, sample_transcript):
        """Test short transcript (less than min window)."""
        segments = [
            TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=0,
                end_ms=3000,
                text="Hi.",
                speaker="speaker_1",
                confidence=0.9,
            ),
        ]
        
        candidates = proposer.propose(
            transcript=sample_transcript,
            segments=segments,
            scenes=[],
            source_duration_ms=3000,
        )
        
        # With min_duration=5000, 3000ms transcript won't produce windows
        assert candidates == []
    
    @pytest.mark.asyncio
    async def test_duration_bounds_enforced(self, proposer, sample_transcript):
        """Test min/max duration bounds are enforced."""
        # Create segments spanning 60 seconds
        segments = []
        for i in range(12):
            segments.append(TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=i * 5000,
                end_ms=(i + 1) * 5000,
                text=f"Segment {i}.",
                speaker="speaker_1",
                confidence=0.9,
            ))
        
        candidates = proposer.propose(
            transcript=sample_transcript,
            segments=segments,
            scenes=[],
            source_duration_ms=60000,
        )
        
        for c in candidates:
            duration = c.end_source_ms - c.start_source_ms
            assert duration >= 5000
            assert duration <= 120000
    
    @pytest.mark.asyncio
    async def test_overlap_deduplication_in_pipeline(self, proposer, sample_transcript):
        """Test overlap deduplication works in full pipeline."""
        # Create overlapping segments that will create overlapping windows
        segments = []
        for i in range(20):
            segments.append(TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=i * 2000,
                end_ms=(i + 1) * 2000,
                text=f"Segment {i}.",
                speaker="speaker_1",
                confidence=0.9,
            ))
        
        candidates = proposer.propose(
            transcript=sample_transcript,
            segments=segments,
            scenes=[],
            source_duration_ms=40000,
        )
        
        # Check no two candidates have >50% overlap
        for i, c1 in enumerate(candidates):
            for c2 in candidates[i+1:]:
                overlap_start = max(c1.start_source_ms, c2.start_source_ms)
                overlap_end = min(c1.end_source_ms, c2.end_source_ms)
                if overlap_start < overlap_end:
                    overlap = overlap_end - overlap_start
                    duration1 = c1.end_source_ms - c1.start_source_ms
                    duration2 = c2.end_source_ms - c2.start_source_ms
                    ratio1 = overlap / duration1 if duration1 > 0 else 0
                    ratio2 = overlap / duration2 if duration2 > 0 else 0
                    # Should not exceed 50%
                    assert ratio1 <= 0.5 or ratio2 <= 0.5
    
    @pytest.mark.asyncio
    async def test_all_four_profiles(self, sample_transcript):
        """Test all four content profiles work."""
        segments = []
        for i in range(20):
            segments.append(TranscriptSegment(
                id=str(uuid4()),
                transcript_id=str(uuid4()),
                start_ms=i * 3000,
                end_ms=(i + 1) * 3000,
                text=f"Segment {i}.",
                speaker="speaker_1",
                confidence=0.9,
            ))
        
        profiles = ["podcast_interview", "educational_technical", "entertainment_funny", "gaming"]
        
        for profile in profiles:
            # Use profile-specific min/max durations from frozen contract
            from app.services.candidate_proposer import MIN_WINDOW_MS, MAX_WINDOW_MS
            proposer = CandidateProposer(
                content_profile=profile,
                min_duration_ms=MIN_WINDOW_MS[profile],
                max_duration_ms=MAX_WINDOW_MS[profile],
            )
            candidates = proposer.propose(
                transcript=sample_transcript,
                segments=segments,
                scenes=[],
                source_duration_ms=60000,
            )
            assert len(candidates) > 0
            # Check categories are from the right profile
            from app.services.candidate_proposer import PROFILE_CATEGORIES
            valid_cats = PROFILE_CATEGORIES[profile]
            for c in candidates:
                assert c.category in valid_cats
    
    def test_validate_proposal_valid(self, proposer):
        """Test proposal validation passes for valid candidate."""
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=10000,
            category="insight",
            rationale="Test rationale",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is True
        assert error is None
    
    def test_validate_proposal_invalid_negative_start(self, proposer):
        """Test proposal validation fails for negative start."""
        candidate = ProposalCandidate(
            start_source_ms=-1000,
            end_source_ms=10000,
            category="insight",
            rationale="Test rationale",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is False
        assert "negative" in error.lower()
    
    def test_validate_proposal_invalid_end_exceeds_source(self, proposer):
        """Test proposal validation fails when end exceeds source."""
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=30000,
            category="insight",
            rationale="Test rationale",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is False
        assert "exceeds" in error.lower()
    
    def test_validate_proposal_invalid_end_before_start(self, proposer):
        """Test proposal validation fails when end <= start."""
        candidate = ProposalCandidate(
            start_source_ms=10000,
            end_source_ms=5000,
            category="insight",
            rationale="Test rationale",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is False
        assert "after" in error.lower()
    
    def test_validate_proposal_invalid_too_short(self, proposer):
        """Test proposal validation fails for too short duration."""
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=1500,
            category="insight",
            rationale="Test rationale",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is False
        assert "short" in error.lower()
    
    def test_validate_proposal_invalid_empty_category(self, proposer):
        """Test proposal validation fails for empty category."""
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=10000,
            category="",
            rationale="Test rationale",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is False
        assert "category" in error.lower()
    
    def test_validate_proposal_invalid_empty_rationale(self, proposer):
        """Test proposal validation fails for empty rationale."""
        candidate = ProposalCandidate(
            start_source_ms=1000,
            end_source_ms=10000,
            category="insight",
            rationale="",
            transcript_excerpt="Test excerpt",
            score_breakdown={},
        )
        
        is_valid, error = proposer.validate_proposal(candidate, source_duration_ms=20000)
        assert is_valid is False
        assert "rationale" in error.lower()
    
    def test_factory_function(self):
        """Test factory function creates proposer with correct defaults."""
        proposer = create_candidate_proposer(
            content_profile="podcast_interview",
            min_duration_ms=15000,
            max_duration_ms=180000,
            max_candidates=3,
        )
        
        assert proposer.content_profile == "podcast_interview"
        assert proposer.min_duration_ms == 15000
        assert proposer.max_duration_ms == 180000
        assert proposer.max_candidates == 3
    
    def test_factory_function_defaults(self):
        """Test factory function uses profile defaults when not specified."""
        proposer = create_candidate_proposer(content_profile="entertainment_funny")
        
        assert proposer.content_profile == "entertainment_funny"
        assert proposer.min_duration_ms == 10000  # entertainment_funny default
        assert proposer.max_duration_ms == 120000  # entertainment_funny default
        assert proposer.max_candidates is None
    
    def test_invalid_profile_raises_error(self):
        """Test invalid profile raises ValueError."""
        with pytest.raises(ValueError, match="Unknown content profile"):
            CandidateProposer(content_profile="invalid_profile")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])