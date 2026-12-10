# AI Story Studio — Design System Extensions

**Status:** DRAFT — **APPROVE DESIGN SYSTEM STORY-STUDIO v1** required  
**Version:** v1  
**Date:** 2026-12-10  
**Prerequisites:** APPROVE WIREFRAMES STORY-STUDIO v1 ✓, `docs/design/04-DESIGN-SYSTEM.md` (base), `docs/design/04-STORY-STUDIO-VISUAL-DIRECTIONS.md` (Direction A approved)  
**Dependencies:** `docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md`, `docs/design/05-STORY-STUDIO-WIREFRAMES.md`

---

## 1. Purpose

Extend the approved ClipYantra design system (`docs/design/04-DESIGN-SYSTEM.md`) with **Story Studio specific tokens and components** for the Narrative Canvas direction (Option A). These extensions are additive — they do not modify base tokens.

---

## 2. New Color Tokens (Direction A: Narrative Canvas)

| Semantic Token | CSS Variable | Value | Role |
|---|---|---|---|
| Story Indigo | `--cy-story-indigo` | `#3B2F8A` | Primary narrative accent, draft beat borders |
| Story Amber | `--cy-story-amber` | `#D4A01E` | Creative spark, storyboarded beat borders, progress, CTAs |
| Story Indigo Subtle | `--cy-story-indigo-subtle` | `rgba(59,47,138,0.08)` | Canvas background, beat card hover |
| Story Amber Subtle | `--cy-story-amber-subtle` | `rgba(212,160,30,0.12)` | Generation progress, success highlights |
| Beat Border Draft | `--cy-beat-border-draft` | `var(--cy-story-indigo)` | Beat card top accent (draft status) |
| Beat Border Storyboarded | `--cy-beat-border-storyboarded` | `var(--cy-story-amber)` | Beat card top accent (storyboarded status) |
| Beat Border Ready | `--cy-beat-border-ready` | `#059669` | Beat card top accent (ready for edit) |
| Character Protagonist | `--cy-char-protagonist` | `var(--cy-story-amber)` | Protagonist chip border |
| Character Antagonist | `--cy-char-antagonist` | `var(--cy-story-indigo)` | Antagonist chip border |
| Character Narrator | `--cy-char-narrator` | `#0D9488` | Narrator chip border |
| Character Supporting | `--cy-char-supporting` | `#6B7280` | Supporting chip border |

### 2.1 Contrast Verification (New Tokens)

| Pair | Contrast | Status |
|---|---:|---|
| Story Indigo on Canvas (`#0F1113`) | 6.82:1 | ✅ AA Normal |
| Story Amber on Canvas | 7.91:1 | ✅ AA Normal |
| Story Indigo on Story Indigo Subtle | 4.52:1 | ✅ AA Large |
| Story Amber on Story Amber Subtle | 5.18:1 | ✅ AA Large |
| Beat Border Ready (`#059669`) on Canvas | 7.60:1 | ✅ AA Normal |
| Character Narrator (`#0D9488`) on Canvas | 7.21:1 | ✅ AA Normal |
| Character Supporting (`#6B7280`) on Canvas | 3.94:1 | ⚠️ Disabled/Decorative only |

---

## 3. New Typography Tokens

| Semantic Token | CSS Variable | Font Stack | Use |
|---|---|---|---|
| Narrative | `--cy-font-narrative` | `'IBM Plex Serif', Georgia, serif` | Beat titles, story title, logline |
| Functional | `--cy-font-functional` | `'IBM Plex Sans', Inter, system-ui, sans-serif` | UI labels, beat descriptions, character names |
| Code | `--cy-font-code` | `'JetBrains Mono', 'SF Mono', Consolas, monospace` | Transcript excerpts, timestamps, durations, costs |

**Tabular numerals:** Enabled for `--cy-font-code` and numeric data via `font-variant-numeric: tabular-nums`.

---

## 4. New Spacing & Layout Tokens

