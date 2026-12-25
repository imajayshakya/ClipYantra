# AI Story Studio Foundation v1 — Vertical Slice Plan

**Status:** PROPOSED — Requires explicit approval at Slice Planning gate  
**Date:** 2026-12-12  
**Parent Spec:** `docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md`  
**Dependencies:** FOUND-001, ING-004, PROC-001, DEF-ING-003-001, JOB-001 (ALL ACCEPTED)  
**Gate:** `APPROVE SLICE PLAN STORY-STUDIO v1`

---

## Slice Overview Table

| Slice ID | Name | Scope | ACs Covered | Est. Days | Dependencies |
|---|---|---|---|---|---|
| **STORY-001** | Story CRUD + Templates Foundation | Models, migrations, repositories, CRUD APIs, story list, create wizard, template browser | AC-STORY-001, AC-STORY-002, AC-STORY-007, AC-STORY-009, AC-STORY-010 | 2 | FOUND-001, ING-004 |
| **STORY-002** | AI Story Generation Pipeline | Generation job, provider integration, prompt building, validation, SSE polling, generation panel | AC-STORY-003, AC-STORY-004, AC-STORY-011 (backend) | 2 | STORY-001, JOB-001, Provider Registry |
| **STORY-003** | Beat Canvas + Character Library | Beat timeline, drag-drop reorder, beat cards, character library, character panel, trait editing | AC-STORY-005, AC-STORY-006, AC-STORY-011 (backend), AC-STORY-012 (frontend) | 2 | STORY-001, STORY-002 |
| **STORY-004** | Export + Integration Polish | Clip Studio export, export dialog, end-to-end tests, regression suite, full acceptance | AC-STORY-008, AC-STORY-011 (full), AC-STORY-012 (full) | 1 | STORY-001, STORY-002, STORY-003 |

**Total Estimated Duration:** 7 days (4 slices × 1-2 days each)

---

## Dependency Graph

```
                    ┌─────────────────────────────────────┐
                    │     EXISTING APPROVED SLICES        │
                    │  FOUND-001  ING-004  PROC-001       │
                    │  DEF-ING-003-001  JOB-001           │
                    │  Provider Registry + Capability     │
                    └──────────────┬──────────────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────────────────┐
                    │         STORY-001                   │
                    │  Story CRUD + Templates Foundation  │
                    │  Models, Repos, CRUD API, UI List,  │
                    │  Create Wizard, Template Browser    │
                    └──────────────┬──────────────────────┘
                                   │
               ┌───────────────────┼───────────────────┐
               ▼                   ▼                   ▼
    ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │     STORY-002    │  │     STORY-003    │  │   (Parallel UI   │
    │ AI Generation    │  │ Beat Canvas +    │  │  Components can  │
    │ Pipeline         │  │ Character Library│  │  be built in     │
    │                  │  │                  │  │  parallel)       │
    └────────┬─────────┘  └────────┬─────────┘  └──────────────────┘
             │                     │
             └──────────┬──────────┘
                        ▼
           ┌────────────────────────┐
           │      STORY-004         │
           │ Export + Integration   │
           │ Polish                 │
           └────────────────────────┘
```

---

## Slice 1: STORY-001 — Story CRUD + Templates Foundation

### Requirement IDs
- FR-STORY-001: Story project creation from media asset + template
- FR-STORY-002: Story listing with pagination and filters
- FR-STORY-003: Story metadata CRUD (title, format, logline, status)
- FR-STORY-004: Template system (system + workspace templates)
- FR-STORY-005: Auth & rights enforcement on story operations

### Acceptance Criteria IDs
- **AC-STORY-001**: Create story from media asset + template → returns story_id
- **AC-STORY-002**: List stories with pagination, filter by status/profile
- **AC-STORY-007**: Template browser shows 4 system templates + workspace templates
- **AC-STORY-009**: Auth: non-member cannot access story; owner can delete
- **AC-STORY-010**: Rights: undeclared media asset blocked at story creation

### Dependencies
- **Required (already approved):** FOUND-001 (database foundation), ING-004 (scenes/keyframes for media references)
- **Internal:** None (first slice)

### Files to Implement

