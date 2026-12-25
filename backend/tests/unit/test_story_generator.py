"""Unit tests for StoryGenerator service."""

import json
import pytest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

from app.db.models import (
    MediaAsset,
    SourceRecord,
    Story,
    StoryCharacter,
    StoryBeat,
    StoryGeneration,
    StoryTemplate,
    Transcript,
    TranscriptSegment,
)
from app.schemas.story import StoryGenerationRequest
from app.services.story_generator import (
    GeneratedBeat,
    GeneratedCharacter,
    GeneratedStorySpec,
    GenerationContext,
    StoryGenerator,
)
from app.providers.base import StoryGenerationProvider, StoryGenerationResponse


class MockStoryProvider(StoryGenerationProvider):
    """Mock provider for testing."""
    
    def __init__(self, response_content: str = None, should_fail: bool = False):
        self._response_content = response_content or json.dumps({
            "characters": [
                {"name": "Hero", "archetype": "protagonist", "description": "Main character"}
            ],
            "beats": [
                {"act_number": 1, "beat_number": 1, "title": "Opening", "beat_type": "scene"},
                {"act_number": 2, "beat_number": 1, "title": "Middle", "beat_type": "scene"},
                {"act_number": 3, "beat_number": 1, "title": "Ending", "beat_type": "scene"},
            ],
            "structure": {},
            "logline": "A test story",
            "synopsis": "Test synopsis",
            "genre": "drama",
            "target_audience": "general",
            "target_length_minutes": 10,
        })
        self._should_fail = should_fail
    
    @property
    def capability(self):
        from app.providers.base import StoryGenerationCapability
        return StoryGenerationCapability(
            provider_name="mock",
            model_id="mock-model",
            supported_modalities=["text"],
            supported_languages=["en"],
            max_context_tokens=100000,
            supports_structured_output=True,
            supports_streaming=False,
            cost_per_1m_input_usd=0.0,
            cost_per_1m_output_usd=0.0,
            rate_limit_rpm=100,
            rate_limit_tpm=10000,
            data_retention="none",
            zero_retention_available=True,
        )
    
    async def generate(self, request) -> StoryGenerationResponse:
        if self._should_fail:
            raise Exception("Provider error")
        return StoryGenerationResponse(
            content=self._response_content,
            tokens_input=100,
            tokens_output=200,
            cost_estimate_usd=0.01,
            latency_ms=500,
            model_id="mock-model",
        )
    
    async def health_check(self) -> bool:
        return not self._should_fail


@pytest.fixture
async def mock_db_session():
    """Mock database session."""
    session = AsyncMock()
    return session


@pytest.fixture
async def story_repo():
    """Mock story repository."""
    return MagicMock()


