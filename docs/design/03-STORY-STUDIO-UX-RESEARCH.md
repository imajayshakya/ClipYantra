# UX Research and User Journeys — AI STORY STUDIO FOUNDATION v1

**Status:** RESEARCH COMPLETE — **APPROVE UX STORY-STUDIO v1** required  
**Version:** v1  
**Date:** 2026-12-10  
**Prerequisites:** APPROVE REQUIREMENTS STORY-STUDIO v1 ✓, APPROVE DISCOVERY v1 ✓  
**Dependencies:** `docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md` (approved requirements), `docs/design/01-UX-RESEARCH.md` (base personas), `docs/design/02-INFORMATION-ARCHITECTURE.md` (approved IA)

---

## 1. Executive Summary

This document extends the base ClipYantra UX research (`docs/design/01-UX-RESEARCH.md`) specifically for the **AI Story Studio** — a new creative workspace that transforms PROC-001 clip candidates into structured short-form narratives with AI-assisted storyboarding, character development, and clip sequencing.

**Key differentiation from base ClipYantra:**
- Base ClipYantra: Import → Transcribe → Discover (Candidates) → Edit → Render → Publish
- **Story Studio inserts between Candidates and Edit**: AI-assisted narrative structuring → Storyboard → Export spec for Clip Studio

**Persona evolution:** The 5 base personas (Podcaster, Educator, Gamer, Entertainer, Content Operator) now have a **Story Author** layer — they need to assemble clips into coherent stories with narrative arcs, not just trim individual clips.

---

## 2. Updated Personas for Story Authoring

| Persona | Story Authoring Need | Key JTBD Extension |
|---------|---------------------|-------------------|
| **P1: Solo Podcaster** | "Turn my interview into a 3-act story with hook→context→payoff" | Needs beat-level structure, guest as character, emotional arc preservation |
| **P2: Technical Educator** | "Structure tutorial as problem→setup→demo→result→next-steps" | Needs concept-flow preservation, code/screen continuity, terminology accuracy |
| **P3: Gaming Creator** | "Sequence highlights into narrative: buildup→climax→reaction→aftermath" | Needs event-density awareness, facecam placement, gameplay readability |
| **P4: Entertainment Creator** | "Preserve comedic timing: setup→punchline→callback→payoff" | Needs multi-speaker beat tracking, reaction shot linking, timing precision |
| **P5: Content Operator** | "Apply brand story templates; enforce approval on story structure" | Needs template governance, team review workflow, audit trail on story decisions |

---

## 3. Jobs-to-be-Done (Story Studio Specific)

| JTBD | Description | Success Signal |
|------|-------------|----------------|
| **JTBD-S1** | Transform candidate pool into structured story with acts/beats | Story has 3 acts, 5-15 beats, all beats linked to candidates |
| **JTBD-S2** | Define/reuse characters with traits, voice, visual refs | Character library has ≥3 chars; story uses library + story-specific |
| **JTBD-S3** | Select/apply story template matching content profile | Template selected; structure populates acts/beats correctly |
| **JTBD-S4** | AI-generates story spec from candidates + transcript + template | Generation job succeeds; output validates against schema |
| **JTBD-S5** | Manually reorder/refine beats via drag-drop timeline | Beat order persists; candidate links maintained |
| **JTBD-S6** | Export story spec for Clip Studio (EDIT-001) | Export produces valid Clip Studio JSON schema |
| **JTBD-S7** | Review/approve story structure before editing | Story status = `storyboarded`; operator can approve/reject |

---

## 4. User Journey Maps (7 Stages)

### Journey: Create Story from Source Video

| Stage | User Action | System Response | Pain Points (Hypothesized) | Recovery |
|-------|-------------|-----------------|---------------------------|----------|
| **1. Story Creation Wizard** | Click "New Story" → Select source video → Choose template → Configure format/duration | Shows source videos with rights=declared; 4 system templates + workspace templates; format presets (Reel/Short/TikTok) | Template preview unclear; format constraints confusing | Reset to step 1; template info tooltip |
| **2. Template & Profile Setup** | Select content profile → Adjust target duration → Review template structure | Profile-specific template preview; beat structure visible | Profile ↔ template mismatch not obvious | Warning banner; auto-filter templates by profile |
| **3. AI Generation Trigger** | Click "Generate Story" → Review input context summary → Confirm | Creates generation job; shows progress stages (load→generate→validate→persist) | Context summary may miss key candidates | "Show full context" expandable panel |
| **4. Generation Progress** | Watch SSE progress (10%→60%→80%→100%) → See status | Real-time stage updates; estimated time; cost tracking | Generation fails silently; no error detail | Auto-retry once; show error with "Regenerate" CTA |
| **5. Storyboard Review** | View generated beats in timeline → Play candidate previews → Read beat descriptions | Beat cards with candidate thumbnail, transcript excerpt, duration, dialogue suggestion | Beats feel generic; candidate boundaries wrong | "Regenerate beat" per beat; manual candidate swap |
| **6. Beat Editing & Character Assignment** | Drag-drop reorder beats → Edit beat title/duration/dialogue → Assign characters | Optimistic UI update; autosave; character chips on beats | Drag-drop on tablet awkward; character creation flow buried | Keyboard reorder (↑/↓); "Add character" inline |
| **7. Export & Handoff** | Click "Export to Clip Studio" → Review export preview → Confirm | Validates story spec → Creates export record → Redirects to Clip Studio with story_id | Export validation errors cryptic | Inline error mapping to beat/candidate |

