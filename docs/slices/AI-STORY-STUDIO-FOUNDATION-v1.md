# AI STORY STUDIO FOUNDATION v1 — Slice Specification

**Status:** PROPOSED — Requires explicit approval at each gate  
**Date:** 2026-12-10  
**Gate sequence:** Requirements → UX/Design → Architecture → Contracts → Scaffold → Slice Plan → Implementation → Verification → Acceptance  
**Dependencies:** PROC-001 (ACCEPTED), ING-004 (ACCEPTED), DEF-ING-003-001 (ACCEPTED), JOB-001 (ACCEPTED)

---

## 1. Problem Statement & Goals

### 1.1 Problem
Creators need an integrated **AI Story Studio** to transform long-form content into structured short-form narratives with AI-assisted storyboarding, character development, and clip sequencing — before rendering and publishing. Currently, ClipYantra has deterministic candidate analysis (PROC-001) but no creative authoring workspace.

### 1.2 Goals (MVP Scope)
- **Story workspace**: Visual storyboard canvas with timeline, character cards, and scene sequencing
- **AI-assisted storyboarding**: Generate story beats, character arcs, and clip sequences from PROC-001 candidates
- **Character library**: Persistent character profiles with traits, voice references, and visual references
- **Story templates**: Pre-built structures for Podcast, Educational, Gaming, Entertainment formats
- **Integration**: Reuse PROC-001 candidates, ING-004 keyframes, transcription, media library, auth, job orchestration
- **Export**: Structured story spec → Clip Studio (EDIT-001) → Render (REN-001) → Publish (PUB-001)

### 1.3 Non-Goals (Explicitly Out of Scope)
- Video rendering/editing (EDIT-001, REN-001)
- Caption generation/styling
- B-roll generation/insertion
- Publishing workflow
- Real-time collaboration
- Multi-workspace story sharing

---

## 2. Integration Points (Reuse Existing)

| ClipYantra System | Reuse Point | Notes |
|---|---|---|
| **Authentication** | `AuthPrincipal`, workspace membership, owner checks | Story workspace scoped to workspace |
| **Media Library** | `SourceVideo`, `MediaAsset`, `SourceRights` | Stories reference existing media assets |
| **Job Orchestration** | `ProcessingJob`, `JobRepository`, Celery tasks | Story generation as async job with checkpoints |
| **Transcription** | `Transcript`, `TranscriptSegment`, word alignments | Source text for story generation |
| **Scene/Keyframes** | `Scene`, `Keyframe` (ING-004) | Visual references for storyboard panels |
| **Candidate Analysis** | `ClipCandidate`, `ModelEvaluation` (PROC-001) | Starting clips for story sequencing |
| **Provider Registry** | `CapabilityRegistry`, `EvaluationProvider` | AI story generation via existing providers |
| **Storage** | `StorageProvider` (local/Azure Blob) | Story assets, exports, thumbnails |
| **Editor (future)** | Clip Studio timeline, tracks | Story spec feeds into EDIT-001 |

---

## 3. Data Models (Database Extensions)

### 3.1 Core Tables

#### `stories` — Story project container
```sql
CREATE TABLE stories (
    story_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(workspace_id) ON DELETE CASCADE,
    source_video_id UUID NOT NULL REFERENCES source_videos(source_id) ON DELETE RESTRICT,
    media_asset_id UUID NOT NULL REFERENCES media_assets(media_asset_id) ON DELETE RESTRICT,
    title VARCHAR(256) NOT NULL,
    logline TEXT, -- one-sentence hook
    format VARCHAR(32) NOT NULL, -- 'reel', 'short', 'tiktok'
    target_duration_sec INTEGER NOT NULL CHECK (target_duration_sec BETWEEN 15 AND 180),
    content_profile VARCHAR(32) NOT NULL, -- podcast_interview, educational_technical, gaming, entertainment_funny
    status VARCHAR(32) NOT NULL DEFAULT 'draft', -- draft, storyboarded, ready_for_edit, archived
    template_id UUID REFERENCES story_templates(template_id) ON DELETE SET NULL,
    created_by UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version INTEGER NOT NULL DEFAULT 1 -- optimistic locking
);

CREATE INDEX idx_stories_workspace ON stories(workspace_id);
CREATE INDEX idx_stories_source ON stories(source_video_id);
CREATE INDEX idx_stories_status ON stories(status);
```