#### Backend (New)
```
backend/app/db/models.py                          # +Story, StoryTemplate models
backend/alembic/versions/XXXX_story_studio_001.py # Migration for stories, story_templates
backend/app/db/story_repository.py                # StoryRepository, TemplateRepository
backend/app/schemas/story.py                      # StoryCreate, StoryUpdate, StoryRead, TemplateRead
backend/app/api/v1/endpoints/stories.py           # POST/GET/PATCH/DELETE /stories
backend/app/api/v1/endpoints/story_templates.py   # GET /templates, GET /templates/{id}
backend/app/workers/__init__.py                   # No new jobs yet
backend/tests/unit/test_story_repository.py       # CRUD, queries, optimistic locking
backend/tests/unit/test_template_repository.py    # Global + workspace templates
backend/tests/integration/test_story_api.py       # All CRUD endpoints, auth, pagination
backend/tests/integration/test_template_api.py    # Template listing
```

#### Frontend (New)
```
frontend/app/(studio)/studio/page.tsx                    # Story list page
frontend/app/(studio)/studio/stories/new/page.tsx        # Create story wizard
frontend/app/(studio)/studio/library/templates/page.tsx  # Template browser
frontend/components/studio/StoryShell.tsx                # Shell with header, tabs, toolbar
frontend/components/studio/TemplatePicker.tsx            # TemplateGrid, TemplatePreview, TemplateSelect
frontend/hooks/useStory.ts                               # SWR/React Query for stories
frontend/hooks/useTemplates.ts                           # Template cache
frontend/tests/studio/story-list.test.tsx                # Story list component tests
frontend/tests/studio/create-wizard.test.tsx             # Create wizard tests
frontend/tests/studio/template-picker.test.tsx           # Template picker tests
```

#### Modified
```
backend/app/db/models.py                              # Add Story, StoryTemplate classes
backend/app/api/v1/api.py                             # Include stories + templates routers
backend/app/core/config.py                            # Story config (max duration, formats)
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Trace rows for FR-STORY-001..005
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_story_repository.py` | Unit | CRUD, optimistic locking, workspace scoping, source video FK |
| `test_template_repository.py` | Unit | System templates (4 seeded), workspace templates, JSONB structure |
| `test_story_api.py` | Integration | POST/GET/PATCH/DELETE, 401/403/404, pagination, filters, rights check |
| `test_template_api.py` | Integration | List templates, get template, workspace vs global |
| `story-list.test.tsx` | Frontend | Render list, pagination, filter chips, empty state |
| `create-wizard.test.tsx` | Frontend | Asset picker → template select → config → submit |
| `template-picker.test.tsx` | Frontend | Grid view, preview modal, selection |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Migration fails | `alembic downgrade -1` — drops `stories`, `story_templates` tables |
| API tests fail | Revert router inclusion in `api.py`, revert model imports |
| Frontend build fails | Remove studio route group, revert component imports |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Migration conflicts with existing schema | Low | High | Run migration in isolation first; verify FK targets exist |
| Template JSONB structure changes | Medium | Medium | Use Pydantic model for structure validation; version in prompt_version |
| Auth/rights logic gaps | Medium | High | Reuse existing auth patterns from PROC-001; add integration test for each auth scenario |
| Frontend route conflicts | Low | Medium | Use Next.js route groups `(studio)` to isolate |

---

## Slice 2: STORY-002 — AI Story Generation Pipeline

### Requirement IDs
- FR-STORY-006: Async AI story generation job
- FR-STORY-007: Provider capability `story_generation` with routing
- FR-STORY-008: Prompt building from candidates, transcript, keyframes, template, characters
- FR-STORY-009: Structured output validation (schema, evidence grounding, candidate refs, duration bounds)
- FR-STORY-010: Job status polling via SSE + durable refetch
- FR-STORY-011: Regenerate with modified params

### Acceptance Criteria IDs
- **AC-STORY-003**: Trigger generation job → returns 202 + job_id, SSE progress
- **AC-STORY-004**: Generated story has beats (3 acts, 5-15 beats) linked to candidates
- **AC-STORY-011** (backend): Full test suite passes (new backend tests)

### Dependencies
- **Required:** STORY-001 (models, repos, story CRUD), JOB-001 (job orchestration), Provider Registry
- **Internal:** None

### Files to Implement

