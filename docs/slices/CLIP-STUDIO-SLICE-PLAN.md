# Clip Studio (Video Editor) — Vertical Slice Plan

**Status:** PROPOSED — Requires explicit approval at Slice Planning gate  
**Date:** 2026-12-17  
**Parent Spec:** `docs/design/05-SCREEN-SPECIFICATIONS.md#10-clip-studio`, `docs/design/11-EXPORTS.md`  
**Dependencies:** STORY-STUDIO (ACCEPTED), ING-004 (ACCEPTED), PROC-001 (ACCEPTED), Brand Kit (FR-021, FR-030), Design System (APPROVED)  
**Gate:** `APPROVE SLICE PLAN CLIP-STUDIO v1`

---

## Slice Overview Table

| Slice ID | Name | Scope | ACs Covered | Est. Days | Dependencies |
|---|---|---|---|---|---|
| **CLIP-001** | Editor Foundation & Draft State | Draft CRUD, versioning, immutable source references, timeline data model, undo/redo, autosave | AC-FR-025, AC-FR-026 (core), AC-CLIP-001 | 3 | STORY-STUDIO, ING-004, Design System |
| **CLIP-002** | Preview & Transport Controls | 16:9 / 9:16 preview, safe-area overlay, transport controls, timecode, fullscreen, keyboard shortcuts | AC-CLIP-002, AC-FR-026 (preview) | 2 | CLIP-001, Design System |
| **CLIP-003** | Multi-Track Timeline (Core) | Video/Audio/Captions/B-roll/Effects tracks, playhead, zoom/fit, clip representation, basic drag | AC-FR-026, AC-FR-027 (core), AC-CLIP-003 | 3 | CLIP-001, CLIP-002 |
| **CLIP-004** | Edit Operations | Trim, split, merge, caption timing, crop, numeric controls, platform presets, keyboard accessibility | AC-FR-027, AC-CLIP-004, AC-CLIP-005 | 3 | CLIP-003 |
| **CLIP-005** | Inspector Panels | Crop (FR-022), Captions (FR-021), Audio (FR-023), Brand (FR-021/030), Effects panels, numeric inputs | AC-FR-021, AC-FR-022, AC-FR-023, AC-CLIP-006 | 3 | CLIP-001 |
| **CLIP-006** | Transcript Sync & Candidate Context | Transcript panel, candidate notes, segment navigation, transcript-timeline sync, asset tabs | AC-CLIP-007, AC-CLIP-008 | 2 | CLIP-001, ING-003 |
| **CLIP-007** | B-roll & AI Edits | B-roll track (FR-024), AI edit requests (FR-028), typed operations, before/after preview, confirmation | AC-FR-024, AC-FR-028, AC-CLIP-009 | 2 | CLIP-003, CLIP-005 |
| **CLIP-008** | Export & Validation | Technical validation pipeline, QA gates, render queue, export dialog integration, download/publish prep | AC-FR-020, AC-FR-025 (export), AC-CLIP-010 | 2 | CLIP-001, CLIP-004, PROC-001 |
| **CLIP-009** | Integration Polish | Full E2E tests, visual regression, accessibility audit, responsive behavior, performance, regression suite | AC-FR-025 to FR-028 (full), AC-CLIP-011 to AC-CLIP-014 | 2 | All above |

**Total Estimated Duration:** 22 days (9 slices × 2-3 days each)

---

## Dependency Graph

```
                    ┌─────────────────────────────────────┐
                    │     EXISTING APPROVED SLICES        │
                    │  STORY-STUDIO  ING-004  PROC-001    │
                    │  Design System  Brand Kit (FR-021)  │
                    └──────────────┬──────────────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────────────────┐
                    │         CLIP-001                    │
                    │  Editor Foundation & Draft State    │
                    │  Draft CRUD, Versioning, Undo/Redo, │
                    │  Autosave, Immutable Source Refs    │
                    └──────────────┬──────────────────────┘
                                   │
               ┌───────────────────┼───────────────────┐
               ▼                   ▼                   ▼
    ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │     CLIP-002     │  │     CLIP-005     │  │     CLIP-006     │
    │ Preview &        │  │ Inspector        │  │ Transcript Sync  │
    │ Transport        │  │ Panels           │  │ & Context        │
    └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
             │                     │                     │
             └─────────────────────┼─────────────────────┘
                                   ▼
                    ┌─────────────────────────────────────┐
                    │         CLIP-003                    │
                    │  Multi-Track Timeline (Core)        │
                    │  Video/Audio/Caption/B-roll/Effects │
                    └──────────────┬──────────────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────────────────┐
                    │         CLIP-004                    │
                    │  Edit Operations                    │
                    │  Trim, Split, Merge, Crop, Caption  │
                    └──────────────┬──────────────────────┘
                                   │
               ┌───────────────────┼───────────────────┐
               ▼                   ▼                   ▼
    ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │     CLIP-007     │  │     CLIP-008     │  │   (Parallel      │
    │ B-roll & AI      │  │ Export &         │  │  Validation can  │
    │ Edits            │  │ Validation       │  │  start early)    │
    └────────┬─────────┘  └────────┬─────────┘  └──────────────────┘
             │                     │
             └──────────┬──────────┘
                        ▼
           ┌────────────────────────┐
           │      CLIP-009          │
           │ Integration Polish     │
           │ E2E, Visual, A11y,     │
           │ Responsive, Perf       │
           └────────────────────────┘
```

---

## Slice 1: CLIP-001 — Editor Foundation & Draft State

### Requirement IDs
- **FR-025**: Immutable originals and versioned drafts
- **FR-026** (core): Accessible multi-track timeline data model
- **AC-FR-025**: Every edit creates a new versioned draft; source/candidate immutable
- **AC-FR-026** (core): Timeline data structure supports video, audio, captions, B-roll, effects
- **AC-CLIP-001**: Draft CRUD with optimistic locking, conflict resolution, autosave

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-025** | Create draft from story generation → returns draft_id with version 1; source/candidate IDs stored immutably |
| **AC-FR-026-core** | Timeline model: tracks[] with type (video/audio/captions/broll/effects), clips[] with source_ref, start, duration, version |
| **AC-CLIP-001** | GET/POST/PATCH/DELETE /drafts; optimistic locking via version; autosave every 5s; conflict dialog on version mismatch |
| **AC-CLIP-002** | Undo/redo stack (max 50 operations); each operation typed (trim/split/merge/crop/caption/move); persists to draft version |