#### `story_templates` — Reusable story structures
```sql
CREATE TABLE story_templates (
    template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(workspace_id) ON DELETE CASCADE, -- NULL = global
    name VARCHAR(128) NOT NULL,
    description TEXT,
    content_profile VARCHAR(32) NOT NULL,
    structure JSONB NOT NULL, -- {acts: [{beats: [...]}], characters: [...]}
    is_system BOOLEAN NOT NULL DEFAULT FALSE, -- seeded templates
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed 4 system templates (one per profile)
```

#### `story_characters` — Persistent character library
```sql
CREATE TABLE story_characters (
    character_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(workspace_id) ON DELETE CASCADE,
    story_id UUID REFERENCES stories(story_id) ON DELETE CASCADE, -- NULL = library character
    name VARCHAR(128) NOT NULL,
    role VARCHAR(64), -- protagonist, antagonist, narrator, expert, sidekick
    traits JSONB NOT NULL DEFAULT '{}', -- {tone, expertise, personality, visual_refs}
    voice_reference_key VARCHAR(512), -- storage key for voice sample
    visual_reference_key VARCHAR(512), -- storage key for reference image
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_characters_workspace ON story_characters(workspace_id);
CREATE INDEX idx_characters_story ON story_characters(story_id);
```

#### `story_beats` — Narrative beats within a story
```sql
CREATE TABLE story_beats (
    beat_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    story_id UUID NOT NULL REFERENCES stories(story_id) ON DELETE CASCADE,
    act_index INTEGER NOT NULL, -- 0, 1, 2 (three-act structure)
    beat_index INTEGER NOT NULL, -- order within act
    beat_type VARCHAR(32) NOT NULL, -- hook, setup, conflict, climax, resolution, cta
    title VARCHAR(256) NOT NULL,
    description TEXT,
    candidate_id UUID REFERENCES clip_candidates(candidate_id) ON DELETE SET NULL, -- linked PROC-001 candidate
    keyframe_keys VARCHAR(512)[], -- storage keys for storyboard panel images
    duration_estimate_sec INTEGER, -- estimated screen time
    dialogue TEXT, -- suggested narration/dialogue
    visual_notes TEXT, -- direction for editor
    emotional_arc VARCHAR(32), -- rising, falling, peak, valley
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (story_id, act_index, beat_index)
);

CREATE INDEX idx_beats_story ON story_beats(story_id);
```

#### `story_generations` — AI generation job tracking
```sql
CREATE TABLE story_generations (
    generation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    story_id UUID NOT NULL REFERENCES stories(story_id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES processing_jobs(job_id) ON DELETE CASCADE,
    provider VARCHAR(64) NOT NULL,
    model VARCHAR(128) NOT NULL,
    prompt_version VARCHAR(64) NOT NULL,
    input_context JSONB NOT NULL, -- {candidates, transcript, characters, template}
    output_spec JSONB, -- generated story spec (beats, characters, structure)
    status VARCHAR(32) NOT NULL DEFAULT 'pending', -- pending, running, succeeded, failed
    error_message TEXT,
    tokens_input INTEGER,
    tokens_output INTEGER,
    cost_estimate_usd DECIMAL(10,6),
    latency_ms INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_generations_story ON story_generations(story_id);
CREATE INDEX idx_generations_job ON story_generations(job_id);
```

---

## 4. Backend Contracts (API)

### 4.1 Story CRUD
```
POST   /api/v1/stories                    # Create story from media asset + template
GET    /api/v1/stories                    # List stories (paginated, filterable)
GET    /api/v1/stories/{story_id}         # Get story with beats, characters
PATCH  /api/v1/stories/{story_id}         # Update story metadata (title, format, etc.)
DELETE /api/v1/stories/{story_id}         # Archive story (soft delete)
```

### 4.2 Story Generation (Async Job)
```
POST   /api/v1/stories/{story_id}/generate     # Trigger AI story generation
GET    /api/v1/stories/{story_id}/generation   # Poll generation status (SSE + durable refetch)
POST   /api/v1/stories/{story_id}/regenerate   # Retry with modified params
```

### 4.3 Beat Management
```
GET    /api/v1/stories/{story_id}/beats           # Ordered beats with candidate links
PATCH  /api/v1/stories/{story_id}/beats/{beat_id} # Update beat (title, duration, dialogue, candidate)
POST   /api/v1/stories/{story_id}/beats/reorder   # Drag-drop reorder (act_index, beat_index)
DELETE /api/v1/stories/{story_id}/beats/{beat_id} # Remove beat
```