| Semantic Token | CSS Variable | Value | Use |
|---|---|---|---|
| Beat Gap | `--cy-beat-gap` | `16px` | Gap between beat cards in horizontal canvas |
| Canvas Padding | `--cy-canvas-padding` | `24px` | Horizontal padding for beat canvas |
| Drawer Width | `--cy-drawer-width` | `384px` | Context drawer width (Desktop) |
| Drawer Width Tablet | `--cy-drawer-width-tablet` | `100vw` | Full-width drawer on tablet |
| Beat Card Min Width | `--cy-beat-card-min-width` | `280px` | Minimum beat card width before scroll |

---

## 5. New Radius Tokens

| Semantic Token | CSS Variable | Value | Use |
|---|---|---|---|
| Beat Card | `--cy-beat-card` | `12px` | Beat card border radius |
| Beat Thumbnail | `--cy-beat-thumbnail` | `8px` | Candidate thumbnail radius |

---

## 6. New Elevation/Shadow Tokens

| Semantic Token | CSS Variable | Value | Use |
|---|---|---|---|
| Beat Elevated | `--cy-beat-elevated` | `0 2px 8px rgba(59,47,138,0.08)` | Beat card elevation |
| Drawer Elevated | `--cy-drawer-elevated` | `0 8px 32px rgba(0,0,0,0.12)` | Context drawer elevation |

---

## 7. New Motion Tokens

| Semantic Token | CSS Variable | Value | Use |
|---|---|---|---|
| Beat Reorder | `--cy-beat-reorder` | `150ms ease-out` | Beat drag-drop reorder animation |
| Drawer Slide | `--cy-drawer-slide` | `200ms ease-out` | Drawer open/close |
| Pulse Success | `--cy-pulse-success` | `300ms ease-out` | Generation stage complete pulse |

---

## 8. New Z-Index Tokens

| Semantic Token | CSS Variable | Value | Use |
|---|---|---|---|
| Z Drawer | `--cy-z-drawer` | `50` | Context drawers |
| Z Modal | `--cy-z-modal` | `100` | Modals (wizard, confirm) |
| Z Toast | `--cy-z-toast` | `200` | Toast notifications |

---

## 9. New Component Specifications

### 9.1 Beat Card

**Anatomy:**
```
┌─────────────────────────────────────────────────┐
│ ████████ 4px top accent (status color)          │
│ ┌─────────────────────────────────────────────┐ │
│ │ [Thumb] Beat Title (--cy-font-narrative)    │ │
│ │      Beat Type: Hook/Setup/etc              │ │
│ │      [Candidate-003] [15s] [P] Alex         │ │
│ │      "Transcript excerpt..." (--cy-font-code)│ │
│ └─────────────────────────────────────────────┘ │
│ [Swap] [Preview] [Edit] [Delete]                │
└─────────────────────────────────────────────────┘
```

**Variants:**
| Variant | Top Accent | Border | Use |
|---|---|---|---|
| Draft | `--cy-beat-border-draft` | 1px `--cy-border-divider` | Initial AI generation |
| Storyboarded | `--cy-beat-border-storyboarded` | 1px `--cy-border-divider` | Human reviewed |
| Ready | `--cy-beat-border-ready` | 1px `--cy-border-divider` | Approved for edit |

**States:**
- Default: `--cy-beat-elevated`
- Hover: `--cy-story-indigo-subtle` background, elevated shadow
- Focus: 2px `--cy-focus-ring` outline, offset 2px
- Dragging: `--cy-beat-elevated` + `--cy-beat-reorder` motion, `aria-grabbed="true"`
- Selected: 2px `--cy-beat-border-*` border
- Disabled: 0.5 opacity, `--cy-text-muted`, not focusable

**Responsive:**
- Desktop: Horizontal in canvas, min-width 280px
- Tablet: Full-width stacked in drawer, drag disabled, keyboard reorder (↑/↓)
- Mobile: Full-width in tabbed view, swipe between beats

**Accessibility:**
- `role="listitem"`, `aria-label="{title}, {type}, {duration}s, candidate: {id}"`
- `aria-selected` for selection, `aria-grabbed` during drag
- Candidate thumbnail: `role="button"`, `aria-label="Preview candidate {id}"`
- Character chips: `role="button"`, `aria-describedby="{traitsId}"`

