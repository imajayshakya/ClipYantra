# Visual Direction Alternatives — AI STORY STUDIO FOUNDATION v1

**Status:** DRAFT — **APPROVE VISUAL DIRECTION STORY-STUDIO v1** required  
**Version:** v1  
**Date:** 2026-12-10  
**Prerequisites:** APPROVE UX STORY-STUDIO v1 (pending), `docs/design/03-STORY-STUDIO-UX-RESEARCH.md`  
**Dependencies:** `docs/design/01-VISUAL-DIRECTIONS.md` (base ClipYantra brand), `docs/design/02-DESIGN-SYSTEM.md` (base tokens)

---

## 1. Strategic Intent

Story Studio is a **creative workspace** — not a dashboard, not a gallery. Visual language must:
- Feel like a **writer's room meets editing bay** — structured but flexible
- Support **dense information** (beats, transcripts, candidates, characters) without cognitive overload
- Maintain **ClipYantra brand DNA** while introducing **narrative-specific affordances**
- Work across **desktop creation**, **tablet review**, **mobile awareness**

---

## 2. Direction A: "Narrative Canvas" (Recommended)

### Core Metaphor
**Infinite horizontal canvas** — story flows left-to-right like a script. Beats are cards on a timeline. Context panels slide in/out. Feels spatial, not list-like.

### Color & Tone
| Aspect | Direction A |
|--------|-------------|
| **Primary accent** | Deep indigo `#3B2F8A` (story depth) + warm amber `#D4A01E` (creative spark) |
| **Background** | Canvas off-white `#FAF9F7` with subtle paper texture (1% opacity) |
| **Surface** | Elevated cards `#FFFFFF` with `box-shadow: 0 2px 8px rgba(59,47,138,0.08)` |
| **Beat states** | Draft: indigo border; Storyboarded: amber border; Ready: green border |
| **Character chips** | Role-based colors: Protagonist=amber, Antagonist=indigo, Narrator=teal, Supporting=gray |

### Typography
- **Beat titles**: `font-family: 'IBM Plex Serif', serif` — narrative voice
- **Beat descriptions**: `font-family: 'IBM Plex Sans', sans-serif` — functional
- **Transcript excerpts**: `font-family: 'JetBrains Mono', monospace` — precise timestamps
- **Character names**: `font-weight: 600` + small caps

### Layout System
```
┌─────────────────────────────────────────────────────────────────┐
│ Header: Story Title | Format | Status | Export CTA              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   BEAT CANVAS (horizontal scroll, snap to beat)                 │
│   ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐  │
│   │ Beat 1  │ │ Beat 2  │ │ Beat 3  │ │ Beat 4  │ │ Beat 5  │  │
│   │ ▼ Hook  │ │ ▼ Setup │ │ ▼ Demo  │ │ ▼ Payoff│ │ ▼ Next  │  │
│   │ [CAND]  │ │ [CAND]  │ │ [CAND]  │ │ [CAND]  │ │ [CAND]  │  │
│   └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘  │
│                                                                 │
├───────────────┬───────────────────────────┬─────────────────────┤
│ CHARS (drawer)│ GENERATION (drawer)       │ EXPORT (drawer)     │
│               │                           │                     │
│ [P] Alex      │ Stage: validate (80%)     │ Validate ✓        │
│ [S] Sam       │ Tokens: 2,847 / 128K      │ Schema: v1.2 ✓    │
│ [N] Narrator  │ Cost: $0.0042             │ Size: 47 KB       │
│               │ [Regenerate Beat 3]       │ [Export to Studio]│
└───────────────┴───────────────────────────┴─────────────────────┘
```

### Key Components
| Component | Visual Treatment |
|-----------|-----------------|
| **Beat Card** | Rounded-xl (12px), indigo top accent bar (4px), candidate thumbnail left, transcript excerpt right, character chip bottom |
| **Candidate Link** | Clickable thumbnail → opens candidate preview modal; hover shows duration, score |
| **Character Chip** | Pill, role-color left border (3px), name + role icon, click → character detail drawer |
| **Generation Progress** | Stepper: load → generate → validate → persist; each step with token/cost micro-copy |
| **Export Preview** | Collapsible JSON with syntax highlight; validation errors inline with beat mapping |

### Motion & Interaction
- **Beat reorder**: 150ms ease-out, ghost card follows cursor, adjacent beats make space
- **Drawer open**: 200ms slide from right, backdrop blur 4px
- **Candidate swap**: Beat card pulses amber 300ms, new thumbnail cross-fades
- **Generation stage complete**: Stepper dot fills with amber, subtle scale pulse

---

## 3. Direction B: "Structured Workbench"

### Core Metaphor
**Vertical list with master-detail** — like a Jira board meets script editor. Beats in left list, detail panel right. Familiar, scannable, dense.