### 4.4 Character Library
```
GET    /api/v1/workspaces/{workspace_id}/characters     # Library characters
POST   /api/v1/workspaces/{workspace_id}/characters     # Create library character
GET    /api/v1/stories/{story_id}/characters            # Story-specific characters
POST   /api/v1/stories/{story_id}/characters            # Add character to story (from library or new)
PATCH  /api/v1/characters/{character_id}                # Update character
DELETE /api/v1/characters/{character_id}                # Remove from story/library
```

### 4.5 Templates
```
GET    /api/v1/templates                       # List templates (global + workspace)
GET    /api/v1/templates/{template_id}         # Get template structure
POST   /api/v1/workspaces/{workspace_id}/templates  # Create workspace template
```

### 4.6 Export
```
POST   /api/v1/stories/{story_id}/export       # Export story spec for Clip Studio (EDIT-001)
```

---

## 5. Frontend Module Boundaries

### 5.1 Route Structure (Next.js App Router)
```
/studio                          # Story Studio shell
/studio/stories                  # Story list (grid + table toggle)
/studio/stories/new              # Create story wizard (asset picker → template → config)
/studio/stories/[storyId]        # Story workspace (main canvas)
/studio/stories/[storyId]/beats  # Beat timeline (side panel or full)
/studio/stories/[storyId]/chars  # Character manager (drawer)
/studio/library/chars            # Character library (cross-story)
/studio/library/templates        # Template browser
```

### 5.2 Component Architecture

| Module | Components | State/Ownership |
|---|---|---|
| **StoryShell** | `StoryHeader`, `StoryTabs`, `StoryToolbar` | Story metadata, global actions |
| **BeatCanvas** | `BeatTimeline`, `BeatCard`, `BeatDropZone`, `ActDivider` | Beat ordering, candidate linking, drag-drop |
| **CharacterPanel** | `CharacterCard`, `CharacterForm`, `TraitChips`, `RefUpload` | Character CRUD, trait editing, reference uploads |
| **GenerationPanel** | `GenerateButton`, `ProgressStages`, `RegenerateDialog` | Job trigger, SSE progress, retry |
| **TemplatePicker** | `TemplateGrid`, `TemplatePreview`, `TemplateSelect` | Template selection, preview |
| **ExportDialog** | `ExportConfig`, `ExportPreview`, `ExportAction` | Format selection, Clip Studio handoff |

### 5.3 Shared Hooks & State
- `useStory(storyId)` — SWR/React Query for story + beats + characters
- `useStoryGeneration(storyId)` — Job polling, SSE connection
- `useCharacters(workspaceId)` — Character library cache
- `useTemplates(workspaceId)` — Template cache
- `useBeatDragDrop()` — Sortable beat reordering (dnd-kit)

### 5.4 Design System Integration
- Use approved tokens: `color`, `spacing`, `typography`, `radius`, `shadow`
- Components: `Button`, `Card`, `Modal`, `Drawer`, `Tabs`, `Tooltip`, `Dropdown`, `Avatar`, `Badge`, `Progress`, `Skeleton`
- States: loading, empty, error, disabled (with reason), success
- Responsive: Desktop (full canvas), Tablet (stacked panels), Mobile (tabbed)

---

## 6. AI Provider Integration

### 6.1 Generation Prompt Strategy
- **Input context**: PROC-001 candidates (top-N), transcript segments, keyframes, selected template, workspace characters
- **Provider capability**: `story_generation` (new capability in registry)
- **Routing**: Workspace default → profile override → job override
- **Structured output**: Pydantic schema for story spec (beats, characters, structure)
- **Validation**: Evidence grounding (timestamps from transcript), candidate existence, duration bounds

### 6.2 Provider Adapters Needed
- Extend existing provider registry with `StoryGenerationProvider` protocol
- Implement for: NVIDIA API Catalog, Gemini, OpenAI, Anthropic, Groq
- Mocked development first; live integration per provider readiness

---

## 7. Job Orchestration

### 7.1 Generation Job
- **Job kind**: `story_generation`
- **Stages**: load_context (10%) → generate_spec (60%) → validate (80%) → persist (100%)
- **Checkpoints**: Input context hash, generated spec, validation results
- **Idempotency**: `story_id + template_id + candidate_set_hash + provider + model + prompt_version`
- **Lease**: 10 min, max 3 attempts (consistent with PROC-001)