### Dependencies
- **Required (already approved):** STORY-STUDIO (story/beat/character models), ING-004 (scenes/keyframes for source media), PROC-001 (job infrastructure), Design System (components, tokens)
- **Internal:** None (foundation slice)

### Files to Implement

#### Backend (New)
```
backend/app/db/models.py                          # +Draft, DraftVersion, TimelineTrack, TimelineClip models
backend/alembic/versions/XXXX_clip_studio_001.py  # Migration for drafts, versions, timeline
backend/app/db/draft_repository.py                # DraftRepository, VersionRepository, TimelineRepository
backend/app/schemas/draft.py                      # DraftCreate, DraftUpdate, DraftRead, VersionRead, TimelineRead
backend/app/api/v1/endpoints/drafts.py            # POST/GET/PATCH/DELETE /drafts, POST /drafts/{id}/versions, POST /drafts/{id}/autosave
backend/app/api/v1/endpoints/draft_versions.py    # GET /drafts/{id}/versions, POST /drafts/{id}/restore/{version}
backend/app/workers/__init__.py                   # No new workers yet
backend/tests/unit/test_draft_repository.py       # CRUD, optimistic locking, version chain, workspace scoping
backend/tests/unit/test_timeline_repository.py    # Track/clip CRUD, ordering, source refs
backend/tests/integration/test_draft_api.py       # All CRUD, autosave, version restore, conflict resolution
backend/tests/integration/test_timeline_api.py    # Timeline read/write, track operations
```

#### Frontend (New)
```
frontend/app/(studio)/studio/drafts/[draftId]/page.tsx        # Main editor shell
frontend/components/studio/EditorShell.tsx                     # Top bar, left context, center preview, right inspector, bottom timeline
frontend/components/studio/DraftProvider.tsx                   # React context for draft state, version, dirty flag
frontend/hooks/useDraft.ts                                     # SWR/React Query for draft, versions, autosave
frontend/hooks/useUndoRedo.ts                                  # Undo/redo stack with typed operations
frontend/hooks/useAutosave.ts                                  # 5s debounced autosave with conflict handling
frontend/components/studio/TopBar.tsx                          # Identity, save state, undo/redo, export
frontend/components/studio/LeftContextPanel.tsx                # Transcript, candidate, assets tabs
frontend/components/studio/RightInspectorPanel.tsx             # Crop/Caption/Audio/Brand/Effects tabs
frontend/components/studio/BottomTimeline.tsx                  # Track container, playhead, zoom
frontend/tests/studio/editor-shell.test.tsx                    # Shell layout, provider context
frontend/tests/studio/draft-crud.test.tsx                      # Create, save, version restore
frontend/tests/studio/undo-redo.test.tsx                       # Undo/redo stack behavior
```

#### Modified
```
backend/app/db/models.py                              # Add Draft, DraftVersion, TimelineTrack, TimelineClip classes
backend/app/api/v1/api.py                             # Include drafts + draft_versions routers
backend/app/core/config.py                            # Editor config (autosave interval, max versions, undo stack)
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Trace rows for FR-025, FR-026, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_draft_repository.py` | Unit | CRUD, optimistic locking, version chain, workspace scoping, source FK |
| `test_timeline_repository.py` | Unit | Track/clip CRUD, ordering by start time, source ref integrity |
| `test_draft_api.py` | Integration | POST/GET/PATCH/DELETE, 401/403/404, autosave, version restore, conflict 409 |
| `test_timeline_api.py` | Integration | Timeline read/write, add/remove/move clips, track operations |
| `editor-shell.test.tsx` | Frontend | Provider context, shell layout, dirty flag, save state |
| `draft-crud.test.tsx` | Frontend | Create draft from story, save, version history, restore |
| `undo-redo.test.tsx` | Frontend | Stack operations, typed operations, persistence across versions |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Migration fails | `alembic downgrade -1` — drops `drafts`, `draft_versions`, `timeline_tracks`, `timeline_clips` |
| API tests fail | Revert router inclusion in `api.py`, revert model imports |
| Frontend build fails | Remove editor route, revert component imports, revert hooks |
| Autosave conflicts | Disable autosave temporarily; manual save only |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Migration conflicts with existing schema | Low | High | Run migration in isolation; verify FK targets (stories, media_assets) exist |
| Optimistic locking race conditions | Medium | High | Test concurrent edits; use DB-level version column; clear conflict UX |
| Autosave performance on large timelines | Medium | Medium | Debounce 5s; diff-only payload; background worker for heavy validation |
| Undo/redo stack memory growth | Low | Medium | Cap at 50 operations; serialize to draft version on save |
| Frontend route conflicts with Story Studio | Low | Medium | Use distinct route group `(studio)/drafts` vs `(studio)/stories` |

---

## Slice 2: CLIP-002 — Preview & Transport Controls

### Requirement IDs
- **FR-026** (preview): Accessible multi-track preview
- **AC-FR-026-preview**: 16:9 / 9:16 preview with safe-area overlay, transport controls, timecode
- **AC-CLIP-002**: Preview component with keyboard shortcuts, fullscreen, aspect toggle

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-026-preview** | Preview renders video from timeline; aspect toggle 16:9 ↔ 9:16; safe-area overlay for 9:16 |
| **AC-CLIP-002** | Transport: play/pause (Space), seek ←/→ (5s), jump to start/end (Home/End), timecode display mm:ss.ff |
| **AC-CLIP-003** | Fullscreen mode (F); keyboard shortcuts work outside text inputs; focus restoration on exit |