### Color & Tone
| Aspect | Direction B |
|--------|-------------|
| **Primary accent** | Base ClipYantra blue `#2563EB` + success green `#059669` |
| **Background** | Neutral gray `#F3F4F6` — utilitarian |
| **Surface** | White `#FFFFFF` with `border: 1px solid #E5E7EB` |
| **Beat states** | Status badges: Draft (gray), Storyboarded (blue), Ready (green) |
| **Character chips** | Monochrome with role icon only |

### Typography
- **Unified**: `IBM Plex Sans` throughout — consistency over personality
- **Beat titles**: `font-weight: 600`, `font-size: 16px`
- **Transcript**: `JetBrains Mono`, `font-size: 12px`, `color: #6B7280`

### Layout System
```
┌─────────────────────────────────────────────────────────────────┐
│ Header: Story Title | Format | Status | Export                  │
├──────────────┬──────────────────────────────────────────────────┤
│ BEAT LIST    │ BEAT DETAIL PANEL                                │
│ (scrollable) │                                                  │
│ ┌──────────┐ │ Title: [Hook - 15s]          [Edit]              │
│ │ 1. Hook  │ ├──────────────────────────────────────────────────│
│ │ 2. Setup │ │ Candidate: [Thumbnail]  Candidate-003  [Swap]   │
│ │ 3. Demo  │ │ Transcript: "So today we're..." [View Full]     │
│ │ 4. Payoff│ │ Character: [P] Alex  [Change]                    │
│ │ 5. Next  │ │ Duration: [15s]  [+] [-]                         │
│ └──────────┘ │ Notes: [textarea]                                 │
│              │                                                  │
│ [Add Beat]   │ [← Prev Beat]  [Next Beat →]                     │
├──────────────┼──────────────────────────────────────────────────┤
│ TABS         │ CHARS | GENERATION | EXPORT                      │
│ [Beats] [Chr]│ (same content as Direction A, tabbed)            │
│ [Gen] [Exp]  │                                                  │
└──────────────┴──────────────────────────────────────────────────┘
```

### Key Components
| Component | Visual Treatment |
|-----------|-----------------|
| **Beat List Item** | `border-left: 3px solid` (state color), hover `bg: #F9FAFB`, drag handle left |
| **Detail Panel** | Form-like, labeled fields, inline validation, sticky header with beat title |
| **Candidate Swap** | Dropdown with search, shows thumbnail + duration + score |
| **Tabs** | Underline style, active = blue underline, `font-weight: 500` |

### Motion & Interaction
- **List reorder**: Standard drag-drop with insert indicator line
- **Detail update**: Field-level autosave indicator (saved ✓)
- **Tab switch**: Instant, no animation (density priority)

---

## 4. Direction C: "Immersive Timeline"

### Core Metaphor
**Video timeline first** — beats as segments on a waveform/timeline ruler. Visual, temporal, editor-native.

### Color & Tone
| Aspect | Direction C |
|--------|-------------|
| **Primary accent** | Base ClipYantra purple `#8B5CF6` + coral `#F97316` |
| **Background** | Dark `#111827` — editing bay feel |
| **Surface** | Elevated `#1F2937` with `border: 1px solid #374151` |
| **Beat states** | Segment fill: Draft (purple/30%), Storyboarded (purple/100%), Ready (green/100%) |
| **Character chips** | Coral for protagonist, purple for others |

### Typography
- **Timeline labels**: `JetBrains Mono`, `font-size: 11px`
- **Beat labels**: `IBM Plex Sans`, `font-weight: 500`, white on colored segment
- **Detail**: `IBM Plex Sans`, light theme in drawer

### Layout System
```
┌─────────────────────────────────────────────────────────────────┐
│ Header: Story Title | Format | Status | Export                  │
├─────────────────────────────────────────────────────────────────┤
│ TIMELINE RULER: 0:00  0:15  0:30  0:45  1:00  1:15  1:30       │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │ ████████████████████████████████████████████████████████████ │ │
│ │ █ HOOK (15s) █ SETUP (22s) █ DEMO (35s) █ PAYOFF (18s) █   │ │
│ │ ████████████████████████████████████████████████████████████ │ │
│ └─────────────────────────────────────────────────────────────┘ │
│                                                                 │
│ BEAT DETAILS (click segment → drawer from bottom)               │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │ Beat: Hook (0:00-0:15)  [P] Alex                            │ │
│ │ Candidate: Candidate-003  [Swap]  [Preview]                 │ │
│ │ Transcript: "So today we're going to..." [View Full]        │ │
│ │ [← Prev] [Next →]                        [Close]            │ │
│ └─────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│ SIDE PANEL: CHARS | GENERATION | EXPORT (collapsible)           │
└─────────────────────────────────────────────────────────────────┘
```