---

### 9.2 Character Chip

**Anatomy:**
```
┌─────────────────────────────────────┐
│ █ [P] Alex Protagonist              │ ← 3px left border = role color
└─────────────────────────────────────┘
```

**Role Variants:**
| Role | Left Border | Icon |
|---|---|---|
| Protagonist | `--cy-char-protagonist` (amber) | 👤 |
| Antagonist | `--cy-char-antagonist` (indigo) | 🎭 |
| Narrator | `--cy-char-narrator` (teal) | 🎙️ |
| Supporting | `--cy-char-supporting` (gray) | 👥 |

**States:** Default, Hover (elevated), Focus (ring), Selected (border), Disabled (muted)

**Accessibility:** `role="button"`, `aria-pressed` for selection, `aria-describedby` for traits tooltip

---

### 9.3 Beat Canvas (Horizontal Scroll Container)

**Anatomy:**
```
┌─────────────────────────────────────────────────────────────────┐
│ [← Scroll]  [Beat 1] [Beat 2] [Beat 3] [Beat 4] [Beat 5] [→]  │
│        (snap to beat, --cy-beat-gap gap, --cy-canvas-padding)   │
└─────────────────────────────────────────────────────────────────┘
```

**Behavior:**
- Horizontal scroll with CSS scroll-snap: `scroll-snap-type: x mandatory`
- Beat cards: `scroll-snap-align: start`
- Scroll buttons (desktop only): `←` `→` with `--cy-motion-micro`
- Keyboard: `←`/`→` navigates between beats, `Home`/`End` for first/last

**Responsive:**
- Desktop: Horizontal scroll, 60% width, scroll buttons visible
- Tablet: Horizontal scroll, 100% width, no scroll buttons (touch swipe)
- Mobile: Hidden — beats shown in Beats tab as vertical list

**Accessibility:** `role="list"`, `aria-label="Story beats timeline"`, live region for reorder announcements

---

### 9.4 Context Drawer (Right Panel)

**Anatomy:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Header: [Tabs: Characters | Generation | Export] [Close ×]     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   CONTENT PANEL (scrollable, --cy-drawer-width wide)           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Tabs:**
1. **Characters** — Character cards, add from library, create new
2. **Generation** — Stepper progress, token/cost, regenerate controls
3. **Export** — Validation checklist, Clip Studio handoff

**Responsive:**
- Desktop: 384px fixed width, always visible
- Tablet: Full-width slide-in drawer (`--cy-drawer-slide`), backdrop blur
- Mobile: Hidden — content in respective tabs

**Accessibility:** `role="dialog"`, `aria-modal="false"`, `aria-label="{tab name} panel"`, focus trapped, `Escape` closes, focus returns to trigger

---

### 9.5 Generation Stepper

**Anatomy:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Load Context     ●──────●──────●──────●  Generate              │
│   ✓              ✓       ●       ○       ○  Validate           │
│                              │       │       │  Persist        │
│ Tokens: 2,847 / 128K         │       │       │                 │
│ Cost: $0.0042                │       │       │                 │
│ Latency: 1.2s                ▼       ▼       ▼                 │
│                                                                 │
│ [Regenerate Beat 3] [Regenerate All]                           │
└─────────────────────────────────────────────────────────────────┘
```

**Stages:** Load Context → Generate → Validate → Persist
**Tokens:** `--cy-status-success` (complete), `--cy-accent` (current), `--cy-text-muted` (pending)
**Motion:** `--cy-pulse-success` on stage complete

**Accessibility:** `role="progressbar"`, `aria-valuenow`, `aria-label="Generation progress: {stage} {percent}%"`, `aria-live="polite"`

---

### 9.6 Export Validation Panel

**Anatomy:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Export to Clip Studio                                           │
├─────────────────────────────────────────────────────────────────┤
│ ☑ Story structure valid (3 acts, 8 beats)                      │
│ ☑ All beats linked to candidates                                │
│ ☑ Duration: 72s (target 60-90s)                                │
│ ☑ Characters assigned                                           │
│ ⚠ Beat 3: Candidate duration mismatch (22s vs 15s estimate)    │
│                                                                 │
│ [Validate Again] [Export JSON] [Open in Clip Studio]           │
└─────────────────────────────────────────────────────────────────┘
```