### Dependencies
- **Required:** CLIP-001 (draft context, timeline data), Design System (Button, Icon, Progress, accessibility primitives)
- **Internal:** None

### Files to Implement

#### Backend (New)
```
backend/app/services/preview_generator.py           # Generate preview manifest (HLS/DASH) from timeline
backend/app/api/v1/endpoints/preview.py             # GET /drafts/{id}/preview/manifest, GET /preview/segments/{segment}
backend/tests/unit/test_preview_generator.py        # Manifest generation, segment URLs, aspect handling
backend/tests/integration/test_preview_api.py       # Manifest endpoint, segment serving, auth
```

#### Frontend (New)
```
frontend/components/studio/PreviewPlayer.tsx         # Video element, HLS.js, transport controls, timecode
frontend/components/studio/SafeAreaOverlay.tsx       # 9:16 safe area (90% center), 16:9 letterbox
frontend/components/studio/AspectToggle.tsx          # 16:9 / 9:16 switch with keyboard shortcut (A)
frontend/hooks/usePreview.ts                         # Preview state, HLS.js lifecycle, seek, playback rate
frontend/hooks/useKeyboardShortcuts.ts               # Global shortcuts (Space, arrows, Home/End, F, A)
frontend/tests/studio/preview-player.test.tsx        # Play/pause, seek, aspect toggle, safe area
frontend/tests/studio/keyboard-shortcuts.test.tsx    # Shortcut registration, focus handling, text input exclusion
```

#### Modified
```
backend/app/db/models.py                              # Add PreviewManifest if needed
backend/app/core/config.py                            # Preview config (HLS segment duration, CDN base)
frontend/components/studio/EditorShell.tsx            # Integrate PreviewPlayer in center pane
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Trace rows for FR-026 preview, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_preview_generator.py` | Unit | Manifest structure, segment URLs, aspect ratios, safe area metadata |
| `test_preview_api.py` | Integration | Manifest 200/404, segment serving, auth, range requests |
| `preview-player.test.tsx` | Frontend | Play/pause, seek, aspect toggle, safe area visibility, timecode format |
| `keyboard-shortcuts.test.tsx` | Frontend | Space play/pause, arrows seek, Home/End jump, F fullscreen, A aspect, text input exclusion |

### Rollback Plan
| Failure Point | Action |
|---|---|
| HLS.js integration issues | Fallback to native `<video>` with MP4; document as known limitation |
| Preview manifest generation fails | Return static MP4 URL from source video; no timeline composition |
| Keyboard shortcuts conflict | Namespace shortcuts; allow user customization later |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| HLS.js browser compatibility | Medium | Medium | Test Chrome/Firefox/Safari; polyfill MediaSource |
| Preview latency on seek | Medium | Medium | Preload adjacent segments; show loading indicator |
| Safe area calculation errors | Low | High | Unit test with known resolutions; visual regression test |
| Keyboard focus trapping | Medium | Medium | Test with screen readers; ensure Escape exits fullscreen |

---

## Slice 3: CLIP-003 — Multi-Track Timeline (Core)

### Requirement IDs
- **FR-026**: Accessible multi-track timeline
- **FR-027** (core): Trim, split, merge, caption, crop, export operations
- **AC-FR-026**: Timeline renders 5 tracks (video, audio, captions, broll, effects) with clips
- **AC-FR-027-core**: Clip representation with drag to reposition, resize to trim
- **AC-CLIP-003**: Track headers, playhead sync, zoom/fit, keyboard navigation

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-026** | Timeline renders 5 tracks with correct heights, labels, clip blocks; playhead syncs with preview |
| **AC-FR-027-core** | Drag clip to reposition (changes start), drag edge to trim (changes duration), snap to playhead/clip boundaries |
| **AC-CLIP-003** | Zoom slider (10%-500%), Fit button, keyboard: ←/→ nudge playhead, Shift+←/→ nudge clip, +/- zoom |
| **AC-CLIP-004** | Track headers: solo/mute/lock, track height resize, add clip button (B-roll, Effects) |

### Dependencies
- **Required:** CLIP-001 (timeline data model, draft context), CLIP-002 (preview sync, playhead), Design System (Slider, Button, Icon, Tooltip, accessible patterns)
- **Internal:** Can parallelize with CLIP-005 (inspectors)

### Files to Implement

#### Backend (New)
```
backend/app/db/timeline_repository.py               # Already in CLIP-001; extend with reorder, snap queries
backend/app/api/v1/endpoints/timeline.py            # Already in CLIP-001; extend PATCH /timeline/clips/{id} for position/duration
backend/tests/integration/test_timeline_dragdrop.py # Clip reposition, trim, snap, track operations
```

#### Frontend (New)
```
frontend/components/studio/TimelineTrack.tsx         # Single track: header, clips, drop zones, ruler
frontend/components/studio/TimelineClip.tsx          # Clip block: drag handle, trim handles, label, color by type
frontend/components/studio/TimelineRuler.tsx         # Time ruler with zoom, markers, playhead
frontend/components/studio/Playhead.tsx              # Vertical line, time display, sync with preview
frontend/components/studio/ZoomControls.tsx          # Zoom slider, fit button, keyboard +/-
frontend/hooks/useTimelineDragDrop.ts                # dnd-kit sortable for clips, trim resize, snap logic
frontend/hooks/useTimelineKeyboard.ts                # Keyboard nav: playhead, clip selection, nudge
frontend/tests/studio/timeline-track.test.tsx        # Track rendering, clip layout, headers
frontend/tests/studio/timeline-dragdrop.test.tsx     # Drag reposition, trim, snap, keyboard nudge
frontend/tests/studio/timeline-keyboard.test.tsx     # Playhead nav, clip select, zoom, fit
```