#### Backend (New)
```
backend/app/db/models.py                          # +StoryBeat, StoryGeneration, StoryCharacter models
backend/alembic/versions/XXXX_story_studio_002.py # Migration for beats, generations, characters
backend/app/db/story_repository.py                # +BeatRepository, GenerationRepository, CharacterRepository
backend/app/services/story_generator.py           # PromptBuilder, context assembly, provider call, validation
backend/app/services/story_export.py              # Stub for now (full in STORY-004)
backend/app/workers/story_generation_job.py       # Celery task: load_context → generate → validate → persist
backend/app/prompts/story_generation/base.md      # Base prompt template
backend/app/prompts/story_generation/podcast_interview.md
backend/app/prompts/story_generation/educational_technical.md
backend/app/prompts/story_generation/gaming.md
backend/app/prompts/story_generation/entertainment_funny.md
backend/app/providers/base.py                     # +StoryGenerationProvider protocol
backend/app/providers/registry.py                 # Load story providers (mock + real)
backend/app/api/v1/endpoints/stories.py           # +POST /stories/{id}/generate, GET /stories/{id}/generation, POST /stories/{id}/regenerate
backend/app/schemas/story.py                      # +GenerationRequest, GenerationStatus, BeatRead, CharacterRead
backend/tests/unit/test_story_generator.py        # Prompt building, context assembly, schema validation
backend/tests/unit/test_story_validation.py       # Evidence grounding, candidate refs, duration bounds
backend/tests/integration/test_generation_job.py  # Job trigger, polling, SSE, checkpoint, retry
backend/tests/unit/test_story_provider_mock.py    # Canned responses: valid, partial, malformed, error
```

#### Frontend (New)
```
frontend/app/(studio)/studio/stories/[storyId]/page.tsx        # Story workspace shell
frontend/components/studio/GenerationPanel.tsx                 # GenerateButton, ProgressStages, RegenerateDialog
frontend/hooks/useStoryGeneration.ts                           # Job polling, SSE connection
frontend/tests/studio/generation-panel.test.tsx                # Generation panel tests
```

#### Modified
```
backend/app/db/models.py                              # Add StoryBeat, StoryGeneration, StoryCharacter
backend/app/workers/__init__.py                       # Register story_generation_job
backend/app/providers/base.py                         # Add StoryGenerationProvider protocol
backend/app/providers/registry.py                     # Register capability 'story_generation'
backend/app/core/config.py                            # Generation config (cost limits, max tokens)
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Trace rows for FR-STORY-006..011
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_story_generator.py` | Unit | Prompt templates per profile, context serialization, schema validation |
| `test_story_validation.py` | Unit | Transcript timestamp grounding, candidate_id existence, duration 15-180s, beat count 5-15 |
| `test_generation_job.py` | Integration | 202 response, job_id, stage progression (10→60→80→100%), SSE events, checkpoint persistence, retry |
| `test_story_provider_mock.py` | Unit | Mock provider returns valid/partial/malformed/error; handler behavior |
| `generation-panel.test.tsx` | Frontend | Generate button disabled during job, progress stages render, regenerate dialog opens |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Migration fails | `alembic downgrade -1` — drops `story_beats`, `story_generations`, `story_characters` |
| Job worker fails to register | Remove from `workers/__init__.py`, revert provider registry changes |
| Provider protocol breaks existing providers | Revert `base.py` protocol addition; keep mock provider only |
| SSE connection issues | Fallback to polling-only mode; document as known limitation |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Provider output doesn't match schema | High | High | Strict Pydantic validation; canned mock responses; fallback to template defaults |
| Job lease timeout on large generations | Medium | Medium | Configurable lease (default 10min); chunk generation if needed |
| Cost overrun on generation | Low | High | Per-story cost limit config; token counting in job; abort if exceeded |
| SSE not supported in all environments | Medium | Low | Dual mode: SSE + durable refetch; test both |

---

## Slice 3: STORY-003 — Beat Canvas + Character Library

### Requirement IDs
- FR-STORY-012: Beat timeline with 3-act structure visualization
- FR-STORY-013: Drag-drop beat reordering (act_index, beat_index)
- FR-STORY-014: Beat card editing (title, duration, dialogue, candidate link, visual notes)
- FR-STORY-015: Character library (workspace-scoped, story-scoped)
- FR-STORY-016: Character traits JSONB editing, voice/visual reference uploads
- FR-STORY-017: Character linking: library → story (copy or reference)

### Acceptance Criteria IDs
- **AC-STORY-005**: Beat reorder via drag-drop persists act_index/beat_index
- **AC-STORY-006**: Character library: create, add to story, edit traits
- **AC-STORY-011** (backend): Full test suite passes
- **AC-STORY-012** (frontend): Type-check, lint, tests pass

### Dependencies
- **Required:** STORY-001 (story CRUD), STORY-002 (beats exist from generation)
- **Internal:** Can parallelize UI component development with STORY-002 backend

### Files to Implement

