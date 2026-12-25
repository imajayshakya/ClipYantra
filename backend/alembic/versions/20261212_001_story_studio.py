"""AI-STORY-STUDIO-FOUNDATION-v1: Story Studio tables.

Revision ID: 20261212_001
Revises: 20261206_proc001_candidates
Create Date: 2026-12-12

"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "20261212_001"
down_revision: str = "20261206_proc001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


def upgrade() -> None:
    # Story Templates table
    op.create_table(
        "story_templates",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("structure", sa.JSON(), nullable=False),
        sa.Column("default_characters", sa.JSON(), nullable=False),
        sa.Column("default_beats", sa.JSON(), nullable=False),
        sa.Column("is_public", sa.Boolean(), nullable=False, default=False),
        sa.Column("is_system", sa.Boolean(), nullable=False, default=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_story_templates_workspace",
        "story_templates",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_story_templates_category",
        "story_templates",
        ["category"],
        unique=False,
    )
    op.create_index(
        "ix_story_templates_public",
        "story_templates",
        ["is_public"],
        unique=False,
    )

    # Stories table
    op.create_table(
        "stories",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("template_id", sa.String(length=36), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("logline", sa.Text(), nullable=True),
        sa.Column("synopsis", sa.Text(), nullable=True),
        sa.Column("genre", sa.String(length=100), nullable=True),
        sa.Column("target_audience", sa.String(length=200), nullable=True),
        sa.Column("target_length_minutes", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="draft"),
        sa.Column("story_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["template_id"],
            ["story_templates.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_stories_workspace",
        "stories",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        "ix_stories_owner",
        "stories",
        ["owner_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_stories_status",
        "stories",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_stories_template",
        "stories",
        ["template_id"],
        unique=False,
    )

    # Story Characters table
    op.create_table(
        "story_characters",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("story_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("archetype", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("personality_traits", sa.JSON(), nullable=False),
        sa.Column("backstory", sa.Text(), nullable=True),
        sa.Column("goals", sa.JSON(), nullable=False),
        sa.Column("conflicts", sa.JSON(), nullable=False),
        sa.Column("visual_references", sa.JSON(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["story_id"],
            ["stories.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_story_characters_story",
        "story_characters",
        ["story_id"],
        unique=False,
    )
    op.create_index(
        "ix_story_characters_archetype",
        "story_characters",
        ["archetype"],
        unique=False,
    )

    # Story Beats table
    op.create_table(
        "story_beats",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("story_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("beat_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("characters", sa.JSON(), nullable=False),
        sa.Column("location", sa.String(length=200), nullable=True),
        sa.Column("time_of_day", sa.String(length=50), nullable=True),
        sa.Column("duration_estimate_minutes", sa.Integer(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["story_id"],
            ["stories.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_story_beats_story",
        "story_beats",
        ["story_id"],
        unique=False,
    )
    op.create_index(
        "ix_story_beats_position",
        "story_beats",
        ["story_id", "position"],
        unique=False,
    )
    op.create_index(
        "ix_story_beats_type",
        "story_beats",
        ["beat_type"],
        unique=False,
    )

    # Story Generations table
    op.create_table(
        "story_generations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("story_id", sa.String(length=36), nullable=False),
        sa.Column("job_id", sa.String(length=36), nullable=True),
        sa.Column("generation_type", sa.String(length=64), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=True),
        sa.Column("model", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="pending"),
        sa.Column("output", sa.Text(), nullable=True),
        sa.Column("parsed_output", sa.JSON(), nullable=True),
        sa.Column("error", sa.JSON(), nullable=True),
        sa.Column("tokens_input", sa.Integer(), nullable=True),
        sa.Column("tokens_output", sa.Integer(), nullable=True),
        sa.Column("cost_estimate_usd", sa.Numeric(precision=10, scale=6), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["processing_jobs.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["story_id"],
            ["stories.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_story_generations_story",
        "story_generations",
        ["story_id"],
        unique=False,
    )
    op.create_index(
        "ix_story_generations_status",
        "story_generations",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_story_generations_job",
        "story_generations",
        ["job_id"],
        unique=False,
    )

    # Seed 4 system templates (one per content profile)
    op.bulk_insert(
        sa.table(
            "story_templates",
            sa.column("id", sa.String(36)),
            sa.column("workspace_id", sa.String(36)),
            sa.column("name", sa.String(200)),
            sa.column("description", sa.Text()),
            sa.column("category", sa.String(100)),
            sa.column("structure", sa.JSON()),
            sa.column("default_characters", sa.JSON()),
            sa.column("default_beats", sa.JSON()),
            sa.column("is_public", sa.Boolean()),
            sa.column("is_system", sa.Boolean()),
            sa.column("created_at", sa.DateTime(timezone=True)),
            sa.column("updated_at", sa.DateTime(timezone=True)),
        ),
        [
            {
                "id": new_uuid(),
                "workspace_id": None,
                "name": "Screenplay - Three Act Structure",
                "description": "Classic Hollywood three-act screenplay structure for feature films and TV pilots",
                "category": "screenplay",
                "structure": {
                    "acts": 3,
                    "beatsPerAct": 5,
                    "beatTemplates": [
                        {"title": "Opening Image", "description": "Establish the world and tone", "order": 1, "act": 1},
                        {"title": "Inciting Incident", "description": "The event that disrupts the status quo", "order": 2, "act": 1},
                        {"title": "First Plot Point", "description": "Protagonist commits to the journey", "order": 3, "act": 1},
                        {"title": "First Pinch Point", "description": "Antagonist shows their power", "order": 4, "act": 2},
                        {"title": "Midpoint", "description": "Major shift - false victory or defeat", "order": 5, "act": 2},
                        {"title": "Second Pinch Point", "description": "Stakes escalate, all seems lost", "order": 6, "act": 2},
                        {"title": "Second Plot Point", "description": "Final piece of info for the climax", "order": 7, "act": 3},
                        {"title": "Climax", "description": "Final confrontation", "order": 8, "act": 3},
                        {"title": "Resolution", "description": "New equilibrium established", "order": 9, "act": 3},
                    ],
                },
                "default_characters": [
                    {"archetype": "protagonist", "description": "The main character driving the story"},
                    {"archetype": "antagonist", "description": "The force opposing the protagonist"},
                    {"archetype": "mentor", "description": "Guide who helps the protagonist"},
                    {"archetype": "ally", "description": "Friend or companion supporting the protagonist"},
                    {"archetype": "love_interest", "description": "Romantic interest adding stakes"},
                ],
                "default_beats": [],
                "is_public": True,
                "is_system": True,
                "created_at": utc_now(),
                "updated_at": utc_now(),
            },
            {
                "id": new_uuid(),
                "workspace_id": None,
                "name": "Novel - Hero's Journey (12 Stages)",
                "description": "Campbell's monomyth adapted for novel writing with 12 detailed stages",
                "category": "novel",
                "structure": {
                    "acts": 3,
                    "beatsPerAct": 4,
                    "beatTemplates": [
                        {"title": "Ordinary World", "description": "Hero's normal life before the adventure", "order": 1, "act": 1},
                        {"title": "Call to Adventure", "description": "The challenge appears", "order": 2, "act": 1},
                        {"title": "Refusal of the Call", "description": "Hero hesitates or refuses", "order": 3, "act": 1},
                        {"title": "Meeting the Mentor", "description": "Guidance and preparation", "order": 4, "act": 1},
                        {"title": "Crossing the Threshold", "description": "Commitment to the journey", "order": 5, "act": 2},
                        {"title": "Tests, Allies, Enemies", "description": "Learning the rules of the new world", "order": 6, "act": 2},
                        {"title": "Approach to Inmost Cave", "description": "Preparation for major challenge", "order": 7, "act": 2},
                        {"title": "Ordeal", "description": "Major crisis - death and rebirth", "order": 8, "act": 2},
                        {"title": "Reward", "description": "Gaining the prize", "order": 9, "act": 3},
                        {"title": "The Road Back", "description": "Return journey with complications", "order": 10, "act": 3},
                        {"title": "Resurrection", "description": "Final test and purification", "order": 11, "act": 3},
                        {"title": "Return with Elixir", "description": "Hero returns transformed", "order": 12, "act": 3},
                    ],
                },
                "default_characters": [
                    {"archetype": "protagonist", "description": "The hero on the journey"},
                    {"archetype": "mentor", "description": "Guide providing wisdom and tools"},
                    {"archetype": "ally", "description": "Companion on the journey"},
                    {"archetype": "herald", "description": "Brings the call to adventure"},
                    {"archetype": "threshold_guardian", "description": "Tests the hero's resolve"},
                    {"archetype": "shadow", "description": "Represents the hero's dark side"},
                    {"archetype": "trickster", "description": "Provides comic relief and chaos"},
                ],
                "default_beats": [],
                "is_public": True,
                "is_system": True,
                "created_at": utc_now(),
                "updated_at": utc_now(),
            },
            {
                "id": new_uuid(),
                "workspace_id": None,
                "name": "Short Story - Save the Cat Beat Sheet",
                "description": "Blake Snyder's 15-beat structure adapted for short-form storytelling",
                "category": "short_story",
                "structure": {
                    "acts": 3,
                    "beatsPerAct": 5,
                    "beatTemplates": [
                        {"title": "Opening Image", "description": "Snapshot of the world before", "order": 1, "act": 1},
                        {"title": "Theme Stated", "description": "Hint at the story's central theme", "order": 2, "act": 1},
                        {"title": "Setup", "description": "Introduce protagonist and their world", "order": 3, "act": 1},
                        {"title": "Catalyst", "description": "Inciting incident that changes everything", "order": 4, "act": 1},
                        {"title": "Debate", "description": "Protagonist weighs the journey", "order": 5, "act": 1},
                        {"title": "Break into Two", "description": "Protagonist commits to action", "order": 6, "act": 2},
                        {"title": "B Story", "description": "Subplot / relationship thread", "order": 7, "act": 2},
                        {"title": "Fun and Games", "description": "Promise of the premise delivered", "order": 8, "act": 2},
                        {"title": "Midpoint", "description": "Stakes raised - victory or defeat", "order": 9, "act": 2},
                        {"title": "Bad Guys Close In", "description": "Pressure mounts from all sides", "order": 10, "act": 2},
                        {"title": "All Is Lost", "description": "Darkest moment - seeming defeat", "order": 11, "act": 3},
                        {"title": "Dark Night of the Soul", "description": "Protagonist's internal crisis", "order": 12, "act": 3},
                        {"title": "Break into Three", "description": "New insight / solution found", "order": 13, "act": 3},
                        {"title": "Finale", "description": "Climactic confrontation", "order": 14, "act": 3},
                        {"title": "Final Image", "description": "Mirror of opening - transformed world", "order": 15, "act": 3},
                    ],
                },
                "default_characters": [
                    {"archetype": "protagonist", "description": "Main character with clear want and need"},
                    {"archetype": "antagonist", "description": "Force opposing the protagonist's goal"},
                    {"archetype": "ally", "description": "Helper in the B story"},
                    {"archetype": "mentor", "description": "Voice of the theme"},
                ],
                "default_beats": [],
                "is_public": True,
                "is_system": True,
                "created_at": utc_now(),
                "updated_at": utc_now(),
            },
            {
                "id": new_uuid(),
                "workspace_id": None,
                "name": "Series - Episodic Structure",
                "description": "Structure for episodic TV/series with season and episode arcs",
                "category": "series",
                "structure": {
                    "acts": 4,
                    "beatsPerAct": 4,
                    "beatTemplates": [
                        {"title": "Series Hook", "description": "Core concept that sustains the series", "order": 1, "act": 1},
                        {"title": "Pilot Inciting Incident", "description": "Event launching the series", "order": 2, "act": 1},
                        {"title": "Character Introductions", "description": "Establish ensemble and dynamics", "order": 3, "act": 1},
                        {"title": "Season Arc Setup", "description": "Long-term story question posed", "order": 4, "act": 1},
                        {"title": "Episode 2-4: Exploration", "description": "World-building and character deepening", "order": 5, "act": 2},
                        {"title": "Mid-Season Twist", "description": "Major revelation changing direction", "order": 6, "act": 2},
                        {"title": "Episode 6-8: Complications", "description": "Rising stakes and character tests", "order": 7, "act": 2},
                        {"title": "Season Midpoint", "description": "Point of no return for season arc", "order": 8, "act": 2},
                        {"title": "Episode 10-12: Convergence", "description": "Storylines converge toward climax", "order": 9, "act": 3},
                        {"title": "Penultimate Crisis", "description": "Seeming defeat before finale", "order": 10, "act": 3},
                        {"title": "Season Finale Part 1", "description": "Climax begins - major confrontations", "order": 11, "act": 3},
                        {"title": "Season Finale Part 2", "description": "Resolution and setup for next season", "order": 12, "act": 3},
                        {"title": "Series B Story Setup", "description": "Long-running thread for future seasons", "order": 13, "act": 4},
                        {"title": "Character Arc Closure", "description": "Season-long arcs resolved", "order": 14, "act": 4},
                        {"title": "Next Season Hook", "description": "Tease for continuation", "order": 15, "act": 4},
                    ],
                },
                "default_characters": [
                    {"archetype": "protagonist", "description": "Central character of the series"},
                    {"archetype": "co_protagonist", "description": "Second lead with own arc"},
                    {"archetype": "antagonist", "description": "Recurring opposition force"},
                    {"archetype": "mentor", "description": "Authority figure or guide"},
                    {"archetype": "ensemble_regular", "description": "Supporting cast member"},
                ],
                "default_beats": [],
                "is_public": True,
                "is_system": True,
                "created_at": utc_now(),
                "updated_at": utc_now(),
            },
        ],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_story_generations_job",
        table_name="story_generations",
    )
    op.drop_index(
        "ix_story_generations_status",
        table_name="story_generations",
    )
    op.drop_index(
        "ix_story_generations_story",
        table_name="story_generations",
    )
    op.drop_table("story_generations")

    op.drop_index(
        "ix_story_beats_type",
        table_name="story_beats",
    )
    op.drop_index(
        "ix_story_beats_position",
        table_name="story_beats",
    )
    op.drop_index(
        "ix_story_beats_story",
        table_name="story_beats",
    )
    op.drop_table("story_beats")

    op.drop_index(
        "ix_story_characters_archetype",
        table_name="story_characters",
    )
    op.drop_index(
        "ix_story_characters_story",
        table_name="story_characters",
    )
    op.drop_table("story_characters")

    op.drop_index(
        "ix_stories_template",
        table_name="stories",
    )
    op.drop_index(
        "ix_stories_status",
        table_name="stories",
    )
    op.drop_index(
        "ix_stories_owner",
        table_name="stories",
    )
    op.drop_index(
        "ix_stories_workspace",
        table_name="stories",
    )
    op.drop_table("stories")

    op.drop_index(
        "ix_story_templates_public",
        table_name="story_templates",
    )
    op.drop_index(
        "ix_story_templates_category",
        table_name="story_templates",
    )
    op.drop_index(
        "ix_story_templates_workspace",
        table_name="story_templates",
    )
    op.drop_table("story_templates")