#### Modified
```
frontend/components/studio/BottomTimeline.tsx        # Compose TimelineTrack, Ruler, Playhead, ZoomControls
frontend/components/studio/EditorShell.tsx           # Pass timeline ref to preview for sync
docs/engineering/REQUIREMENTS-TRACEABILITY.csv       # Trace rows for FR-026, FR-027, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_timeline_dragdrop.py` | Integration | Reposition clip, trim edges, snap to boundaries, cross-track move (B-roll) |
| `timeline-track.test.tsx` | Frontend | 5 tracks render, clip blocks correct width/position, headers with solo/mute/lock |
| `timeline-dragdrop.test.tsx` | Frontend | Drag reposition (start change), drag trim (duration change), snap, keyboard nudge |
| `timeline-keyboard.test.tsx` | Frontend | Playhead ←/→, clip select Tab/Shift+Tab, nudge Shift+←/→, zoom +/-, Fit |

### Rollback Plan
| Failure Point | Action |
|---|---|
| dnd-kit performance on many clips | Reduce to click-to-select + numeric inputs; drag as enhancement |
| Snap logic edge cases | Disable snap temporarily; manual positioning only |
| Playhead sync drift | Fallback to preview timeupdate event only |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| dnd-kit accessibility gaps | Medium | High | Test with screen reader; ensure keyboard equivalents for all drag operations |
| Timeline render performance (100+ clips) | Medium | Medium | Virtualize clips outside viewport; clip coalescing at low zoom |
| Snap precision at high zoom | Low | Medium | Sub-frame snap threshold; visual feedback on snap |
| Cross-track drag (video → broll) | Medium | Medium | Validate track type compatibility; show drop zone preview |

---

## Slice 4: CLIP-004 — Edit Operations

### Requirement IDs
- **FR-027**: Trim, split, merge, caption, crop, export operations
- **AC-FR-027**: All edit operations have numeric alternatives and keyboard access
- **AC-CLIP-004**: Trim, split, merge with confirmations; undo/redo per operation
- **AC-CLIP-005**: Caption timing edit, platform presets (9:16, 1:1, 16:9), numeric timecode inputs

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-027** | Trim (T), Split (S), Merge (M), Caption timing, Crop — each creates versioned operation, undoable |
| **AC-CLIP-004** | Trim: drag edge or numeric start/duration; Split: at playhead or timecode; Merge: adjacent same-source clips |
| **AC-CLIP-005** | Caption: edit text, timing (start/end), style preset; Platform preset applies safe area, font size, position |

### Dependencies
- **Required:** CLIP-001 (undo/redo, versioning), CLIP-003 (timeline clip selection, playhead), CLIP-005 (inspector panels for numeric inputs — can parallelize)
- **Internal:** CLIP-005 inspector panels provide the numeric input UIs

### Files to Implement

#### Backend (New)
```
backend/app/services/edit_operations.py             # TrimOperation, SplitOperation, MergeOperation, CaptionOperation, CropOperation
backend/app/api/v1/endpoints/timeline_edits.py      # POST /timeline/clips/{id}/trim, /split, /merge, /caption, /crop
backend/tests/unit/test_edit_operations.py          # Operation validation, version creation, undo data
backend/tests/integration/test_timeline_edits_api.py # All edit endpoints, version increment, conflict handling
```

#### Frontend (New)
```
frontend/components/studio/TrimControls.tsx          # Numeric start/duration inputs, drag handles sync
frontend/components/studio/SplitAction.tsx           # Split at playhead button, timecode input dialog
frontend/components/studio/MergeAction.tsx           # Merge selected adjacent clips button
frontend/components/studio/CaptionEditor.tsx         # Caption text, timing, style, platform preset select
frontend/components/studio/CropControls.tsx          # Numeric crop (top/right/bottom/left), aspect lock, face-aware toggle
frontend/hooks/useEditOperations.ts                  # Operation dispatch, optimistic update, undo/redo integration
frontend/tests/studio/trim-controls.test.tsx         # Numeric trim, drag sync, version creation
frontend/tests/studio/split-merge.test.tsx           # Split at playhead, timecode, merge adjacent
frontend/tests/studio/caption-editor.test.tsx        # Text edit, timing, preset apply, platform safe area
frontend/tests/studio/crop-controls.test.tsx         # Numeric crop, aspect lock, face-aware toggle
```

#### Modified
```
frontend/components/studio/TimelineClip.tsx          # Add edit action buttons (trim, split, caption icons)
frontend/components/studio/RightInspectorPanel.tsx   # Integrate CaptionEditor, CropControls in tabs
frontend/hooks/useUndoRedo.ts                        # Register edit operations with typed undo data
docs/engineering/REQUIREMENTS-TRACEABILITY.csv       # Trace rows for FR-027, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_edit_operations.py` | Unit | Each operation: input validation, output timeline state, undo data structure |
| `test_timeline_edits_api.py` | Integration | Trim/split/merge/caption/crop endpoints; version increment; 409 on conflict |
| `trim-controls.test.tsx` | Frontend | Numeric inputs update clip, drag handles sync, undo restores previous |
| `split-merge.test.tsx` | Frontend | Split at playhead creates 2 clips, merge combines, undo/redo works |
| `caption-editor.test.tsx` | Frontend | Text/timing/style edit, platform preset applies safe area constraints |
| `crop-controls.test.tsx` | Frontend | Numeric crop, aspect ratio lock, face-aware toggle (FR-022 prep) |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Split/merge logic errors | Disable merge; split only at playhead; numeric trim always works |
| Caption timing validation | Allow any timing; validation at export only |
| Crop numeric precision | Round to 2 decimals; clamp to [0,100]% |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Edit operation version conflicts | Medium | High | Optimistic locking on draft version; clear conflict resolution UI |
| Caption safe area calculations | Medium | Medium | Unit test with platform specs; visual regression for 9:16/1:1/16:9 |
| Split at exact frame boundary | Low | Medium | Use frame-accurate timecodes; FFmpeg seek for preview |
| Merge non-adjacent or different-source clips | Low | High | Validate adjacency and same source_ref; disable button otherwise |

---

## Slice 5: CLIP-005 — Inspector Panels