### Key Components
| Component | Visual Treatment |
|-----------|-----------------|
| **Timeline Segment** | Rounded ends, height 48px, label centered, hover expands to 64px with thumbnail strip |
| **Ruler** | Major ticks every 15s, minor every 5s, time format MM:SS |
| **Bottom Drawer** | Full-width, 60% height max, drag handle top, swipe down to dismiss |
| **Candidate Strip** | Mini-thumbnails inside segment (max 3), click → preview |

### Motion & Interaction
- **Segment drag**: Horizontal only, snaps to 1s grid, adjacent segments compress/expand
- **Drawer**: Spring physics, overshoot slightly, haptic on mobile
- **Zoom**: Pinch/ctrl-wheel zooms timeline ruler, segments scale proportionally

---

## 5. Comparison Matrix

| Criterion | A: Narrative Canvas | B: Structured Workbench | C: Immersive Timeline |
|-----------|---------------------|-------------------------|----------------------|
| **Narrative feel** | ★★★★★ | ★★★☆☆ | ★★★★☆ |
| **Information density** | ★★★★☆ | ★★★★★ | ★★★☆☆ |
| **Beat reorder UX** | ★★★★★ (drag) | ★★★★☆ (drag) | ★★★☆☆ (constrained) |
| **Tablet adaptation** | ★★★★☆ (drawer) | ★★★★★ (stack) | ★★★☆☆ (zoom/pan) |
| **Mobile adaptation** | ★★★☆☆ (tabs) | ★★★★☆ (tabs) | ★★☆☆☆ (zoom essential) |
| **Character mgmt visibility** | ★★★★★ (always) | ★★★☆☆ (tab) | ★★★☆☆ (drawer) |
| **Generation visibility** | ★★★★★ (always) | ★★★☆☆ (tab) | ★★★☆☆ (drawer) |
| **Export readiness check** | ★★★★★ (inline) | ★★★★☆ (inline) | ★★★☆☆ (drawer) |
| **ClipYantra brand alignment** | ★★★★☆ (evolution) | ★★★★★ (consistent) | ★★★☆☆ (divergent) |
| **Implementation complexity** | Medium | Low | High (canvas/timeline) |
| **Accessibility (keyboard)** | ★★★★☆ | ★★★★★ | ★★★☆☆ |

---

## 6. Recommendation

**Direction A: Narrative Canvas** — Best balance of:
- Narrative-first mental model (beats as story units, not list items)
- Desktop creative power (horizontal canvas, always-visible context)
- Tablet/mobile viability (drawer pattern, tab fallback)
- Brand evolution (indigo/amber extends base palette meaningfully)
- Implementation feasibility (standard layout + horizontal scroll + drawers)

**Fallback:** If tablet review is primary use case, **Direction B** is safer with lower implementation risk.

---

## 7. Token Extensions Required (for Direction A)

| Token Category | New Tokens | Values |
|----------------|------------|--------|
| **Color** | `story.indigo`, `story.amber`, `story.indigo-subtle`, `story.amber-subtle` | `#3B2F8A`, `#D4A01E`, `rgba(59,47,138,0.08)`, `rgba(212,160,30,0.12)` |
| **Color** | `beat.border.draft`, `beat.border.storyboarded`, `beat.border.ready` | `story.indigo`, `story.amber`, `#059669` |
| **Color** | `character.protagonist`, `character.antagonist`, `character.narrator`, `character.supporting` | `story.amber`, `story.indigo`, `#0D9488`, `#6B7280` |
| **Typography** | `font.narrative`, `font.functional`, `font.code` | `'IBM Plex Serif'`, `'IBM Plex Sans'`, `'JetBrains Mono'` |
| **Spacing** | `beat.gap`, `canvas.padding`, `drawer.width` | `16px`, `24px`, `384px` |
| **Border Radius** | `beat.card`, `beat.thumbnail` | `12px`, `8px` |
| **Shadow** | `beat.elevated`, `drawer.elevated` | `0 2px 8px rgba(59,47,138,0.08)`, `0 8px 32px rgba(0,0,0,0.12)` |
| **Motion** | `beat.reorder`, `drawer.slide`, `pulse.success` | `150ms ease-out`, `200ms ease-out`, `300ms ease-out` |
| **Z-Index** | `drawer`, `modal`, `toast` | `50`, `100`, `200` |

---

## 8. Decision Required

**Product Owner:** Select visual direction for Story Studio v1.

- [ ] **Direction A: Narrative Canvas** (Recommended)
- [ ] **Direction B: Structured Workbench**
- [ ] **Direction C: Immersive Timeline**

**Token extensions** will be added to `docs/design/02-DESIGN-SYSTEM.md` upon approval.

**Gate Token:** `APPROVE VISUAL DIRECTION STORY-STUDIO v1`

---

**File Location:** `docs/design/04-STORY-STUDIO-VISUAL-DIRECTIONS.md`  
**Next:** `docs/design/05-STORY-STUDIO-WIREFRAMES.md` (upon visual direction approval)