### 7.2 Retry/Regenerate
- Full regeneration: new job, clears previous beats (or versioned)
- Partial: modify beat(s), re-generate subset

---

## 8. Test Strategy

### 8.1 Unit Tests
| Test File | Coverage |
|---|---|
| `test_story_repository.py` | CRUD, queries, optimistic locking |
| `test_beat_repository.py` | Beat ordering, reorder, candidate linking |
| `test_character_repository.py` | Library vs story-scoped, traits JSONB |
| `test_template_repository.py` | Global + workspace templates |
| `test_story_generator.py` | Prompt building, context assembly, schema validation |
| `test_story_export.py` | Clip Studio spec format |

### 8.2 Integration Tests
| Test File | Coverage |
|---|---|
| `test_story_api.py` | All CRUD endpoints, auth, pagination |
| `test_generation_job.py` | Job trigger, polling, SSE, checkpoint, retry |
| `test_beat_dragdrop.py` | Reorder API, optimistic locking |
| `test_character_linking.py` | Library → story, trait inheritance |

### 8.3 Provider Tests (Mocked)
| Test File | Coverage |
|---|---|
| `test_story_provider_mock.py` | Canned responses: valid, partial, malformed, error |
| `test_story_validation.py` | Evidence grounding, candidate refs, duration bounds |

### 8.4 Regression Tests
- PROC-001 candidate proposer unchanged
- ING-004 scene/keyframe access unchanged
- JOB-001 lease/checkpoint behavior unchanged
- Auth/authorization patterns preserved

---

## 9. Security & Rights

- Story creation requires `rights_state = 'declared'` on source media
- Workspace ownership enforced (owner or member with edit role)
- Character voice/visual references: user-owned or authorized only
- Provider API keys server-side only
- Generation cost limits per story (configurable)

---

## 10. Rollback Strategy

| Failure Point | Rollback Action |
|---|---|
| Migration fails | `alembic downgrade -1` — drops 5 new tables |
| Generation job fails | Job marked failed, story status → `draft`, no beats created |
| Validation fails | Generation retry with feedback; max 3 attempts |
| Export fails | Story remains `storyboarded`, manual export retry |
| Character ref upload fails | Transaction rollback, no orphaned storage keys |

---

## 11. Acceptance Criteria (Measurable)

| AC ID | Requirement | Verification |
|---|---|---|
| AC-STORY-001 | Create story from media asset + template → returns story_id | Integration test |
| AC-STORY-002 | List stories with pagination, filter by status/profile | Integration test |
| AC-STORY-003 | Trigger generation job → returns 202 + job_id, SSE progress | Integration test |
| AC-STORY-004 | Generated story has beats (3 acts, 5-15 beats) linked to candidates | Unit + integration |
| AC-STORY-005 | Beat reorder via drag-drop persists act_index/beat_index | Integration test |
| AC-STORY-006 | Character library: create, add to story, edit traits | Integration test |
| AC-STORY-007 | Template browser shows 4 system templates + workspace templates | Integration test |
| AC-STORY-008 | Export produces valid Clip Studio spec (JSON schema) | Unit test |
| AC-STORY-009 | Auth: non-member cannot access story; owner can delete | Integration test |
| AC-STORY-010 | Rights: undeclared media asset blocked at story creation | Integration test |
| AC-STORY-011 | Full test suite passes (new + existing) | `pytest backend/tests/ -x -v` → 0 failures |
| AC-STORY-012 | Frontend type-check, lint, tests pass | `npm run type-check && npm run lint && npm test` |

---

## 12. Files to Create/Modify

### New Files (Backend)
```
backend/app/db/models.py                          # +Story, StoryTemplate, StoryCharacter, StoryBeat, StoryGeneration
backend/alembic/versions/XXXX_story_studio.py     # Migration
backend/app/db/story_repository.py                # Repository methods
backend/app/services/story_generator.py           # Prompt building, provider call, validation
backend/app/services/story_export.py              # Clip Studio spec export
backend/app/api/v1/endpoints/stories.py           # Story CRUD + generation
backend/app/api/v1/endpoints/story_beats.py       # Beat management
backend/app/api/v1/endpoints/story_characters.py  # Character library
backend/app/api/v1/endpoints/story_templates.py   # Templates
backend/app/schemas/story.py                      # Pydantic schemas
backend/app/workers/story_generation_job.py       # Celery task
backend/app/prompts/story_generation/             # 4 profile prompts + base
backend/tests/unit/test_story_*.py                # Unit tests
backend/tests/integration/test_story_*.py         # Integration tests
```