### Requirement IDs
- **FR-021**: Caption timing templates and brand configuration
- **FR-022**: Face and speaker-aware crop with override
- **FR-023**: Audio normalization and validated effects
- **FR-021/030**: Brand configuration (logos, overlays, CTAs, caption presets)
- **AC-FR-021**: Caption presets (style, position, animation), brand assets applied to preview
- **AC-FR-022**: Crop: numeric, aspect lock, face-aware auto-crop, manual override
- **AC-FR-023**: Audio: loudness normalization (LUFS), effects (compressor, EQ), validation
- **AC-CLIP-006**: All inspectors: keyboard accessible, numeric inputs, live preview sync

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-021** | Caption tab: preset select (platform/style), custom style editor, live preview in inspector |
| **AC-FR-022** | Crop tab: numeric % inputs, aspect ratio lock (9:16/1:1/16:9/free), face-aware toggle, preview overlay |
| **AC-FR-023** | Audio tab: LUFS target (-14/-16/-24), normalize button, effects rack (compressor/EQ), level meter |
| **AC-CLIP-006** | All tabs: Tab/Shift+Tab navigation, Enter to apply, Escape to cancel, live preview updates |

### Dependencies
- **Required:** CLIP-001 (draft context, versioning), CLIP-002 (preview for live sync), Brand Kit (FR-021, FR-030 — preset data), Design System (Tabs, Slider, Input, Select, ColorPicker, accessible patterns)
- **Internal:** Can parallelize with CLIP-003, CLIP-004

### Files to Implement

#### Backend (New)
```
backend/app/services/caption_presets.py             # Preset CRUD, platform presets, style validation
backend/app/services/face_aware_crop.py             # Face detection (MediaPipe/OpenCV), crop suggestion
backend/app/services/audio_processing.py            # LUFS normalization, compressor, EQ, validation
backend/app/services/brand_assets.py                # Logo/overlay/CTA asset management, preview composition
backend/app/api/v1/endpoints/inspectors.py          # GET/POST /inspectors/captions/presets, /crop/face-aware, /audio/normalize, /brand/assets
backend/tests/unit/test_caption_presets.py          # Preset structure, platform constraints, style validation
backend/tests/unit/test_face_aware_crop.py          # Face detection accuracy, crop suggestion bounds
backend/tests/unit/test_audio_processing.py         # LUFS calculation, effect parameter validation
backend/tests/integration/test_inspectors_api.py    # All inspector endpoints, asset upload, preview generation
```

#### Frontend (New)
```
frontend/components/studio/CaptionInspector.tsx      # Preset grid, custom editor, live preview thumbnail
frontend/components/studio/CropInspector.tsx         # Numeric crop, aspect select, face-aware toggle, overlay preview
frontend/components/studio/AudioInspector.tsx        # LUFS target, normalize button, effects rack, level meter
frontend/components/studio/BrandInspector.tsx        # Logo/overlay/CTA upload, preset select, preview composition
frontend/components/studio/EffectsInspector.tsx      # Effect list, parameters, enable/disable, order
frontend/hooks/useInspectorSync.ts                   # Live preview sync: inspector changes → preview update
frontend/tests/studio/caption-inspector.test.tsx     # Preset select, custom edit, live preview
frontend/tests/studio/crop-inspector.test.tsx        # Numeric crop, aspect lock, face-aware, overlay
frontend/tests/studio/audio-inspector.test.tsx       # LUFS target, normalize, effects, meter
frontend/tests/studio/brand-inspector.test.tsx       # Asset upload, preset select, preview
```

#### Modified
```
frontend/components/studio/RightInspectorPanel.tsx   # Compose all inspector tabs
frontend/hooks/useDraft.ts                           # Add inspector-specific mutators
docs/engineering/REQUIREMENTS-TRACEABILITY.csv       # Trace rows for FR-021, 022, 023, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_caption_presets.py` | Unit | Platform presets (9:16/1:1/16:9), style validation, JSONB structure |
| `test_face_aware_crop.py` | Unit | Face detection on test frames, crop bounds within [0,1], aspect preserved |
| `test_audio_processing.py` | Unit | LUFS calc on test audio, compressor/EQ param ranges, validation errors |
| `caption-inspector.test.tsx` | Frontend | Preset grid, custom editor, live preview thumbnail updates |
| `crop-inspector.test.tsx` | Frontend | Numeric inputs, aspect lock, face-aware toggle shows overlay |
| `audio-inspector.test.tsx` | Frontend | LUFS select, normalize dispatches job, effects rack add/remove |
| `brand-inspector.test.tsx` | Frontend | Asset upload, preset select, preview composition |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Face detection model not available | Disable face-aware; manual crop only; document as known limitation |
| LUFS normalization fails | Skip normalization; pass through original audio; log warning |
| Brand asset upload fails | Use placeholder assets; validate at export |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Face detection accuracy on varied content | Medium | Medium | Test with diverse footage; confidence threshold; manual override always available |
| Audio processing latency | Medium | Medium | Offload to worker; show progress; preview uses original audio until done |
| Brand asset license/ownership | Low | High | Validate at upload; store provenance; warn on missing license |
| Inspector preview sync lag | Medium | Medium | Debounce 100ms; show "syncing" indicator; preview updates on blur |

---

## Slice 6: CLIP-006 — Transcript Sync & Candidate Context

### Requirement IDs
- **FR-026** (context): Transcript and candidate context in left panel
- **AC-CLIP-007**: Transcript panel with segment navigation, search, timeline sync
- **AC-CLIP-008**: Candidate notes, asset tabs, source video reference

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-CLIP-007** | Transcript: segments with timestamps, click segment → seek preview, search highlights, auto-scroll |
| **AC-CLIP-008** | Left context: Transcript / Candidate Notes / Source Assets tabs; candidate metadata, keyframe gallery |

### Dependencies
- **Required:** CLIP-001 (draft has story → source → transcript/candidates), ING-003 (transcript segments, speaker diarization), ING-004 (keyframes), CLIP-002 (preview seek)
- **Internal:** None

### Files to Implement

#### Backend (New)
```
backend/app/api/v1/endpoints/transcript_sync.py      # GET /drafts/{id}/transcript, /candidates/{id}/notes, /assets
backend/tests/integration/test_transcript_sync_api.py # Transcript segments, candidate notes, asset gallery
```