#### Backend (New)
```
backend/app/db/story_repository.py                # +BeatRepository methods (reorder, link_candidate)
backend/app/api/v1/endpoints/story_beats.py       # GET/PATCH/POST/DELETE /stories/{id}/beats, POST /beats/reorder
backend/app/api/v1/endpoints/story_characters.py  # All character endpoints (library + story-scoped)
backend/tests/unit/test_beat_repository.py        # Beat ordering, reorder, candidate linking
backend/tests/unit/test_character_repository.py   # Library vs story-scoped, traits JSONB
backend/tests/integration/test_beat_dragdrop.py   # Reorder API, optimistic locking
backend/tests/integration/test_character_linking.py # Library → story, trait inheritance
```

#### Frontend (New)
```
frontend/app/(studio)/studio/stories/[storyId]/beats/page.tsx   # Beat timeline page
frontend/app/(studio)/studio/stories/[storyId]/chars/page.tsx   # Character manager page
frontend/app/(studio)/studio/library/chars/page.tsx             # Character library page
frontend/components/studio/BeatCanvas.tsx                       # BeatTimeline, BeatCard, BeatDropZone, ActDivider
frontend/components/studio/BeatCard.tsx                         # Individual beat card
frontend/components/studio/BeatTimeline.tsx                     # Timeline with act dividers
frontend/components/studio/CharacterPanel.tsx                   # CharacterCard, CharacterForm, TraitChips, RefUpload
frontend/components/studio/CharacterCard.tsx                    # Character display
frontend/hooks/useBeatDragDrop.ts                               # dnd-kit sortable
frontend/hooks/useCharacters.ts                                 # Character library cache
frontend/tests/studio/beat-canvas.test.tsx                      # Beat canvas tests
frontend/tests/studio/character-panel.test.tsx                  # Character panel tests
frontend/tests/studio/beat-dragdrop.test.tsx                    # Drag-drop tests
```

#### Modified
```
backend/app/api/v1/api.py                             # Include story_beats + story_characters routers
backend/app/schemas/story.py                          # +BeatReorder, CharacterCreate, CharacterUpdate
backend/app/core/config.py                            # Upload limits for voice/visual refs
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Trace rows for FR-STORY-012..017
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_beat_repository.py` | Unit | Ordering by (act_index, beat_index), reorder transaction, candidate FK |
| `test_character_repository.py` | Unit | Library (story_id=NULL) vs story-scoped, traits JSONB merge, ref keys |
| `test_beat_dragdrop.py` | Integration | PATCH reorder, optimistic lock conflict, invalid act_index |
| `test_character_linking.py` | Integration | POST library char, POST story char from library, PATCH traits, DELETE |
| `beat-canvas.test.tsx` | Frontend | Render acts, beat cards, drop zones, act dividers |
| `character-panel.test.tsx` | Frontend | Card grid, form validation, trait chips, ref upload |
| `beat-dragdrop.test.tsx` | Frontend | dnd-kit reorder, optimistic UI update, rollback on error |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Migration fails | `alembic downgrade -1` — already rolled back in STORY-002 |
| Drag-drop API breaks | Revert `story_beats.py` reorder endpoint; keep read-only |
| Character ref upload fails | Transaction rollback in repository; no orphaned storage keys |
| dnd-kit conflicts | Fallback to `@hello-pangea/dnd` or simple up/down buttons |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Drag-drop optimistic lock conflicts | Medium | Medium | Version field on story; retry with fresh version; user feedback |
| Character trait JSONB merge complexity | Medium | Low | Use Pydantic model with `model_dump(exclude_unset=True)` for partial updates |
| Voice/visual ref storage quota | Low | Medium | Configurable max file size; validate before upload; cleanup on delete |
| Mobile drag-drop usability | Medium | Medium | Touch-friendly dnd-kit config; fallback buttons for reorder |

---

## Slice 4: STORY-004 — Export + Integration Polish

### Requirement IDs
- FR-STORY-018: Export story spec for Clip Studio (EDIT-001) consumption
- FR-STORY-019: Export dialog with format selection and preview
- FR-STORY-020: End-to-end regression test suite
- FR-STORY-021: Performance and cost benchmarks

### Acceptance Criteria IDs
- **AC-STORY-008**: Export produces valid Clip Studio spec (JSON schema)
- **AC-STORY-011**: Full test suite passes (new + existing) — `pytest backend/tests/ -x -v` → 0 failures
- **AC-STORY-012**: Frontend type-check, lint, tests pass — `npm run type-check && npm run lint && npm test`

### Dependencies
- **Required:** STORY-001, STORY-002, STORY-003 (all complete)
- **Internal:** None

### Files to Implement