@pytest.fixture
async def sample_story(sample_template):
    """Create a sample story for testing."""
    return Story(
        id=str(uuid4()),
        workspace_id="test-workspace",
        owner_user_id="test-user",
        title="Test Story",
        logline="A hero's journey",
        synopsis="Test synopsis",
        genre="drama",
        target_audience="general",
        target_length_minutes=10,
        status="draft",
        template_id=sample_template.id,
        story_metadata={},
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
async def sample_template():
    """Create a sample template for testing."""
    return StoryTemplate(
        id=str(uuid4()),
        workspace_id="test-workspace",
        name="Test Template",
        description="A test template",
        category="screenplay",
        structure={"acts": 3, "beats_per_act": [2, 2, 2]},
        default_characters=[],
        default_beats=[],
        is_public=False,
        is_system=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
async def mock_media_asset():
    """Create a mock media asset."""
    return MediaAsset(
        id=str(uuid4()),
        source_id=str(uuid4()),
        workspace_id="test-workspace",
        storage_key="test_video.mp4",
        checksum="abc123",
        container="mp4",
        video_codec="h264",
        duration_ms=120000,
        width=1920,
        height=1080,
        asset_role="original",
        validation_status="validated",
    )


@pytest.fixture
async def mock_source_record(mock_media_asset):
    """Create a mock source record."""
    return SourceRecord(
        id=str(uuid4()),
        workspace_id="test-workspace",
        media_asset_id=mock_media_asset.id,
        title="Test Source",
        source_type="local_upload",
    )


@pytest.fixture
async def mock_transcript(mock_source_record):
    """Create a mock transcript with segments."""
    return Transcript(
        id=str(uuid4()),
        source_id=mock_source_record.id,
        full_text="This is a test transcript. It has multiple sentences for testing.",
        language="en",
        provider="test",
        model="test-model",
        version=1,
        status="completed",
        created_at=datetime.now(UTC),
    )


@pytest.fixture
async def mock_transcript_segments(mock_transcript):
    """Create mock transcript segments."""
    return [
        TranscriptSegment(
            id=str(uuid4()),
            transcript_id=mock_transcript.id,
            start_ms=0,
            end_ms=5000,
            text="This is a test transcript.",
            speaker="Speaker 1",
            confidence=0.95,
        ),
        TranscriptSegment(
            id=str(uuid4()),
            transcript_id=mock_transcript.id,
            start_ms=5000,
            end_ms=10000,
            text="It has multiple sentences for testing.",
            speaker="Speaker 1",
            confidence=0.92,
        ),
    ]


class TestGeneratedStorySpec:
    """Tests for GeneratedStorySpec validation."""

    def test_valid_story_spec(self):
        """Test creating a valid story spec."""
        spec = GeneratedStorySpec(
            characters=[
                GeneratedCharacter(name="Hero", archetype="protagonist"),
                GeneratedCharacter(name="Villain", archetype="antagonist"),
            ],
            beats=[
                GeneratedBeat(act_number=1, beat_number=1, title="Beginning"),
                GeneratedBeat(act_number=1, beat_number=2, title="Inciting Incident"),
                GeneratedBeat(act_number=2, beat_number=1, title="Middle"),
                GeneratedBeat(act_number=3, beat_number=1, title="Climax"),
                GeneratedBeat(act_number=3, beat_number=2, title="Resolution"),
            ],
        )
        
        assert spec.act_count == 3
        assert spec.beat_count == 5
        assert spec.validate_structure() == []

    def test_invalid_act_count(self):
        """Test validation fails with wrong act count."""
        spec = GeneratedStorySpec(
            characters=[GeneratedCharacter(name="Hero")],
            beats=[
                GeneratedBeat(act_number=1, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=2, beat_number=1, title="Beat 2"),
            ],
        )
        
        errors = spec.validate_structure()
        assert any("Expected 3 acts" in e for e in errors)

    def test_invalid_beat_count_too_few(self):
        """Test validation fails with too few beats."""
        spec = GeneratedStorySpec(
            characters=[GeneratedCharacter(name="Hero")],
            beats=[
                GeneratedBeat(act_number=1, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=2, beat_number=1, title="Beat 2"),
                GeneratedBeat(act_number=3, beat_number=1, title="Beat 3"),
            ],
        )
        
        errors = spec.validate_structure()
        assert any("outside range 5-15" in e for e in errors)

    def test_invalid_beat_count_too_many(self):
        """Test validation fails with too many beats."""
        beats = [
            GeneratedBeat(act_number=1, beat_number=1, title=f"Beat {i}")
            for i in range(16)
        ]
        spec = GeneratedStorySpec(
            characters=[GeneratedCharacter(name="Hero")],
            beats=beats,
        )
        
        errors = spec.validate_structure()
        assert any("outside range 5-15" in e for e in errors)

    def test_empty_act(self):
        """Test validation fails when an act has no beats."""
        spec = GeneratedStorySpec(
            characters=[GeneratedCharacter(name="Hero")],
            beats=[
                # Act 1 has NO beats - starts at act 2
                GeneratedBeat(act_number=2, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=2, beat_number=2, title="Beat 2"),
                GeneratedBeat(act_number=3, beat_number=1, title="Beat 3"),
                GeneratedBeat(act_number=3, beat_number=2, title="Beat 4"),
                GeneratedBeat(act_number=3, beat_number=3, title="Beat 5"),
            ],
        )
        
        errors = spec.validate_structure()
        assert any("Act 1 has no beats" in e for e in errors)

    def test_non_sequential_beats(self):
        """Test validation fails with non-sequential beat numbers."""
        spec = GeneratedStorySpec(
            characters=[GeneratedCharacter(name="Hero")],
            beats=[
                GeneratedBeat(act_number=1, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=1, beat_number=3, title="Beat 3"),  # Skip 2
                GeneratedBeat(act_number=2, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=3, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=3, beat_number=2, title="Beat 2"),
            ],
        )
        
        errors = spec.validate_structure()
        assert any("not sequential" in e for e in errors)


class TestStoryGenerator:
    """Tests for StoryGenerator service."""

    @pytest.fixture
    async def generator(self, mock_db_session, story_repo):
        """Create a StoryGenerator with mocked dependencies."""
        with patch('app.services.story_generator.StoryRepository', return_value=story_repo):
            with patch('app.services.story_generator.get_settings') as mock_settings:
                settings = MagicMock()
                settings.story_generation_default_provider = "mock"
                settings.story_generation_default_model = "mock-model"
                settings.story_generation_temperature = 0.7
                settings.story_generation_max_tokens = 4000
                mock_settings.return_value = settings
                
                generator = StoryGenerator(mock_db_session)
                generator.repo = story_repo
                return generator

    async def test_build_generation_context(
        self,
        generator,
        sample_story,
        sample_template,
        mock_media_asset,
        mock_source_record,
        mock_transcript,
        mock_transcript_segments,
    ):
        """Test context assembly from story, template, candidates, transcript, keyframes."""
        story_id = UUID(sample_story.id)
        
        # Setup repo mocks
        generator.repo.get_story_by_id = AsyncMock(return_value=sample_story)
        generator.repo.get_template_by_id = AsyncMock(return_value=sample_template)
        generator.repo.list_characters = AsyncMock(return_value=[])
        
        # Setup session execute for media asset, source, transcript, segments
        mock_result = MagicMock()
        
        # Media asset query
        mock_media_result = MagicMock()
        mock_media_result.scalar_one_or_none.return_value = mock_media_asset
        
        # Source record query
        mock_source_result = MagicMock()
        mock_source_result.scalar_one_or_none.return_value = mock_source_record
        
        # Transcript query
        mock_transcript_result = MagicMock()
        mock_transcript_result.scalar_one_or_none.return_value = mock_transcript
        
        # Segments query
        mock_segments_result = MagicMock()
        mock_segments_result.scalars.return_value.all.return_value = mock_transcript_segments
        
        # Make session.execute return appropriate results based on query
        call_count = 0
        async def mock_execute(query):
            nonlocal call_count
            call_count += 1
            if call_count == 1:  # Media asset
                return mock_media_result
            elif call_count == 2:  # Source record
                return mock_source_result
            elif call_count == 3:  # Transcript
                return mock_transcript_result
            elif call_count == 4:  # Segments
                return mock_segments_result
            return MagicMock()
        
        generator.session.execute = mock_execute
        
        context = await generator.build_generation_context(
            story_id=story_id,
            candidate_media_asset_ids=[UUID(mock_media_asset.id)],
        )
        
        assert context.story["id"] == sample_story.id
        assert context.story["title"] == "Test Story"
        assert context.template is not None
        assert context.template["name"] == "Test Template"
        assert len(context.candidates) == 1
        assert context.transcript is not None
        assert mock_media_asset.id in context.transcript

    async def test_build_prompt(self, generator, sample_story, sample_template):
        """Test prompt building from context."""
        context = GenerationContext(
            story={
                "id": sample_story.id,
                "title": sample_story.title,
                "content_profile": "screenplay",
                "logline": sample_story.logline,
                "synopsis": sample_story.synopsis,
                "genre": sample_story.genre,
                "target_audience": sample_story.target_audience,
                "target_length_minutes": sample_story.target_length_minutes,
                "story_metadata": {},
            },
            template={
                "id": sample_template.id,
                "name": sample_template.name,
                "description": sample_template.description,
                "category": sample_template.category,
                "structure": sample_template.structure,
                "default_characters": [],
                "default_beats": [],
            },
            candidates=[{"media_asset_id": str(uuid4()), "duration_seconds": 120}],
            transcript={},
            keyframes={},
            characters=[],
            media_assets=[],
        )
        
        prompt = generator.build_prompt(
            context=context,
            custom_instructions="Focus on character development",
        )
        
        assert "Test Story" in prompt
        assert "Test Template" in prompt
        assert "Focus on character development" in prompt
        assert "GeneratedStorySpec" in prompt

    async def test_validate_generation_output(self, generator):
        """Test output validation against schema."""
        context = GenerationContext(
            story={}, template=None, candidates=[], transcript={}, keyframes={}, 
            characters=[], media_assets=[]
        )
        
        # Valid JSON output
        raw_output = json.dumps({
            "characters": [{"name": "Hero", "archetype": "protagonist"}],
            "beats": [
                {"act_number": 1, "beat_number": 1, "title": "Beat 1"},
                {"act_number": 2, "beat_number": 1, "title": "Beat 2"},
                {"act_number": 3, "beat_number": 1, "title": "Beat 3"},
                {"act_number": 1, "beat_number": 2, "title": "Beat 4"},
                {"act_number": 2, "beat_number": 2, "title": "Beat 5"},
            ],
        })
        
        spec = generator.validate_generation_output(raw_output, context)
        
        assert isinstance(spec, GeneratedStorySpec)
        assert len(spec.characters) == 1
        assert len(spec.beats) == 5
        assert spec.characters[0].name == "Hero"

    async def test_validate_generation_output_with_markdown(self, generator):
        """Test parsing JSON from markdown code blocks."""
        context = GenerationContext(
            story={}, template=None, candidates=[], transcript={}, keyframes={}, 
            characters=[], media_assets=[]
        )
        
        raw_output = '''```json
{
"characters": [{"name": "Hero", "archetype": "protagonist"}],
"beats": [
    {"act_number": 1, "beat_number": 1, "title": "Beat 1"},
    {"act_number": 2, "beat_number": 1, "title": "Beat 2"},
    {"act_number": 3, "beat_number": 1, "title": "Beat 3"},
    {"act_number": 1, "beat_number": 2, "title": "Beat 4"},
    {"act_number": 2, "beat_number": 2, "title": "Beat 5"}
]
}
```'''
        
        spec = generator.validate_generation_output(raw_output, context)
        
        assert isinstance(spec, GeneratedStorySpec)
        assert len(spec.beats) == 5

    async def test_validate_generation_output_invalid_json(self, generator):
        """Test validation fails with invalid JSON."""
        context = GenerationContext(
            story={}, template=None, candidates=[], transcript={}, keyframes={}, 
            characters=[], media_assets=[]
        )
        
        raw_output = "This is not JSON at all"
        
        with pytest.raises(ValueError, match="Failed to parse JSON"):
            generator.validate_generation_output(raw_output, context)

    async def test_validate_generation_output_invalid_structure(self, generator):
        """Test validation fails with invalid story structure."""
        context = GenerationContext(
            story={}, template=None, candidates=[], transcript={}, keyframes={}, 
            characters=[], media_assets=[]
        )
        
        raw_output = json.dumps({
            "characters": [{"name": "Hero"}],
            "beats": [{"act_number": 1, "beat_number": 1, "title": "Only beat"}],
        })
        
        with pytest.raises(ValueError, match="Structure validation failed"):
            generator.validate_generation_output(raw_output, context)

    async def test_call_provider(self, generator):
        """Test provider integration."""
        mock_provider = MockStoryProvider()
        
        with patch('app.services.story_generator.get_provider_registry') as mock_registry:
            mock_registry.return_value.get.return_value = mock_provider
            
            response = await generator.call_provider(
                prompt="Test prompt",
                provider_id="mock",
            )
            
            assert isinstance(response, StoryGenerationResponse)
            assert response.content is not None

    async def test_persist_generation(self, generator, sample_story):
        """Test persistence of generated characters and beats."""
        story_id = UUID(sample_story.id)
        
        spec = GeneratedStorySpec(
            characters=[
                GeneratedCharacter(name="Hero", archetype="protagonist"),
                GeneratedCharacter(name="Villain", archetype="antagonist"),
            ],
            beats=[
                GeneratedBeat(act_number=1, beat_number=1, title="Beat 1", beat_type="scene"),
                GeneratedBeat(act_number=2, beat_number=1, title="Beat 2", beat_type="scene"),
                GeneratedBeat(act_number=3, beat_number=1, title="Beat 3", beat_type="scene"),
                GeneratedBeat(act_number=1, beat_number=2, title="Beat 4", beat_type="scene"),
                GeneratedBeat(act_number=2, beat_number=2, title="Beat 5", beat_type="scene"),
            ],
            logline="Test logline",
            synopsis="Test synopsis",
        )
        
        generation = StoryGeneration(
            id=str(uuid4()),
            story_id=story_id,
            generation_type="full_story",
            prompt="Test prompt",
            provider="mock",
            model="mock-model",
            status="running",
        )
        
        generator.repo.delete_characters_by_story = AsyncMock(return_value=0)
        generator.repo.delete_beats_by_story = AsyncMock(return_value=0)
        generator.repo.create_character = AsyncMock(side_effect=lambda **kwargs: StoryCharacter(**kwargs))
        generator.repo.create_beat = AsyncMock(side_effect=lambda **kwargs: StoryBeat(**kwargs))
        generator.repo.update_story = AsyncMock(return_value=sample_story)
        
        characters, beats = await generator.persist_generation(
            story_id=story_id,
            spec=spec,
            generation_record=generation,
            provider="mock",
            model="mock-model",
        )
        
        assert len(characters) == 2
        assert len(beats) == 5
        generator.repo.delete_characters_by_story.assert_called_once()
        generator.repo.delete_beats_by_story.assert_called_once()
        assert generator.repo.create_character.call_count == 2
        assert generator.repo.create_beat.call_count == 5
        generator.repo.update_story.assert_called_once()

    async def test_generate_story_full_flow(self, generator, sample_story, sample_template):
        """Test full generation orchestration."""
        story_id = UUID(sample_story.id)
        template_id = UUID(sample_template.id)
        
        # Mock all the internal methods
        generator.build_generation_context = AsyncMock(return_value=GenerationContext(
            story={}, template=None, candidates=[], transcript={}, keyframes={}, 
            characters=[], media_assets=[]
        ))
        generator.build_prompt = MagicMock(return_value="Test prompt")
        generator.call_provider = AsyncMock(return_value=StoryGenerationResponse(
            content=json.dumps({
                "characters": [{"name": "Hero", "archetype": "protagonist"}],
                "beats": [
                    {"act_number": 1, "beat_number": 1, "title": "Beat 1"},
                    {"act_number": 2, "beat_number": 1, "title": "Beat 2"},
                    {"act_number": 3, "beat_number": 1, "title": "Beat 3"},
                    {"act_number": 1, "beat_number": 2, "title": "Beat 4"},
                    {"act_number": 2, "beat_number": 2, "title": "Beat 5"},
                ],
            }),
            tokens_input=100,
            tokens_output=200,
            cost_estimate_usd=0.01,
            latency_ms=500,
            model_id="mock-model",
        ))
        generator.validate_generation_output = MagicMock(return_value=GeneratedStorySpec(
            characters=[GeneratedCharacter(name="Hero", archetype="protagonist")],
            beats=[
                GeneratedBeat(act_number=1, beat_number=1, title="Beat 1"),
                GeneratedBeat(act_number=2, beat_number=1, title="Beat 2"),
                GeneratedBeat(act_number=3, beat_number=1, title="Beat 3"),
                GeneratedBeat(act_number=1, beat_number=2, title="Beat 4"),
                GeneratedBeat(act_number=2, beat_number=2, title="Beat 5"),
            ],
        ))
        # Create a mock generation record that will be updated
        mock_generation = StoryGeneration(
            id=str(uuid4()),
            story_id=story_id,
            generation_type="full_story",
            prompt="Test prompt",
            provider="mock",
            model="mock-model",
            status="running",
        )
        
        async def mock_persist_generation(*args, **kwargs):
            # Simulate what persist_generation does: update status to completed
            mock_generation.status = "completed"
            mock_generation.completed_at = datetime.now(UTC)
            return [], []
        
        generator.persist_generation = AsyncMock(side_effect=mock_persist_generation)
        generator.repo.create_generation = AsyncMock(return_value=mock_generation)
        generator.repo.update_story = AsyncMock(return_value=sample_story)
        
        result = await generator.generate_story(
            story_id=story_id,
            template_id=template_id,
        )
        
        assert result is not None
        # persist_generation updates the generation status to "completed"
        assert mock_generation.status == "completed"
        generator.build_generation_context.assert_called_once()
        generator.build_prompt.assert_called_once()
        generator.call_provider.assert_called_once()
        generator.validate_generation_output.assert_called_once()
        generator.persist_generation.assert_called_once()

    async def test_generate_story_handles_failure(self, generator, sample_story):
        """Test generation failure handling."""
        story_id = UUID(sample_story.id)
        
        generator.repo.create_generation = AsyncMock(return_value=StoryGeneration(
            id=str(uuid4()),
            story_id=story_id,
            generation_type="full_story",
            prompt="Test prompt",
            provider="mock",
            model="mock-model",
            status="running",
        ))
        generator.build_generation_context = AsyncMock(side_effect=Exception("Context error"))
        
        with pytest.raises(Exception, match="Context error"):
            await generator.generate_story(story_id=story_id)
        
        # Generation record should be updated to failed
        # (This is tested in the integration test where we can check DB state)


class TestGenerateStoryTask:
    """Tests for the async task entry point."""

    @pytest.fixture
    async def mock_session(self):
        session = AsyncMock()
        return session

    async def test_generate_story_task(self, mock_session):
        """Test the async task wrapper."""
        from app.services.story_generator import generate_story_task
        
        with patch('app.services.story_generator.StoryGenerator') as mock_generator_class:
            mock_generator = AsyncMock()
            mock_generator.generate_story = AsyncMock(return_value=StoryGeneration(
                id=str(uuid4()),
                story_id=str(uuid4()),
                generation_type="full_story",
                prompt="Test prompt",
                provider="mock",
                model="mock-model",
                status="completed",
                parsed_output={
                    "beats": [{"title": "Beat 1"}, {"title": "Beat 2"}],
                    "characters": [{"name": "Hero"}],
                },
            ))
            mock_generator_class.return_value = mock_generator
            
            result = await generate_story_task(
                session=mock_session,
                story_id=str(uuid4()),
            )
            
            assert "generation_id" in result
            assert result["status"] == "completed"
            assert result["beats_created"] == 2
            assert result["characters_created"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])