#### Frontend (New)
```
frontend/components/studio/TranscriptPanel.tsx       # Segment list, click-to-seek, search, auto-scroll, speaker labels
frontend/components/studio/CandidateNotesPanel.tsx   # Candidate metadata, beat references, editorial notes
frontend/components/studio/AssetGallery.tsx          # Keyframe thumbnails, click to add B-roll, source video link
frontend/hooks/useTranscriptSync.ts                  # Segment click → preview seek, preview time → highlight segment
frontend/tests/studio/transcript-panel.test.tsx      # Segment list, click seek, search, auto-scroll
frontend/tests/studio/candidate-notes.test.tsx       # Notes display, beat links, metadata
frontend/tests/studio/asset-gallery.test.tsx         # Keyframe thumbs, click action, source link
```

#### Modified
```
frontend/components/studio/LeftContextPanel.tsx      # Compose Transcript, CandidateNotes, AssetGallery tabs
frontend/hooks/usePreview.ts                         # Accept external seek commands
docs/engineering/REQUIREMENTS-TRACEABILITY.csv       # Trace rows for CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_transcript_sync_api.py` | Integration | Transcript segments with timestamps, candidate notes, asset gallery |
| `transcript-panel.test.tsx` | Frontend | Segment list, click→seek, search highlight, auto-scroll on play |
| `candidate-notes.test.tsx` | Frontend | Metadata display, beat links navigate to timeline |
| `asset-gallery.test.tsx` | Frontend | Keyframe grid, click adds to B-roll track, source video link |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Transcript segment sync drift | Disable auto-scroll; manual segment click only |
| Keyframe gallery load performance | Lazy load thumbnails; pagination |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Transcript timestamp alignment | Low | Medium | Use ING-003 validated timestamps; test with known transcripts |
| Keyframe gallery memory | Low | Low | Virtualize grid; release off-screen images |

---

## Slice 7: CLIP-007 — B-roll & AI Edits

### Requirement IDs
- **FR-024**: Optional fail-soft B-roll
- **FR-028**: Typed natural-language AI edits
- **AC-FR-024**: B-roll track: add from assets, fail-soft (non-blocking), fallback policy
- **AC-FR-028**: AI edit: typed operation (trim/split/crop/caption), before/after preview, confirm dialog
- **AC-CLIP-009**: B-roll add from asset gallery; AI edit request panel with operation preview

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-024** | B-roll track accepts clips from asset gallery; render continues if B-roll missing; policy: skip/placeholder/error |
| **AC-FR-028** | AI edit panel: natural language → typed operation preview → confirm → apply as versioned edit |
| **AC-CLIP-009** | Asset gallery "Add to B-roll" button; AI edit panel in right inspector; operation preview in preview player |

### Dependencies
- **Required:** CLIP-003 (B-roll track), CLIP-005 (AI edit panel in inspector), CLIP-006 (asset gallery), PROC-001 (AI job orchestration), Provider Registry (story_generation capability)
- **Internal:** None

### Files to Implement

#### Backend (New)
```
backend/app/services/ai_edit_parser.py              # NL → typed operation (trim/split/crop/caption/B-roll)
backend/app/services/broll_policy.py                # Fail-soft policies: skip, placeholder, error
backend/app/workers/ai_edit_job.py                  # Celery task: parse NL → validate → apply to draft version
backend/app/api/v1/endpoints/ai_edits.py            # POST /drafts/{id}/ai-edit, GET /drafts/{id}/ai-edit/{jobId}
backend/app/api/v1/endpoints/broll.py               # POST /timeline/broll (add from asset), fail-soft config
backend/tests/unit/test_ai_edit_parser.py           # NL parsing accuracy, operation types, validation
backend/tests/unit/test_broll_policy.py             # Policy application, render behavior
backend/tests/integration/test_ai_edits_job.py      # Job trigger, parsing, preview generation, confirm, apply
```

#### Frontend (New)
```
frontend/components/studio/AIEditPanel.tsx           # NL input, operation preview, confirm dialog, history
frontend/components/studio/BrollTrack.tsx            # B-roll clip representation, fail-soft badge
frontend/hooks/useAIEdit.ts                          # Job polling, preview generation, confirm apply
frontend/tests/studio/ai-edit-panel.test.tsx         # NL input, preview, confirm, apply, history
frontend/tests/studio/broll-track.test.tsx           # Add from gallery, fail-soft badge, policy
```

#### Modified
```
frontend/components/studio/RightInspectorPanel.tsx   # Add AI Edit tab
frontend/components/studio/TimelineTrack.tsx         # B-roll track rendering
frontend/components/studio/AssetGallery.tsx          # "Add to B-roll" action
docs/engineering/REQUIREMENTS-TRACEABILITY.csv       # Trace rows for FR-024, FR-028, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_ai_edit_parser.py` | Unit | "trim 2 seconds from start" → TrimOperation; "add caption at 00:30" → CaptionOperation |
| `test_broll_policy.py` | Unit | Skip: renders without B-roll; Placeholder: shows gap; Error: fails render |
| `test_ai_edits_job.py` | Integration | Job 202, parsing, preview diff, confirm applies versioned edit |
| `ai-edit-panel.test.tsx` | Frontend | NL input, typed preview, confirm dialog, applied edit in history |
| `broll-track.test.tsx` | Frontend | Add from gallery, fail-soft indicator, policy select |

### Rollback Plan
| Failure Point | Action |
|---|---|
| AI edit parsing unreliable | Restrict to predefined templates; NL as future enhancement |
| B-roll render failures | Default policy: skip; document as known limitation |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| AI edit parsing ambiguity | High | Medium | Confidence threshold; show parsed operation for confirmation; templates for common edits |
| B-roll asset missing at render | Medium | Low | Fail-soft policy validated in CLIP-008; test all three policies |
| AI edit preview generation latency | Medium | Medium | Generate preview diff asynchronously; show loading state |

---