#### Backend (New)
```
backend/app/services/story_export.py              # Clip Studio spec export (full implementation)
backend/app/api/v1/endpoints/stories.py           # +POST /stories/{id}/export
backend/tests/unit/test_story_export.py           # Clip Studio spec format validation
backend/tests/integration/test_export_api.py      # Export endpoint, schema validation
backend/tests/regression/test_story_regression.py # PROC-001, ING-004, JOB-001 unchanged
```

#### Frontend (New)
```
frontend/components/studio/ExportDialog.tsx       # ExportConfig, ExportPreview, ExportAction
frontend/tests/studio/export-dialog.test.tsx      # Export dialog tests
```

#### Modified
```
backend/app/schemas/story.py                      # +ExportRequest, ExportResponse, ClipStudioSpec
backend/app/workers/story_generation_job.py       # Add export checkpoint if needed
docs/engineering/REQUIREMENTS-TRACEABILITY.csv    # Trace rows for FR-STORY-018..021
docs/engineering/PHASE-STATUS.md                  # Update phase status
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_story_export.py` | Unit | Spec schema validation, beat→track mapping, candidate→clip mapping, character→asset mapping |
| `test_export_api.py` | Integration | POST export, 200 response, schema match, error cases |
| `test_story_regression.py` | Regression | PROC-001 candidate proposer, ING-004 scene/keyframe, JOB-001 lease/checkpoint |
| `export-dialog.test.tsx` | Frontend | Format selection, preview render, export action, loading/error states |
| Full test suite | E2E | `pytest backend/tests/ -x -v`, `npm run type-check && npm run lint && npm test` |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Export schema invalid | Revert `story_export.py`; return story JSON as fallback |
| Regression test failures | Bisect to identify breaking change; revert specific commit |
| Frontend type-check fails | Fix types incrementally; don't block on strict mode if time-constrained |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Clip Studio spec changes | Low | High | Version export schema; maintain backward compatibility |
| Regression in existing slices | Medium | High | Run full suite before STORY-004; isolate test data |
| Export performance on large stories | Low | Medium | Stream JSON response; paginate beats if >50 |

---

## Gate Approvals Needed Per Slice

| Slice | Gates Required (Sequential) |
|---|---|
| **STORY-001** | 1. `APPROVE SLICE STORY-001` → 2. Implementation → 3. `ACCEPT SLICE STORY-001` |
| **STORY-002** | 1. `APPROVE SLICE STORY-002` → 2. Implementation → 3. `ACCEPT SLICE STORY-002` |
| **STORY-003** | 1. `APPROVE SLICE STORY-003` → 2. Implementation → 3. `ACCEPT SLICE STORY-003` |
| **STORY-004** | 1. `APPROVE SLICE STORY-004` → 2. Implementation → 3. `ACCEPT SLICE STORY-004` → 4. `APPROVE RELEASE STORY-STUDIO v1` |

**Note:** Each slice requires explicit human approval before implementation begins and explicit acceptance after verification. No slice implementation starts until the prior slice is **accepted** (not just approved).

---

## Implementation Order Summary

```
Week 1:
  Day 1-2  → STORY-001: Story CRUD + Templates Foundation
  Day 3-4  → STORY-002: AI Story Generation Pipeline
  Day 5    → STORY-003: Beat Canvas + Character Library (backend)

Week 2:
  Day 1-2  → STORY-003: Beat Canvas + Character Library (frontend)
  Day 3    → STORY-004: Export + Integration Polish
  Day 4-5  → Buffer / Polish / Full Acceptance
```

---

## Traceability Matrix (Slice → AC)

| AC ID | STORY-001 | STORY-002 | STORY-003 | STORY-004 |
|---|---|---|---|---|
| AC-STORY-001 | ✅ | | | |
| AC-STORY-002 | ✅ | | | |
| AC-STORY-003 | | ✅ | | |
| AC-STORY-004 | | ✅ | | |
| AC-STORY-005 | | | ✅ | |
| AC-STORY-006 | | | ✅ | |
| AC-STORY-007 | ✅ | | | |
| AC-STORY-008 | | | | ✅ |
| AC-STORY-009 | ✅ | | | |
| AC-STORY-010 | ✅ | | | |
| AC-STORY-011 | | ✅ (backend) | ✅ (backend) | ✅ (full) |
| AC-STORY-012 | | | ✅ (frontend) | ✅ (full) |

---

## Next Action Required

**Human decision:** Approve this slice plan to proceed to implementation gates.

**Token:** `APPROVE SLICE PLAN STORY-STUDIO v1` (or provide feedback)

No slice implementation begins until this plan is explicitly approved.