### New Files (Frontend)
```
frontend/app/(studio)/studio/page.tsx                    # Story list
frontend/app/(studio)/studio/stories/new/page.tsx        # Create wizard
frontend/app/(studio)/studio/stories/[storyId]/page.tsx  # Workspace shell
frontend/app/(studio)/studio/stories/[storyId]/beats/page.tsx
frontend/app/(studio)/studio/stories/[storyId]/chars/page.tsx
frontend/app/(studio)/studio/library/chars/page.tsx
frontend/app/(studio)/studio/library/templates/page.tsx
frontend/components/studio/StoryShell.tsx
frontend/components/studio/BeatCanvas.tsx
frontend/components/studio/BeatCard.tsx
frontend/components/studio/BeatTimeline.tsx
frontend/components/studio/CharacterPanel.tsx
frontend/components/studio/CharacterCard.tsx
frontend/components/studio/GenerationPanel.tsx
frontend/components/studio/TemplatePicker.tsx
frontend/components/studio/ExportDialog.tsx
frontend/hooks/useStory.ts
frontend/hooks/useStoryGeneration.ts
frontend/hooks/useCharacters.ts
frontend/hooks/useTemplates.ts
frontend/hooks/useBeatDragDrop.ts
frontend/tests/studio/*.test.tsx                       # Component tests
```

### Modified Files
```
backend/app/db/models.py                              # Add new models
backend/app/workers/__init__.py                       # Register story_generation_job
backend/app/api/v1/api.py                             # Include story routers
backend/app/providers/base.py                         # Add StoryGenerationProvider protocol
backend/app/providers/registry.py                     # Load story providers
backend/app/core/config.py                            # Story generation config
docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md          # This spec
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Traceability rows
docs/engineering/PHASE-STATUS.md                      # Phase status
```

---

## 13. Dependencies (Additive Only)

| Dependency | Purpose | License |
|---|---|---|
| `dnd-kit` (core, sortable, utilities) | Beat drag-drop reordering | MIT |
| `@hello-pangea/dnd` (alternative) | Drag-drop if dnd-kit issues | MIT |
| `zod` (already in deps) | Schema validation | MIT |
| `react-hook-form` (already in deps) | Character/beat forms | MIT |

---

## 14. Approval Gates Required

1. **Requirements Baseline** — `APPROVE REQUIREMENTS STORY-STUDIO v1`
2. **UX Research & Journeys** — `APPROVE UX STORY-STUDIO v1`
3. **Visual Direction Alternatives** — `APPROVE VISUAL DIRECTION STORY-STUDIO v1`
4. **Wireframes & Screen Specs** — `APPROVE WIREFRAMES STORY-STUDIO v1`
5. **Design System Extensions** — `APPROVE DESIGN SYSTEM STORY-STUDIO v1`
6. **Full Design** — `APPROVE DESIGN STORY-STUDIO v1`
7. **Architecture & Data Flow** — `APPROVE ARCHITECTURE STORY-STUDIO v1`
8. **QE Plan** — `APPROVE QE PLAN STORY-STUDIO v1`
9. **Contract Freeze** — `APPROVE CONTRACTS STORY-STUDIO v1`
10. **Placeholder Scaffold** — `APPROVE SCAFFOLD STORY-STUDIO v1`
11. **Slice Planning** — Define vertical slices (e.g., STORY-001 CRUD, STORY-002 Generation, STORY-003 Canvas, STORY-004 Export)
12. **Per-Slice Implementation** — `APPROVE SLICE STORY-XXX`
13. **Slice Acceptance** — `ACCEPT SLICE STORY-XXX`
14. **Release Readiness** — `APPROVE RELEASE STORY-STUDIO v1`

---

## 15. Next Action Required

**Human decision:** Approve requirements baseline for AI STORY STUDIO FOUNDATION v1, or request modifications.

**Token:** `APPROVE REQUIREMENTS STORY-STUDIO v1` (or provide feedback)

No implementation begins until requirements are explicitly approved.