## Slice 8: CLIP-008 — Export & Validation

### Requirement IDs
- **FR-020**: Vertical and original-aspect renders
- **FR-025** (export): Immutable originals and versioned drafts at export
- **AC-FR-020**: Export generates 9:16, 1:1, 16:9 variants; technical validation (codec, resolution, bitrate, captions, audio)
- **AC-FR-025-export**: Export creates render record linked to draft version; source/candidate immutable
- **AC-CLIP-010**: Export dialog: variant select, validation status, download, publish prep, QA diagnostics

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-FR-020** | Render job: FFmpeg command per variant; validation checks (H.264/AAC, 1080x1920/1080x1080/1920x1080, captions burned, LUFS) |
| **AC-FR-025-export** | Render record: draft_id, version, variant, file_path, validation_passed, QA_details |
| **AC-CLIP-010** | Export dialog: variant grid, validation badges (pass/fail/warning), Open/Diagnostic/Download/Publish actions |

### Dependencies
- **Required:** CLIP-001 (draft version), CLIP-004 (final timeline state), PROC-001 (render job orchestration), FFmpeg/FFprobe, Design System (ExportDialog exists from STORY-004)
- **Internal:** Can parallelize validation pipeline with CLIP-009

### Files to Implement

#### Backend (New)
```
backend/app/services/render_pipeline.py             # FFmpeg command builder per variant, filter graph (captions, crop, B-roll, effects)
backend/app/services/render_validator.py            # Technical validation: codec, resolution, bitrate, captions, audio LUFS, duration
backend/app/workers/render_job.py                   # Celery task: build filter graph → FFmpeg → validate → persist render record
backend/app/db/models.py                            # +Render, RenderVariant models
backend/alembic/versions/XXXX_clip_studio_002.py    # Migration for renders, variants
backend/app/db/render_repository.py                 # RenderRepository, VariantRepository
backend/app/api/v1/endpoints/renders.py             # POST /drafts/{id}/render, GET /renders/{id}, GET /renders/{id}/variants
backend/tests/unit/test_render_pipeline.py          # Filter graph construction, caption burn-in, crop, B-roll overlay
backend/tests/unit/test_render_validator.py         # Validation checks on test outputs
backend/tests/integration/test_render_job.py        # Job trigger, progress, validation, render record creation
backend/tests/integration/test_render_api.py        # Render list, variant download, validation details
```

#### Frontend (New)
```
frontend/components/studio/ExportDialog.tsx          # Already exists from STORY-004; extend for Clip Studio variants
frontend/components/studio/RenderVariantCard.tsx     # Preview thumbnail, validation badges, actions
frontend/components/studio/ValidationDiagnostics.tsx # Detailed QA report: codec, resolution, bitrate, captions, audio
frontend/hooks/useRender.ts                          # Job polling, variant list, validation status
frontend/tests/studio/export-dialog.test.tsx         # Variant grid, validation badges, actions (extend existing)
frontend/tests/studio/render-variants.test.tsx       # Variant selection, diagnostics, download
```

#### Modified
```
backend/app/db/models.py                              # Add Render, RenderVariant
backend/app/workers/__init__.py                       # Register render_job
backend/app/api/v1/api.py                             # Include renders router
frontend/components/studio/EditorShell.tsx            # Export button → ExportDialog with draft context
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Trace rows for FR-020, FR-025, CLIP-ACs
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_render_pipeline.py` | Unit | Filter graph: captions burn-in, crop, B-roll overlay, effects chain |
| `test_render_validator.py` | Unit | Codec/resolution/bitrate/captions/audio/duration checks on synthetic outputs |
| `test_render_job.py` | Integration | Job 202, progress stages, validation pass/fail, render record with version |
| `test_render_api.py` | Integration | Variant list, download URLs, validation details, 404/403 |
| `export-dialog.test.tsx` | Frontend | Variant grid, validation badges, Open/Diagnostic/Download/Publish |
| `render-variants.test.tsx` | Frontend | Variant selection, diagnostics modal, download triggers |

### Rollback Plan
| Failure Point | Action |
|---|---|
| FFmpeg filter graph complexity | Simplify to caption burn-in only; crop/B-roll/effects as follow-up |
| Validation false positives | Log warnings only; don't block export; manual QA override |
| Render job timeout | Configurable lease; chunk long renders; resume from checkpoint |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| FFmpeg command injection | Low | Critical | No shell interpolation; use argument list; validate all inputs |
| Render storage growth | Medium | High | TTL on failed renders; cleanup job; max variants per draft |
| Validation performance | Medium | Medium | Parallel validation; cache probe results; async validation job |
| Caption burn-in alignment | Medium | High | Test with known caption files; pixel-perfect comparison |

---

## Slice 9: CLIP-009 — Integration Polish

### Requirement IDs
- **FR-025 to FR-028** (full): All Clip Studio requirements end-to-end
- **NFR-007**: Technical render validation evidence
- **AC-CLIP-011**: Full E2E test: story → draft → edit → export → validate
- **AC-CLIP-012**: Visual regression: editor shell, preview, timeline, inspectors at 3 viewports
- **AC-CLIP-013**: Accessibility audit: keyboard, screen reader, contrast, focus, reduced motion
- **AC-CLIP-014**: Responsive behavior: tablet (preview + one inspector), desktop (full 4-pane)
- **AC-CLIP-015**: Performance: timeline 100 clips, preview seek <100ms, autosave <500ms
- **AC-CLIP-016**: Full regression: backend 800+ tests, frontend 120+ tests pass

### Acceptance Criteria IDs
| ID | Description |
|---|---|
| **AC-CLIP-011** | E2E: Create story → generate → open draft → edit (trim/split/caption/crop) → export → validate pass |
| **AC-CLIP-012** | Visual: screenshots at 1920px, 1024px, 375px; compare to approved design; no regressions |
| **AC-CLIP-013** | A11y: axe-core 0 violations; keyboard all operations; NVDA/VoiceOver labels; focus visible |
| **AC-CLIP-014** | Responsive: tablet shows preview + transcript OR inspector; desktop shows all 4 panes |
| **AC-CLIP-015** | Perf: 100 clips render <2s; seek <100ms; autosave debounced <500ms |
| **AC-CLIP-016** | Regression: all prior tests pass; no new failures |