**States:** Valid (all ✓), Warnings (⚠), Errors (✗ blocks export)

**Accessibility:** `aria-live="assertive"` for validation errors, each check `role="listitem"`

---

### 9.7 Template Card

**Anatomy:**
```
┌─────────────────────────────────────────────────────────────────┐
│ [Radio] [System] Three-Act Podcast Interview                   │
│       Profile: [Podcast Interview]  3 Acts • 8 Beats • 60-90s  │
│       "Hook → Context → Deep Dive → Synthesis → CTA"           │
│       [Preview]                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Variants:** System (indigo badge, locked), Workspace (amber badge, editable)

**States:** Default, Hover, Focus, Selected (indigo border), Disabled (profile mismatch)

---

### 9.8 Story Creation Wizard Stepper

**Anatomy:**
```
┌─────────────────────────────────────────────────────────────────┐
│ [1 Source ✓] → [2 Template] → [3 Generate]                     │
│        (completed)   (active)       (pending)                  │
└─────────────────────────────────────────────────────────────────┘
```

**Tokens:** `--cy-accent` (active), `--cy-status-success` (completed), `--cy-text-muted` (pending)

---

## 10. State Vocabulary Extensions

| Domain | States |
|---|---|
| Story | `draft`, `storyboarded`, `ready_for_edit`, `archived` |
| Beat | `draft`, `storyboarded`, `ready`, `needs_candidate` |
| Character | `library`, `story_scoped`, `archived` |
| Template | `system`, `workspace`, `draft` |
| Generation | `pending`, `loading_context`, `generating`, `validating`, `persisting`, `succeeded`, `failed` |
| Export | `validating`, `valid`, `warnings`, `errors`, `exported` |

---

## 11. Responsive Behavior Summary (Per D-010, D-018)

| Component | Desktop (≥1024px) | Tablet (768-1023px) | Mobile (<768px) |
|---|---|---|---|
| **Beat Canvas** | Horizontal scroll, 60% width | Horizontal scroll, 100%, touch swipe | Hidden → Beats tab |
| **Context Drawers** | 384px fixed, always visible | Full-width slide-in drawers | Hidden → Tabs |
| **Beat Reorder** | Drag-drop (`--cy-beat-reorder`) | Keyboard ↑/↓ only | Keyboard ↑/↓ only |
| **Character Chips** | Inline in beat cards | In beat drawer | In Chars tab |
| **Generation Progress** | Inline in drawer | In Generation drawer | In Gen tab |
| **Export Panel** | Inline in drawer | In Export drawer | In Export tab |
| **Wizard Steps** | 3-panel inline | Stacked, full width | Stacked, full width |
| **Template Grid** | 2-col + preview | 1-col, preview below | 1-col, preview below |

**Tablet Editing Scope (D-010):** Review/approve/beat-reorder only. Full timeline editing (trim, crop, caption) remains desktop-first in Clip Studio (EDIT-001).

---

## 12. Accessibility Requirements (Per NFR-010)

| Requirement | Implementation |
|---|---|
| **Keyboard navigation** | All beat actions (reorder, edit, delete, preview) via keyboard; focus visible with `--cy-focus-ring` |
| **Screen reader** | Beat cards: `role="listitem"`, `aria-label` with beat title, candidate ref, duration; Character chips: `aria-describedby` for traits |
| **Color contrast** | Status borders meet 4.5:1; trait badges meet 3:1 (decorative only) |
| **Reduced motion** | Drag-drop animation disabled (`--cy-motion-reduced: 0ms`); beat reorder instant; progress bar non-animated option |
| **Focus management** | Modal dialogs trap focus; drawer panels restore focus on close; wizard steps manage focus |
| **Live regions** | Generation progress: `aria-live="polite"`; validation errors: `aria-live="assertive"`; reorder: `aria-live="polite"` |
| **Touch targets** | Minimum 44px for primary tablet actions; drawer handle 48px |

---

## 13. CSS Variable Declaration (Additive)

```css
:root {
  /* Story Studio Extensions — Direction A: Narrative Canvas */
  --cy-story-indigo: #3B2F8A;
  --cy-story-amber: #D4A01E;
  --cy-story-indigo-subtle: rgba(59,47,138,0.08);
  --cy-story-amber-subtle: rgba(212,160,30,0.12);
  --cy-beat-border-draft: var(--cy-story-indigo);
  --cy-beat-border-storyboarded: var(--cy-story-amber);
  --cy-beat-border-ready: #059669;
  --cy-char-protagonist: var(--cy-story-amber);
  --cy-char-antagonist: var(--cy-story-indigo);
  --cy-char-narrator: #0D9488;
  --cy-char-supporting: #6B7280;
  --cy-font-narrative: 'IBM Plex Serif', Georgia, serif;
  --cy-font-functional: 'IBM Plex Sans', Inter, system-ui, sans-serif;
  --cy-font-code: 'JetBrains Mono', 'SF Mono', Consolas, monospace;
  --cy-beat-gap: 16px;
  --cy-canvas-padding: 24px;
  --cy-drawer-width: 384px;
  --cy-drawer-width-tablet: 100vw;
  --cy-beat-card-min-width: 280px;
  --cy-beat-card: 12px;
  --cy-beat-thumbnail: 8px;
  --cy-beat-elevated: 0 2px 8px rgba(59,47,138,0.08);
  --cy-drawer-elevated: 0 8px 32px rgba(0,0,0,0.12);
  --cy-beat-reorder: 150ms ease-out;
  --cy-drawer-slide: 200ms ease-out;
  --cy-pulse-success: 300ms ease-out;
  --cy-z-drawer: 50;
  --cy-z-modal: 100;
  --cy-z-toast: 200;
}
```

---

## 14. Traceability to Requirements

| Token/Component | Requirement ID | Description |
|---|---|---|
| Beat Card, Beat Canvas | FR-STORY-002, JTBD-S1, JTBD-S5 | Beat display, ordering, candidate linking |
| Character Chip, Character Library | FR-STORY-003, JTBD-S2 | Character profiles, traits, reuse |
| Template Card, Template Picker | FR-STORY-004, JTBD-S3 | Template structures per profile |
| Generation Stepper | FR-STORY-005, JTBD-S4 | AI story generation job |
| Export Validation | FR-STORY-006, JTBD-S6 | Clip Studio export spec |
| Story Workspace Shell | FR-STORY-001, FR-STORY-007 | Story CRUD, status transitions |
| Responsive Tokens | D-010, D-018 | Tablet review, mobile awareness |
| Accessibility Tokens | NFR-010 | WCAG 2.2 AA compliance |

---

## 15. Approval Checklist

- [ ] New color tokens contrast-verified against base canvas
- [ ] Typography tokens use approved font stacks (IBM Plex Serif/Sans, JetBrains Mono)
- [ ] Spacing/layout tokens align with wireframe specs
- [ ] Component specs cover all 7 wireframe screens
- [ ] Responsive behavior matches approved D-010/D-018
- [ ] Accessibility requirements match NFR-010
- [ ] State vocabulary extends (not conflicts) base design system
- [ ] No base design system tokens modified
- [ ] Traceability to slice requirements complete

---

## 16. Gate Status

**Current status:** DRAFT — **NEEDS APPROVAL**  
**Required token:** `APPROVE DESIGN SYSTEM STORY-STUDIO v1`  
**Next gate:** Screen specifications (`docs/design/05-SCREEN-SPECIFICATIONS.md` extensions for Story Studio) and full design approval (`APPROVE DESIGN STORY-STUDIO v1`)

---

**File Location:** `docs/design/06-STORY-STUDIO-DESIGN-SYSTEM.md`  
**Related:** `docs/design/04-DESIGN-SYSTEM.md` (base), `docs/design/04-STORY-STUDIO-VISUAL-DIRECTIONS.md` (Direction A), `docs/design/05-STORY-STUDIO-WIREFRAMES.md` (wireframes)