---

### Journey: Character Library Management

| Stage | User Action | System Response | Pain Points |
|-------|-------------|-----------------|-------------|
| **1. Browse Library** | Open Character Library → Filter/search | Grid of character cards (name, role, avatar, trait badges) | No visual distinction between library vs story chars |
| **2. Create Character** | Click "New Character" → Fill name, role, traits → Upload voice/image refs | Creates library character; traits as structured JSON | Trait schema unclear; reference upload UX inconsistent |
| **3. Add to Story** | From library: "Add to Story" → Select story → Assign role | Links character to story; creates story-scoped copy | Role assignment confusing (protagonist vs narrator) |
| **4. Edit in Story** | Open story characters → Edit traits/dialogue style | Updates story-scoped character; library unchanged | Changes don't propagate back to library (by design) |

---

### Journey: Template Governance (Content Operator)

| Stage | User Action | System Response |
|-------|-------------|-----------------|
| **1. Browse Templates** | Open Template Browser → See system + workspace templates | System templates (locked); workspace templates (editable) |
| **2. Create Workspace Template** | "New Template" → Define name, profile, act/beat structure | Saves as workspace template; available to team |
| **3. Apply Template** | In story wizard: select workspace template | Populates story with template structure; beats pre-filled |
| **4. Audit Template Usage** | Settings → Templates → View usage stats | Shows which stories used which template; last used |

---

## 5. Critical UX Risks & Mitigations

| Risk | Impact | Mitigation (from Requirements) |
|------|--------|-------------------------------|
| **AI generates generic beats** | Low story quality; high manual edit rate | Evidence grounding: beats must reference transcript timestamps + candidate IDs |
| **Candidate boundaries don't match beat needs** | Forced to use ill-fitting clips | Manual candidate swap per beat; "Extend/Trim" candidate inline |
| **Character library becomes cluttered** | Hard to find/reuse characters | Filter by workspace/story; archive unused; search by name/trait |
| **Template too rigid** | Can't adapt to unique content | Beats editable; "Add beat" anywhere; template = starting structure only |
| **Export to Clip Studio fails silently** | Blocked workflow | Pre-export validation; inline error mapping; fallback to JSON download |
| **Tablet beat reorder unusable** | Mobile creators blocked | Keyboard reorder (↑/↓); touch target ≥48px; fallback to modal reorder |

---

## 6. Success Measures (Story Studio Specific)

| Measure | Definition | Target |
|---------|------------|--------|
| **Story Generation Success Rate** | Generations succeeded / generations attempted | > 90% |
| **Beat-to-Candidate Link Rate** | Beats with valid candidate_id / total beats | > 80% |
| **Manual Edit Rate per Story** | Beat edits (reorder, swap, text) / story | < 5 edits (AI quality baseline) |
| **Template Adoption Rate** | Stories using template / total stories | > 70% |
| **Character Reuse Rate** | Library characters used in ≥2 stories / total library chars | > 40% |
| **Export Validation Pass Rate** | Exports passing Clip Studio schema / total exports | > 98% |
| **Time to Storyboarded** | Story creation → status=storyboarded | < 15 min (incl. generation) |
| **Operator Approval Rate** | Stories approved without revision / submitted | > 60% |

---

## 7. Blocking Decisions for Product Owner

| Decision | Required For | Options | Recommendation |
|----------|--------------|---------|----------------|
| **D-S1: Beat granularity** | Beat count, UI density | 5-8 beats (coarse) vs 10-15 beats (fine) | Start with 8-12; adjustable per template |
| **D-S2: Character voice reference** | Audio upload, storage, playback | Required vs optional per character | Optional for MVP; required for "voice clone" future |
| **D-S3: Template lock level** | Operator governance | System templates immutable; workspace templates editable | System=immutable; workspace=editable; versioned |
| **D-S4: Generation input context size** | Token cost, quality | Top-5 candidates only vs top-10 + full transcript | Top-8 candidates + relevant transcript window |
| **D-S5: Beat reorder on tablet** | Responsive strategy | Drag-drop vs keyboard (↑/↓) vs modal list | Keyboard primary; drag-drop desktop-only |
| **D-S6: Story versioning** | Collaboration, audit | Immutable story + new version vs mutable with history | Immutable story; "Duplicate & Edit" for revisions |
| **D-S7: Export format for Clip Studio** | EDIT-001 contract | JSON spec vs separate API | JSON spec file (portable, versionable) |