### Dependencies
- **Required:** All CLIP-001 through CLIP-008 complete
- **Internal:** None (final integration slice)

### Files to Implement

#### Backend (New)
```
backend/tests/e2e/test_clip_studio_e2e.py             # Full E2E: story → draft → edit → export → validate
backend/tests/performance/test_timeline_perf.py       # 100 clips render, seek, autosave benchmarks
```

#### Frontend (New)
```
frontend/tests/e2e/clip-studio.e2e.ts                 # Playwright E2E: full editor workflow
frontend/tests/visual/clip-studio.visual.ts           # Playwright visual regression at 3 viewports
frontend/tests/accessibility/clip-studio.a11y.ts      # axe-core + manual keyboard/screen reader tests
frontend/tests/responsive/clip-studio.responsive.ts   # Viewport tests: tablet preview+1, desktop 4-pane
frontend/tests/performance/clip-studio.perf.ts        # Timeline render, seek, autosave benchmarks
```

#### Modified
```
frontend/jest.config.js                               # Add visual, a11y, responsive, perf test projects
frontend/playwright.config.ts                         # Visual regression config, viewports
docs/engineering/REQUIREMENTS-TRACEABILITY.csv        # Final trace rows for all FR-025 to FR-028
docs/engineering/PHASE-STATUS.md                      # Update with CLIP-STUDIO slice statuses
docs/engineering/APPROVAL-LOG.md                      # Record slice approvals
```

### Tests to Write

| Test File | Type | Coverage |
|---|---|---|
| `test_clip_studio_e2e.py` | E2E | Full workflow: story gen → draft → edits → export → validate |
| `test_timeline_perf.py` | Perf | 100 clips, seek latency, autosave timing |
| `clip-studio.e2e.ts` | E2E | Playwright: create draft, trim, split, caption, crop, export, validate |
| `clip-studio.visual.ts` | Visual | 1920/1024/375px screenshots vs approved baselines |
| `clip-studio.a11y.ts` | A11y | axe-core, keyboard all ops, NVDA/VoiceOver, focus, reduced motion |
| `clip-studio.responsive.ts` | Responsive | Tablet: preview+transcript OR inspector; Desktop: 4 panes |
| `clip-studio.perf.ts` | Perf | Timeline mount, seek, autosave, export dialog open |

### Rollback Plan
| Failure Point | Action |
|---|---|
| Visual regression failures | Update baselines if intentional; fix unintentional regressions |
| A11y violations | Fix per violation; skip only with documented justification |
| Performance regression | Profile; optimize bottlenecks; document known limits |
| E2E flakiness | Retry logic; stable test data; isolate external dependencies |

### Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Visual baseline drift | Medium | Medium | Review diffs; approve intentional changes; lock baselines on release |
| A11y scope creep | Medium | Medium | Define explicit checklist; defer nice-to-haves |
| E2E test maintenance | High | Medium | Page object model; stable selectors; minimal E2E, max unit/integration |
| Performance on CI | Medium | Low | Run perf tests on dedicated hardware; track trends not absolutes |

---

## Cross-Slice Traceability Matrix

| Requirement | CLIP-001 | CLIP-002 | CLIP-003 | CLIP-004 | CLIP-005 | CLIP-006 | CLIP-007 | CLIP-008 | CLIP-009 |
|---|---|---|---|---|---|---|---|---|---|
| FR-020 (Renders) | | | | | | | | ✅ | ✅ |
| FR-021 (Captions) | | | | | ✅ | | | | ✅ |
| FR-022 (Crop) | | | | ✅ | ✅ | | | | ✅ |
| FR-023 (Audio) | | | | | ✅ | | | | ✅ |
| FR-024 (B-roll) | | | ✅ | | | | ✅ | | ✅ |
| FR-025 (Drafts) | ✅ | | | | | | | ✅ | ✅ |
| FR-026 (Timeline) | ✅ | ✅ | ✅ | | | ✅ | | | ✅ |
| FR-027 (Edits) | | | ✅ | ✅ | | | | | ✅ |
| FR-028 (AI Edits) | | | | | | | ✅ | | ✅ |
| NFR-007 (Validation) | | | | | | | | ✅ | ✅ |

---

## Gate Status Summary

| Gate | Status | Evidence Required |
|---|---|---|
| `APPROVE SLICE PLAN CLIP-STUDIO v1` | **PENDING** | This document |
| `APPROVE SLICE CLIP-001` | NOT STARTED | Implementation + tests + verification |
| `ACCEPT SLICE CLIP-001` | NOT STARTED | Product owner acceptance |
| `APPROVE SLICE CLIP-002` | NOT STARTED | Implementation + tests + verification |
| `ACCEPT SLICE CLIP-002` | NOT STARTED | Product owner acceptance |
| ... | ... | ... |
| `APPROVE RELEASE CLIP-STUDIO v1` | NOT STARTED | All slices accepted, regression green |

---

## Next Actions

1. **Product Owner Review**: Review this slice plan for scope, sequencing, and acceptance criteria alignment
2. **Explicit Approval**: Issue `APPROVE SLICE PLAN CLIP-STUDIO v1` to proceed
3. **Architecture Review**: Confirm data model additions (Draft, Version, Timeline, Render) align with `docs/03-DATA-MODEL.md` and `docs/contracts/CONTRACT-FREEZE.md`
4. **Contract Freeze Amendment**: If new entities needed, propose `CR-CLIP-STUDIO-CONTRACTS v1` before CLIP-001 implementation
5. **Begin CLIP-001**: After plan approval, start Editor Foundation slice

---

**Document Version:** v1  
**Author:** Technical Manager (ClipYantra)  
**Reviewers:** Product Owner, Architect, QE Architect  
**Approval Token Required:** `APPROVE SLICE PLAN CLIP-STUDIO v1`