---

## 8. Information Architecture Integration

Story Studio adds these nodes to approved IA (`docs/design/02-INFORMATION-ARCHITECTURE.md`):

### Primary Navigation Addition
| Nav Item | Route | Purpose |
|----------|-------|---------|
| **Story Studio** | `/studio` | Story list, creation wizard, workspace shell |

### Route Extensions
```
/studio                          # Story list (grid + table)
/studio/stories/new              # Creation wizard (3 steps)
/studio/stories/[storyId]        # Story workspace (main canvas)
/studio/stories/[storyId]/beats  # Beat timeline (side panel or full)
/studio/stories/[storyId]/chars  # Character manager (drawer)
/studio/library/chars            # Character library (cross-story)
/studio/library/templates        # Template browser
```

### Contextual Navigation in Story Workspace
- **Header**: Story title → Format badge → Status pill → Export CTA
- **Tabs**: Canvas | Beats | Characters | Generation | Export
- **Breadcrumbs**: Home / Studio / "Story Title" / Draft v3

---

## 9. Responsive Behavior (Per D-010, D-018)

| Viewport | Layout | Key Adaptations |
|----------|--------|-----------------|
| **Desktop (≥1024px)** | 3-panel: Beat Canvas (60%) | Characters (20%) | Generation/Export (20%) | Full drag-drop; keyboard shortcuts; multi-select |
| **Tablet (768-1023px)** | 2-panel stacked: Beat Canvas (full) → Characters/Gen/Export in drawer | Drag-drop disabled; keyboard reorder (↑/↓); touch targets 48px |
| **Mobile (<768px)** | Tabbed: [Canvas] [Beats] [Chars] [Gen] [Export] | Single-column; swipe between tabs; FAB for primary action |

**Tablet editing scope (per D-010):** Review/approve/beat-reorder only. Full timeline editing (trim, crop, caption) remains desktop-first in Clip Studio (EDIT-001).

---

## 10. Accessibility Requirements (Per NFR-010)

| Requirement | Implementation |
|-------------|----------------|
| **Keyboard navigation** | All beat actions (reorder, edit, delete, preview) via keyboard; focus visible |
| **Screen reader** | Beat cards: `role="listitem"`, `aria-label` with beat title, candidate ref, duration; Character cards: `aria-describedby` for traits |
| **Color contrast** | Status pills (draft/storyboarded/ready) meet 4.5:1; trait badges meet 3:1 |
| **Reduced motion** | Drag-drop animation disabled; beat reorder instant; progress bar non-animated option |
| **Focus management** | Modal dialogs trap focus; drawer panels restore focus on close |
| **Live regions** | Generation progress announced via `aria-live="polite"`; validation errors via `aria-live="assertive"` |

---

## 11. Research Validation Status

| Area | Status | Evidence |
|------|--------|----------|
| Base personas (5) | **Hypothesis** | From PRD; not user-validated |
| Story authoring JTBDs | **Derived** | From requirements + base JTBDs |
| Journey maps | **Designed** | Based on approved IA patterns |
| Success measures | **Proposed** | No baseline data yet |
| Blocking decisions (D-S1 to D-S7) | **Open** | Require product owner input |
| Responsive strategy | **Aligned** | With approved D-010, D-018 |
| Accessibility | **Specified** | Per NFR-010 + approved design system |

---

## 12. Next Steps

1. **Product owner resolves D-S1 through D-S7** (blocking detailed screen specs)
2. **Request `APPROVE UX STORY-STUDIO v1`** with this research as evidence
3. **Proceed to Visual Direction** (`docs/design/04-STORY-STUDIO-VISUAL-DIRECTIONS.md`) with product designer
4. **Proceed to Wireframes** (`docs/design/05-STORY-STUDIO-WIREFRAMES.md`) for 7 key screens
5. **Design System Extensions** (`docs/design/06-STORY-STUDIO-DESIGN-SYSTEM.md`) for new components

---

## 13. Gate Status

**Current Gate:** UX Research Complete → **NEEDS APPROVAL**  
**Required Token:** `APPROVE UX STORY-STUDIO v1`  
**Blockers:** Product owner decisions on D-S1 through D-S7 (can be resolved in parallel with approval)

---

**File Location:** `docs/design/03-STORY-STUDIO-UX-RESEARCH.md`  
**Related:** `docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md` (requirements), `docs/design/01-UX-RESEARCH.md` (base personas), `docs/design/02-INFORMATION-ARCHITECTURE.md` (approved IA)