I'll create the comprehensive wireframes document for all 7 key AI Story Studio screens based on the approved requirements, UX research, visual direction, design system, and responsive strategy.

---

# AI Story Studio â€” Low-Fidelity Wireframes & Content Hierarchy

**Status:** DRAFT â€” **APPROVE WIREFRAMES STORY-STUDIO v1** required  
**Version:** v1  
**Date:** 2026-12-10  
**Prerequisites:** APPROVE REQUIREMENTS STORY-STUDIO v1 âœ“, APPROVE UX STORY-STUDIO v1 âœ“, APPROVE VISUAL DIRECTION STORY-STUDIO v1 âœ“ (Direction A: Narrative Canvas)  
**Dependencies:** `docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md`, `docs/design/03-STORY-STUDIO-UX-RESEARCH.md`, `docs/design/04-STORY-STUDIO-VISUAL-DIRECTIONS.md`, `docs/design/04-DESIGN-SYSTEM.md`, `docs/design/08-RESPONSIVE-STRATEGY.md`  
**Design Direction:** Option A â€” Narrative Canvas (Indigo/Amber, IBM Plex Serif/Sans, JetBrains Mono)

---

## 1. Design Token References (Direction A)

All wireframes reference these semantic tokens from the approved visual direction and base design system:

| Category | Token | Value | Usage |
|----------|-------|-------|-------|
| **Color** | `--cy-story-indigo` | `#3B2F8A` | Primary accent, beat borders (draft), header accents |
| **Color** | `--cy-story-amber` | `#D4A01E` | Creative spark, beat borders (storyboarded), progress, CTAs |
| **Color** | `--cy-story-indigo-subtle` | `rgba(59,47,138,0.08)` | Canvas background, beat card hover |
| **Color** | `--cy-story-amber-subtle` | `rgba(212,160,30,0.12)` | Generation progress, success highlights |
| **Color** | `--cy-beat-border-draft` | `--cy-story-indigo` | Beat card top accent (draft) |
| **Color** | `--cy-beat-border-storyboarded` | `--cy-story-amber` | Beat card top accent (storyboarded) |
| **Color** | `--cy-beat-border-ready` | `#059669` | Beat card top accent (ready for edit) |
| **Color** | `--cy-char-protagonist` | `--cy-story-amber` | Protagonist chip border |
| **Color** | `--cy-char-antagonist` | `--cy-story-indigo` | Antagonist chip border |
| **Color** | `--cy-char-narrator` | `#0D9488` | Narrator chip border |
| **Color** | `--cy-char-supporting` | `#6B7280` | Supporting chip border |
| **Typography** | `--cy-font-narrative` | `'IBM Plex Serif', serif` | Beat titles, story title, logline |
| **Typography** | `--cy-font-functional` | `'IBM Plex Sans', sans-serif` | UI labels, beat descriptions, character names |
| **Typography** | `--cy-font-code` | `'JetBrains Mono', monospace` | Transcript excerpts, timestamps, durations |
| **Spacing** | `--cy-beat-gap` | `16px` | Gap between beat cards in canvas |
| **Spacing** | `--cy-canvas-padding` | `24px` | Canvas horizontal padding |
| **Spacing** | `--cy-drawer-width` | `384px` | Context drawer width (desktop) |
| **Radius** | `--cy-beat-card` | `12px` | Beat card border radius |
| **Radius** | `--cy-beat-thumbnail` | `8px` | Candidate thumbnail radius |
| **Shadow** | `--cy-beat-elevated` | `0 2px 8px rgba(59,47,138,0.08)` | Beat card elevation |
| **Shadow** | `--cy-drawer-elevated` | `0 8px 32px rgba(0,0,0,0.12)` | Drawer elevation |
| **Motion** | `--cy-beat-reorder` | `150ms ease-out` | Beat drag-drop reorder |
| **Motion** | `--cy-drawer-slide` | `200ms ease-out` | Drawer open/close |
| **Motion** | `--cy-pulse-success` | `300ms ease-out` | Generation stage complete pulse |
| **Z-Index** | `--cy-z-drawer` | `50` | Context drawers |
| **Z-Index** | `--cy-z-modal` | `100` | Modals (wizard, confirm) |
| **Z-Index** | `--cy-z-toast` | `200` | Toast notifications |

---

## 2. Responsive Breakpoints (Per D-010, D-018)

| Viewport | Label | Layout Policy |
|----------|-------|---------------|
| **â‰¥1024px** | Desktop | 3-panel: Beat Canvas (60%) | Characters (20%) | Generation/Export (20%) |
| **768-1023px** | Tablet | 2-panel stacked: Beat Canvas (full) â†’ Drawers for Chars/Gen/Export |
| **<768px** | Mobile | Tabbed: [Canvas] [Beats] [Chars] [Gen] [Export] â€” single column |

**Tablet Editing Scope (D-010):** Review/approve/beat-reorder only. Full timeline editing (trim, crop, caption) remains desktop-first in Clip Studio (EDIT-001).

---

## 3. Keyboard Navigation & Accessibility Conventions

### Global Keyboard Patterns
| Pattern | Keys | ARIA Notes |
|---------|------|------------|
| **Tab navigation** | `Tab` / `Shift+Tab` | Focus order follows visual hierarchy |
| **Beat reorder (desktop)** | `Space` (pick up) â†’ `â†/â†’` (move) â†’ `Space` (drop) | `aria-grabbed="true"` during drag |
| **Beat reorder (tablet/mobile)** | `â†‘/â†“` (move beat up/down) | Live region announces new position |
| **Drawer open/close** | `Enter`/`Space` on trigger | Focus trapped in drawer; `Escape` closes |
| **Modal dialog** | `Enter`/`Space` on trigger | Focus trapped; `Escape` cancels; focus returns to trigger |
| **Table/wizard navigation** | `Tab` between fields; `Enter` submits | `aria-live="assertive"` for validation errors |
| **Generation progress** | Auto-announced | `aria-live="polite"` for stage updates |
| **Candidate preview** | `Enter` on thumbnail | Opens modal; focus on close button |

### Screen Reader Annotations
- **Beat cards:** `role="listitem"`, `aria-label="{beatTitle}, {beatType}, {duration}s, candidate: {candidateId}"`
- **Character chips:** `role="button"`, `aria-describedby="{traitsId}"`, `aria-pressed` for selection
- **Status pills:** `role="status"`, `aria-live="polite"` for changes
- **Progress stepper:** `role="progressbar"`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`, `aria-label="Generation progress: {stage} {percent}%"`
- **Empty states:** `role="status"`, `aria-live="polite"` with actionable guidance

---

## 4. Screen 1 â€” Story List (`/studio/stories`)

### 4.1 Content Hierarchy (Desktop â‰¥1024px)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL: Sidebar (240px) | TOP BAR (56px) â€” "Story Studio" | Search | Notif | User  â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ PAGE HEADER (--cy-space-6 vertical padding)                                         â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ H1: "Stories" (--cy-type-h1, --cy-font-functional)                              â”‚ â”‚
â”‚ â”‚ Subtitle: "Transform candidates into structured narratives" (--cy-text-secondary)â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ PRIMARY ACTION BAR (--cy-space-4 gap)                                               â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ [+ New Story] (Primary Button, --cy-accent)     View Toggle: [Grid] [Table]    â”‚ â”‚
â”‚ â”‚ Filter: [Status â–¼] [Profile â–¼] [Date â–¼] [Clear]                                â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ CONTENT AREA                                                                        â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ GRID MODE (default)                                                             â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚ â”‚
â”‚ â”‚ â”‚ Story A  â”‚ â”‚ Story B  â”‚ â”‚ Story C  â”‚ â”‚ Story D  â”‚ â”‚ Story E  â”‚ â”‚ Story F  â”‚  â”‚ â”‚
â”‚ â”‚ â”‚  â–¼       â”‚ â”‚  â–¼       â”‚ â”‚  â–¼       â”‚ â”‚  â–¼       â”‚ â”‚  â–¼       â”‚ â”‚  â–¼       â”‚  â”‚ â”‚
â”‚ â”‚ â”‚ Reel     â”‚ â”‚ Short    â”‚ â”‚ TikTok   â”‚ â”‚ Reel     â”‚ â”‚ Short    â”‚ â”‚ Reel     â”‚  â”‚ â”‚
â”‚ â”‚ â”‚ â–¢â—â—â—â—    â”‚ â”‚ â–¢â–¢â—â—â—    â”‚ â”‚ â–¢â–¢â–¢â—â—    â”‚ â”‚ â–¢â—â—â—â—    â”‚ â”‚ â–¢â–¢â—â—â—    â”‚ â”‚ â–¢â–¢â–¢â–¢â—    â”‚  â”‚ â”‚
â”‚ â”‚ â”‚ Draft    â”‚ â”‚ Storybd  â”‚ â”‚ Ready    â”‚ â”‚ Draft    â”‚ â”‚ Draft    â”‚ â”‚ Storybd  â”‚  â”‚ â”‚
â”‚ â”‚ â”‚ 2d ago   â”‚ â”‚ 5h ago   â”‚ â”‚ 1w ago   â”‚ â”‚ 3d ago   â”‚ â”‚ 1h ago   â”‚ â”‚ 4d ago   â”‚  â”‚ â”‚
â”‚ â”‚ â”‚ [Open]   â”‚ â”‚ [Open]   â”‚ â”‚ [Open]   â”‚ â”‚ [Open]   â”‚ â”‚ [Open]   â”‚ â”‚ [Open]   â”‚  â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚ â”‚
â”‚ â”‚ TABLE MODE (toggle)                                                             â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚    â”‚ Title        â”‚ Format â”‚ Profile  â”‚ Status  â”‚ Beats    â”‚ Updated â”‚ Act.  â”‚ â”‚ â”‚
â”‚ â”‚ â”œâ”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚ â”‚
â”‚ â”‚ â”‚ â˜  â”‚ Story A      â”‚ Reel   â”‚ Podcast  â”‚ Draft   â”‚ 8        â”‚ 2d ago  â”‚ â–¼     â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â˜  â”‚ Story B      â”‚ Short  â”‚ Educate  â”‚ Storybd â”‚ 12       â”‚ 5h ago  â”‚ â–¼     â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ EMPTY STATE (no stories)                                                            â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ [Illustration: blank storyboard]                                                â”‚ â”‚
â”‚ â”‚ H2: "No stories yet"                                                            â”‚ â”‚
â”‚ â”‚ Body: "Create your first story from a source video and a template."             â”‚ â”‚
â”‚ â”‚ [+ New Story] (Primary)                                                         â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 4.2 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Page Title** | H1 | â€” | `--cy-type-h1`, `--cy-font-functional`, `--cy-text-primary` | FR-STORY-002 |
| **Subtitle** | Body | â€” | `--cy-type-body`, `--cy-text-secondary` | â€” |
| **New Story CTA** | Primary Button | Default, Hover, Focus, Disabled (no rights-declared media) | `--cy-accent`, `--cy-accent-hover`, `--cy-focus-ring`, `--cy-motion-micro` | FR-STORY-001 |
| **View Toggle** | Segmented Control | Grid (active), Table | `--cy-border-control`, `--cy-accent` (active) | FR-STORY-002 |
| **Filter Chips** | Combobox | Open, Selected, Empty | `--cy-border-control`, `--cy-surface-panel` | FR-STORY-002 |
| **Story Card (Grid)** | Card | Default, Hover, Focus, Loading (skeleton), Empty | `--cy-surface-panel`, `--cy-beat-elevated`, `--cy-radius-panel`, `--cy-beat-gap` | FR-STORY-002 |
| **Story Card Thumbnail** | Image | Loaded, Loading (skeleton), Error (placeholder) | `--cy-beat-thumbnail`, `--cy-space-3` | FR-STORY-001 |
| **Format Badge** | Badge | Reel/Short/TikTok | `--cy-font-functional`, `--cy-radius-pill`, `--cy-space-1` | FR-STORY-001 |
| **Progress Indicator** | Progress Ring | 0-100% (beats complete) | `--cy-story-indigo` (incomplete), `--cy-story-amber` (complete) | JTBD-S1 |
| **Status Pill** | Status Indicator | Draft (indigo border), Storyboarded (amber border), Ready (green border), Archived (muted) | `--cy-beat-border-draft`, `--cy-beat-border-storyboarded`, `--cy-beat-border-ready`, `--cy-text-muted` | FR-STORY-002 |
| **Table Row** | DataTable Row | Default, Hover, Selected, Focus | `--cy-border-divider`, `--cy-surface-raised` (hover) | FR-STORY-002 |
| **Row Actions Menu** | Dropdown | Open, Closed | `--cy-z-dropdown`, `--cy-surface-raised`, `--cy-radius-panel` | FR-STORY-002 |
| **Empty State** | EmptyState | â€” | `--cy-text-secondary`, `--cy-space-8` vertical | FR-STORY-002 |
| **Loading Skeleton** | Skeleton | Pulse animation | `--cy-surface-raised`, `--cy-motion-panel` | FR-STORY-002 |

### 4.3 Responsive Behavior

| Breakpoint | Grid | Table | Filters | Actions |
|------------|------|-------|---------|---------|
| **Desktop (â‰¥1024px)** | 6-col (min 280px) | Full columns | Inline chips | Inline primary + overflow menu |
| **Tablet (768-1023px)** | 3-col (min 300px) | Collapsible: Title, Format, Status, Actions | Drawer (filter icon) | FAB: [+ New Story] bottom-right |
| **Mobile (<768px)** | 1-col (full width) | Card list (stacked) | Bottom sheet | Sticky bottom: [+ New Story] |

### 4.4 State Variations

| State | Visual | Content | Action |
|-------|--------|---------|--------|
| **Empty** | Illustration + centered copy | "No stories yet. Create your first story from a source video." | [+ New Story] primary |
| **Loading** | Skeleton cards (6 placeholders) | Pulse animation | Disable filters, CTA |
| **Error** | Toast (top-right) | "Failed to load stories. [Retry]" | Retry button |
| **Partial Failure** | Loaded stories + toast | "Some stories failed to load" | Retry failed only |
| **Disabled CTA** | `--cy-text-muted`, `--cy-border-control` | "No source videos with declared rights" | Tooltip on hover |

### 4.5 Keyboard Flow (Desktop)

```
Tab 1: [+ New Story] â†’ Tab 2: View Toggle (Grid) â†’ Tab 3: View Toggle (Table) 
â†’ Tab 4: Status Filter â†’ Tab 5: Profile Filter â†’ Tab 6: Date Filter â†’ Tab 7: Clear
â†’ Tab 8: First Story Card (Grid) / First Table Row â†’ Arrow keys navigate cards/rows
â†’ Enter/Space on card/row â†’ Open story workspace
â†’ Escape on filter combobox â†’ Close filter
```

### 4.6 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Story List Grid/Table | FR-STORY-002 | List stories with pagination, filter by status/profile |
| New Story CTA | FR-STORY-001 | Create story from media asset + template |
| Status Filter | FR-STORY-002 | Filter by status (draft, storyboarded, ready, archived) |
| Profile Filter | FR-STORY-002 | Filter by content_profile |
| Format Badge | FR-STORY-001 | Display story format (reel/short/tiktok) |
| Progress Indicator | JTBD-S1 | Visual beat completion progress |
| Empty State | AC-STORY-002 | First-run guidance |
| Row Actions | FR-STORY-002 | Open, Duplicate, Archive, Delete |

---

## 5. Screen 2 â€” Creation Wizard Step 1: Source Video Picker (`/studio/stories/new?step=1`)

### 5.1 Content Hierarchy (Desktop â‰¥1024px)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL                                                                           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ WIZARD HEADER (--cy-space-6)                                                        â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ STEPPER: [1 Source] â†’ [2 Template] â†’ [3 Generate]                               â”‚ â”‚
â”‚ â”‚   Active: Step 1 (--cy-accent), Completed: --cy-status-success, Pending: muted â”‚ â”‚
â”‚ â”‚ H1: "Select source video" (--cy-type-h1)                                        â”‚ â”‚
â”‚ â”‚ Body: "Choose a video with declared rights to build your story from."           â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ CONTENT AREA (max-width 800px, centered)                                            â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ SOURCE VIDEO GRID (3-col, --cy-beat-gap)                                        â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [Thumbnail 16:9]                                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Radio input (hidden, label = card)                                      â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Title: "Podcast Ep. 42: AI in Education" (--cy-font-functional, 600)   â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Meta: 42:18 â€¢ MP4 â€¢ Podcast Interview â€¢ Rights: Declared âœ“             â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Candidates: 12 â€¢ Keyframes: 24 â€¢ Updated: 2 days ago                   â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Status Badge: [Ready] (--cy-status-success)                            â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [Thumbnail 16:9] â€” HOVER/FOCUS: border --cy-accent, shadow elevated        â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Title: "Gaming Highlights: Final Boss Fight"                           â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Meta: 18:03 â€¢ URL â€¢ Gaming â€¢ Rights: Declared âœ“                        â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Candidates: 8 â€¢ Keyframes: 15 â€¢ Updated: 5 hours ago                   â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Status Badge: [Processing 58%] (--cy-status-warning, animated)         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [Thumbnail 16:9] â€” DISABLED: opacity 0.5, cursor not-allowed               â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Title: "Unboxing: New Mic Setup"                                       â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Meta: 25:40 â€¢ MP4 â€¢ Entertainment â€¢ Rights: NOT DECLARED âœ—             â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Candidates: 6 â€¢ Keyframes: 12 â€¢ Updated: 1 week ago                    â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Status Badge: [Rights Required] (--cy-status-danger)                   â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Helper: "Declare rights in Library to use this source"                 â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ EMPTY STATE (no eligible sources)                                               â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [Illustration]                                                              â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ H2: "No eligible source videos"                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Body: "Import a video and declare rights in the Library first."            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [Go to Library] (Secondary Button)                                         â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ WIZARD FOOTER (sticky bottom, --cy-space-6)                                         â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ [Cancel] (Ghost)                                    [Next: Select Template]     â”‚ â”‚
â”‚ â”‚                                                     Primary, Disabled until selectâ”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 5.2 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Stepper** | Step Indicator | Active (indigo), Completed (green check), Pending (muted) | `--cy-accent`, `--cy-status-success`, `--cy-text-muted`, `--cy-space-4` | FR-STORY-001 |
| **Source Card** | Radio Card | Default, Hover, Focus, Selected (indigo border 2px), Disabled (rights missing) | `--cy-surface-panel`, `--cy-beat-elevated`, `--cy-radius-panel`, `--cy-accent` (selected) | FR-STORY-001, AC-STORY-010 |
| **Thumbnail** | Image (16:9) | Loaded, Loading (skeleton), Error | `--cy-beat-thumbnail`, `--cy-space-3` | â€” |
| **Rights Badge** | Status Badge | Declared (green), Not Declared (red), Processing (amber) | `--cy-status-success`, `--cy-status-danger`, `--cy-status-warning` | FR-STORY-001, AC-STORY-010 |
| **Candidate Count** | Metadata | â€” | `--cy-font-code`, `--cy-text-secondary` | JTBD-S1 |
| **Next Button** | Primary Button | Default, Hover, Focus, Disabled (no selection) | `--cy-accent`, `--cy-accent-hover`, `--cy-focus-ring`, `--cy-text-muted` (disabled) | FR-STORY-001 |
| **Cancel Button** | Ghost Button | Default, Hover, Focus | `--cy-text-secondary`, `--cy-border-control` | â€” |
| **Empty State** | EmptyState | â€” | `--cy-space-8`, `--cy-text-secondary` | FR-STORY-001 |

### 5.3 Responsive Behavior

| Breakpoint | Grid | Card Details | Navigation |
|------------|------|--------------|------------|
| **Desktop (â‰¥1024px)** | 3-col (min 280px) | Full meta + candidate count | Inline footer |
| **Tablet (768-1023px)** | 2-col (min 320px) | Condensed meta | Inline footer |
| **Mobile (<768px)** | 1-col (full width) | Stacked: thumb â†’ title â†’ meta â†’ rights | Sticky footer |

### 5.4 State Variations

| State | Visual | Content | Action |
|-------|--------|---------|--------|
| **Empty** | Illustration + copy | "No eligible source videos. Import and declare rights first." | [Go to Library] secondary |
| **Loading** | Skeleton cards (3) | Pulse animation | Disable Next |
| **Error** | Toast | "Failed to load sources. [Retry]" | Retry |
| **Single Selection** | Card highlighted indigo border | Radio checked | Enable Next |
| **Rights Blocked** | Card opacity 0.5, red badge | "Rights not declared" | Tooltip: "Declare rights in Library" |

### 5.5 Keyboard Flow

```
Tab 1: Stepper (announce "Step 1 of 3, Select source video") 
â†’ Tab 2: First source card â†’ Arrow keys navigate cards (â†/â†’/â†‘/â†“)
â†’ Space/Enter on card â†’ Select (radio checked)
â†’ Tab 3: Next button (enabled after selection) â†’ Enter â†’ Step 2
â†’ Tab 4: Cancel â†’ Enter â†’ Close wizard (confirm if dirty)
```

### 5.6 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Source Video Grid | FR-STORY-001 | Create story from media asset |
| Rights Badge | AC-STORY-010 | Block undeclared media at story creation |
| Candidate Count | JTBD-S1 | Show available candidates for story |
| Next Button Disabled | FR-STORY-001 | Require selection before proceeding |
| Empty State | FR-STORY-001 | Guide to import + rights declaration |

---

## 6. Screen 3 â€” Creation Wizard Step 2: Template Picker (`/studio/stories/new?step=2`)

### 6.1 Content Hierarchy (Desktop â‰¥1024px)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL                                                                           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ WIZARD HEADER                                                                       â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ STEPPER: [1 Source âœ“] â†’ [2 Template] â†’ [3 Generate]                             â”‚ â”‚
â”‚ â”‚ H1: "Choose story template"                                                     â”‚ â”‚
â”‚ â”‚ Body: "Templates define the narrative structure. Preview beats before choosing." â”‚ â”‚
â”‚ â”‚ Selected Source: "Podcast Ep. 42: AI in Education" (--cy-text-secondary)       â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ CONTENT AREA (2-panel: Template Grid 60% | Preview 40%)                             â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ LEFT PANEL: TEMPLATE GRID (max-width 560px)                                     â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ FILTER TABS: [All] [System] [Workspace] [Podcast] [Educational] [Gaming] [Ent]â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ TEMPLATE CARD: "Three-Act Podcast Interview" (System)                      â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Radio input                                                             â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Badge: [System] (--cy-story-indigo)  Profile: [Podcast Interview]      â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Description: "Hook â†’ Context â†’ Deep Dive â†’ Synthesis â†’ CTA"            â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Structure: 3 Acts â€¢ 8 Beats â€¢ ~60-90s target                           â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ [Preview] (Ghost button)                                                â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ TEMPLATE CARD: "Technical Tutorial Flow" (System)                          â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ ... (similar structure)                                                     â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ TEMPLATE CARD: "My Team's Podcast Template" (Workspace)                    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Badge: [Workspace] (--cy-story-amber)  [Edit] (IconButton)                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ ...                                                                         â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ RIGHT PANEL: TEMPLATE PREVIEW (sticky, 384px wide, --cy-drawer-width)        â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ PREVIEW HEADER: "Three-Act Podcast Interview" (--cy-font-narrative, H3)    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Profile Match: âœ“ Podcast Interview (green check) or âš  Mismatch (amber)     â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ACT 1: HOOK (15s)                                                       â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 1: Cold Open â€” "What if AI could grade your homework?"           â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 2: Guest Intro â€” "Meet Dr. Sarah Chen, Stanford AI Lab"          â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ACT 2: DEEP DIVE (45s)                                                  â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 3: Problem Space â€” "Current grading is biased and slow"          â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 4: Solution â€” "Our model reduces bias by 40%"                    â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 5: Evidence â€” "Study across 500 classrooms"                      â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 6: Limitations â€” "Still needs human oversight"                   â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ACT 3: SYNTHESIS (20s)                                                  â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 7: Takeaway â€” "AI as assistant, not replacement"                 â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚  Beat 8: CTA â€” "Subscribe for more AI education deep dives"            â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ TOTAL: 8 beats â€¢ ~80s â€¢ Characters: [Host] [Guest] [Narrator]          â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [Select Template] (Primary, full-width) â€” enabled when template selected   â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ WIZARD FOOTER                                                                       â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ [â† Back: Source] (Ghost)                              [Next: Configure] (Primary)â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 6.2 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Filter Tabs** | Segmented Control | Active (indigo underline), Hover, Focus | `--cy-accent`, `--cy-border-divider`, `--cy-font-functional` | FR-STORY-001, JTBD-S3 |
| **Template Card** | Radio Card | Default, Hover, Focus, Selected (indigo border), Preview Open | `--cy-surface-panel`, `--cy-beat-elevated`, `--cy-radius-panel`, `--cy-accent` | FR-STORY-001, JTBD-S3 |
| **Template Badge** | Badge | System (indigo), Workspace (amber) | `--cy-story-indigo`, `--cy-story-amber`, `--cy-radius-pill` | FR-STORY-007 |
| **Profile Match** | Icon + Text | Match (green), Mismatch (amber warning) | `--cy-status-success`, `--cy-status-warning` | JTBD-S3 |
| **Preview Panel** | Drawer/Panel | Sticky, Scrollable | `--cy-drawer-width`, `--cy-drawer-elevated`, `--cy-surface-panel` | JTBD-S3 |
| **Beat Preview Item** | Text | Beat title (narrative font), description (functional) | `--cy-font-narrative` (title), `--cy-font-functional` (desc) | JTBD-S3 |
| **Select Template** | Primary Button | Default, Hover, Focus, Disabled (no selection) | `--cy-accent`, `--cy-accent-hover` | FR-STORY-001 |
| **Edit Template** | IconButton | Default, Hover, Focus (workspace templates only) | `--cy-text-secondary`, `--cy-accent` (hover) | FR-STORY-007 |

### 6.3 Responsive Behavior

| Breakpoint | Layout | Preview |
|------------|--------|---------|
| **Desktop (â‰¥1024px)** | 2-panel side-by-side (60/40) | Sticky right panel |
| **Tablet (768-1023px)** | Stacked: Grid full-width â†’ Preview in drawer | Drawer from bottom (--cy-motion-panel) |
| **Mobile (<768px)** | Stacked: Grid â†’ Preview in full-screen modal | Modal (--cy-z-modal) |

### 6.4 State Variations

| State | Visual | Content | Action |
|-------|--------|---------|--------|
| **Empty (no templates)** | Illustration | "No templates available. Create one in Template Library." | [Browse Templates] |
| **Loading** | Skeleton cards | Pulse | Disable selection |
| **Profile Mismatch** | Amber warning banner in preview | "Template profile (Educational) differs from source (Podcast). Beats may need adjustment." | Continue anyway / Go back |
| **Workspace Template** | Amber badge + [Edit] button | Shows workspace ownership | Opens template editor |
| **System Template** | Indigo badge, no edit | Locked, read-only | Select only |

### 6.5 Keyboard Flow

```
Tab 1: Stepper â†’ Tab 2: Filter Tabs (â†/â†’ navigate) â†’ Tab 3: First Template Card
â†’ Arrow keys navigate cards (â†/â†’/â†‘/â†“) â†’ Space/Enter select
â†’ Tab 4: Preview Panel (focus first beat) â†’ â†‘/â†“ navigate beats
â†’ Tab 5: [Select Template] / [Edit Template] â†’ Enter
â†’ Tab 6: Footer [Back] / [Next]
```

### 6.6 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Template Grid | FR-STORY-001, FR-STORY-007 | Show 4 system + workspace templates |
| Filter Tabs | JTBD-S3 | Filter by profile |
| Preview Panel | JTBD-S3 | Show beat structure before selecting |
| Profile Match Indicator | JTBD-S3 | Warn on profile/template mismatch |
| Workspace Template Badge | FR-STORY-007 | Distinguish system vs workspace |
| Select Template | FR-STORY-001 | Confirm template choice |

---

## 7. Screen 4 â€” Creation Wizard Step 3: Generation Input Summary (`/studio/stories/new?step=3`)

### 7.1 Content Hierarchy (Desktop â‰¥1024px)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL                                                                           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ WIZARD HEADER                                                                       â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ STEPPER: [1 Source âœ“] â†’ [2 Template âœ“] â†’ [3 Generate]                           â”‚ â”‚
â”‚ â”‚ H1: "Review & Generate"                                                         â”‚ â”‚
â”‚ â”‚ Body: "Confirm your settings. AI will create a story structure from your clips."â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ CONTENT AREA (2-col: Summary 60% | Config 40%)                                      â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ LEFT: INPUT SUMMARY (read-only, card-based)                                     â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ SOURCE VIDEO                                                                â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [Thumb 16:9] "Podcast Ep. 42: AI in Education"  42:18  Rights: Declared âœ“  â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ TEMPLATE                                                                    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ "Three-Act Podcast Interview"  [System]  3 Acts â€¢ 8 Beats â€¢ Podcast Profileâ”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ FORMAT & DURATION                                                           â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Format: [Reel â–¼]  Target Duration: [90s] (--cy-font-code, numeric input)   â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Preset: [Reel 15-90s] [Short 15-60s] [TikTok 15-180s] â€” updates duration   â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ CONTENT PROFILE                                                             â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [Podcast Interview â–¼] â€” auto-filled from template, editable                â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ AI GENERATION CONTEXT (expandable)                                          â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [Show Details â–¼]                                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   Candidates: Top 8 by score (Candidate-001 through Candidate-008)         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   Transcript: Full transcript (12,847 tokens)                               â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   Characters: 2 workspace library chars + 2 template chars                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   Keyframes: 24 references                                                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   Est. Tokens: ~2,800 input â†’ ~1,200 output  |  Est. Cost: $0.0042        â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ RIGHT: GENERATION CONFIG (editable)                                             â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ PROVIDER & MODEL                                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Provider: [NVIDIA Nemotron â–¼]  Model: [nemotron-3-ultra â–¼]                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [Use workspace default] (checkbox, checked)                                â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ ADVANCED OPTIONS                                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Temperature: [0.7 â–¼] (slider 0-1)                                          â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Max Beats: [12] (number input, template default 8)                         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Evidence Grounding: [Strict â–¼] (Strict / Balanced / Creative)              â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Include Keyframe Refs: [âœ“] (checkbox)                                      â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ COST & LIMITS                                                               â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Estimated cost: $0.0042  |  Workspace daily limit: $5.00 (used $0.12)      â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [âœ“] I understand this will consume AI credits                              â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ WIZARD FOOTER                                                                       â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ [â† Back: Template] (Ghost)                              [Generate Story] (Primary)â”‚ â”‚
â”‚ â”‚                                                                    Loading: [âŸ³]   â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 7.2 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Summary Cards** | Card | Default, Expandable (context) | `--cy-surface-panel`, `--cy-radius-panel`, `--cy-space-4` | FR-STORY-001, JTBD-S4 |
| **Format Select** | Combobox | Default, Open, Focus | `--cy-border-control`, `--cy-accent` | FR-STORY-001 |
| **Duration Input** | Numeric Input | Default, Focus, Invalid (out of range) | `--cy-font-code`, `--cy-border-control`, `--cy-status-danger` (error) | FR-STORY-001 |
| **Preset Chips** | Chip Group | Active (indigo), Inactive | `--cy-story-indigo`, `--cy-story-indigo-subtle` | FR-STORY-001 |
| **Expandable Panel** | Disclosure | Closed, Open (--cy-motion-panel) | `--cy-text-secondary`, `--cy-font-code` | JTBD-S4, D-S4 |
| **Provider Select** | Combobox | Default, Open, Focus | `--cy-border-control` | JTBD-S4 |
| **Temperature Slider** | Slider | Default, Focus, Disabled | `--cy-accent`, `--cy-focus-ring` | JTBD-S4 |
| **Evidence Grounding** | Select | Strict/Balanced/Creative | `--cy-border-control` | JTBD-S4, D-S4 |
| **Cost Display** | Metadata | Warning if >80% limit | `--cy-font-code`, `--cy-status-warning` (near limit) | JTBD-S4 |
| **Generate Button** | Primary Button | Default, Loading (spinner), Disabled (no consent) | `--cy-accent`, `--cy-motion-micro`, `--cy-accent-foreground` | FR-STORY-003, AC-STORY-003 |
| **Consent Checkbox** | Checkbox | Unchecked (blocks Generate), Checked | `--cy-border-control`, `--cy-accent` (checked) | NFR-004 |

### 7.3 Responsive Behavior

| Breakpoint | Layout | Config Panel |
|------------|--------|--------------|
| **Desktop (â‰¥1024px)** | 2-col side-by-side | Sticky right |
| **Tablet (768-1023px)** | Stacked: Summary â†’ Config in drawer | Bottom drawer |
| **Mobile (<768px)** | Stacked: Summary â†’ Config in modal | Full-screen modal |

### 7.4 State Variations

| State | Visual | Content | Action |
|-------|--------|---------|--------|
| **Loading (Generate clicked)** | Button spinner, disabled | "Generating story structureâ€¦" | Cancel via [Ã—] in toast |
| **Success** | Toast (green) | "Story generated! Opening workspaceâ€¦" | Auto-redirect to `/studio/stories/[id]` |
| **Error** | Toast (red) + inline error banner | "Generation failed: {error}. [Retry] [Modify Settings]" | Retry or Back |
| **Validation Error** | Inline field errors (red border, message) | "Duration must be 15-180s" | Focus first error |
| **Cost Limit Exceeded** | Amber warning banner | "Daily limit reached. Upgrade or wait for reset." | Disable Generate |
| **No Consent** | Generate disabled, checkbox highlighted | "Please confirm AI credit usage" | Check to enable |

### 7.5 Keyboard Flow

```
Tab 1: Stepper â†’ Tab 2: Summary cards (Enter expands context) â†’ Tab 3: Format select
â†’ Tab 4: Duration input â†’ Tab 5: Profile select â†’ Tab 6: Provider select
â†’ Tab 7: Temperature slider (â†/â†’ adjust) â†’ Tab 8: Max Beats â†’ Tab 9: Evidence Grounding
â†’ Tab 10: Keyframe checkbox â†’ Tab 11: Consent checkbox â†’ Tab 12: [Generate]
â†’ Enter on Generate â†’ Loading â†’ Success toast â†’ Auto-focus on redirect
```

### 7.6 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Input Summary | JTBD-S4, D-S4 | Show generation context (top-N candidates, transcript, chars) |
| Format/Duration Config | FR-STORY-001 | Configure output format |
| Provider/Model Select | JTBD-S4 | Override workspace defaults |
| Evidence Grounding | D-S4, JTBD-S4 | Control grounding strictness |
| Cost Estimate | JTBD-S4 | Show token/cost preview |
| Consent Checkbox | NFR-004 | Explicit AI credit consent |
| Generate Button | FR-STORY-003, AC-STORY-003 | Trigger async generation job |

---

## 8. Screen 5 â€” Story Workspace (`/studio/stories/[storyId]`) â€” Narrative Canvas

### 8.1 Content Hierarchy (Desktop â‰¥1024px) â€” 3-Panel Layout

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL: Sidebar collapsed (64px) | TOP BAR (56px) â€” Story Title | Format | Status | Export CTA  â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ STORY HEADER (sticky, --cy-space-4)                                                                  â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ H1: "Podcast Ep. 42: AI in Education" (--cy-font-narrative, --cy-type-h1)                     â”‚ â”‚
â”‚ â”‚ Badges: [Reel] [Podcast Interview] [Storyboarded] (amber border) [v3]                          â”‚ â”‚
â”‚ â”‚ Actions: [Duplicate] [Export to Clip Studio] (Primary, --cy-story-amber)                       â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ MAIN CANVAS AREA (3-panel: BEAT CANVAS 60% | CHARS DRAWER 20% | GEN/EXPORT DRAWER 20%)            â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚                                          â”‚                      â”‚                                â”‚ â”‚
â”‚ â”‚     BEAT CANVAS (horizontal scroll)      â”‚   CHARACTERS DRAWER  â”‚   GENERATION / EXPORT DRAWER   â”‚ â”‚
â”‚ â”‚     (flex: 1, min-width: 0)              â”‚   (384px, sticky)    â”‚   (384px, sticky)              â”‚ â”‚
â”‚ â”‚                                          â”‚                      â”‚                                â”‚ â”‚
â”‚ â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚ â”‚
â”‚ â”‚  â”‚ ACT 1: HOOK                        â”‚  â”‚  â”‚ CHARACTERS     â”‚  â”‚  â”‚ GENERATION               â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”Œâ”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”            â”‚  â”‚  â”‚ [+ Add Char]   â”‚  â”‚  â”‚ Stage: Validate (80%)    â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚ B1  â”‚ â”‚ B2  â”‚ â”‚ B3  â”‚  â† scroll  â”‚  â”‚  â”‚                â”‚  â”‚  â”‚ â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–‘â–‘ 80%   â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚â–¼Hookâ”‚ â”‚â–¼Int â”‚ â”‚â–¼Con â”‚            â”‚  â”‚  â”‚ [P] Alex Chen  â”‚  â”‚  â”‚ Tokens: 2,847 / 128K     â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚[C1] â”‚ â”‚[C2] â”‚ â”‚[C3] â”‚            â”‚  â”‚  â”‚   Protagonist  â”‚  â”‚  â”‚ Cost: $0.0042            â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â””â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”˜            â”‚  â”‚  â”‚ [S] Dr. Sarah  â”‚  â”‚  â”‚ [Regenerate Beat 3]      â”‚  â”‚ â”‚
â”‚ â”‚  â”‚                                    â”‚  â”‚  â”‚   Expert       â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ ACT 2: DEEP DIVE                   â”‚  â”‚  â”‚ [N] Narrator   â”‚  â”‚  â”‚ EXPORT                   â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”Œâ”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”    â”‚  â”‚  â”‚   System       â”‚  â”‚  â”‚ âœ“ Schema Valid (v1.2)    â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚ B4  â”‚ â”‚ B5  â”‚ â”‚ B6  â”‚ â”‚ B7  â”‚    â”‚  â”‚  â”‚                â”‚  â”‚  â”‚ âœ“ Beats Linked (8/8)     â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚â–¼Probâ”‚ â”‚â–¼Sol â”‚ â”‚â–¼Evi â”‚ â”‚â–¼Lim â”‚    â”‚  â”‚  â”‚ STORY CHARS    â”‚  â”‚  â”‚ âœ“ Duration OK (87s/90s)  â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚[C4] â”‚ â”‚[C5] â”‚ â”‚[C6] â”‚ â”‚[C7] â”‚    â”‚  â”‚  â”‚ [P] Alex Chen  â”‚  â”‚  â”‚ âœ“ Candidates Valid       â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â””â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”˜    â”‚  â”‚  â”‚ [S] Dr. Sarah  â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚                                    â”‚  â”‚  â”‚ [N] Narrator   â”‚  â”‚  â”‚ [Export to Clip Studio]  â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ ACT 3: SYNTHESIS                   â”‚  â”‚  â”‚                â”‚  â”‚  â”‚ (Primary, --cy-story-amber)â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”Œâ”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”                    â”‚  â”‚  â”‚ [Manage Lib]   â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚ B8  â”‚ â”‚ B9  â”‚                    â”‚  â”‚  â”‚ (Ghost)        â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚â–¼Takeâ”‚ â”‚â–¼CTA â”‚                    â”‚  â”‚  â”‚                â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â”‚[C8] â”‚ â”‚[C9] â”‚                    â”‚  â”‚  â”‚                â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ â””â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”˜                    â”‚  â”‚  â”‚                â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚                                    â”‚  â”‚  â”‚                â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â”‚ [+ Add Beat] (drop zone, dashed)   â”‚  â”‚  â”‚                â”‚  â”‚  â”‚                          â”‚  â”‚ â”‚
â”‚ â”‚  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚ â”‚
â”‚ â”‚                                          â”‚                      â”‚                                â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 8.2 Beat Card Detail (Component Specification)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ BEAT CARD (--cy-beat-card radius, --cy-beat-elevated shadow, 280px min-width)       â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ TOP ACCENT BAR (4px): --cy-beat-border-draft (indigo) / storyboarded (amber)   â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ HEADER ROW (--cy-space-3)                                                       â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ Beat Type Badge: [Hook] (--cy-radius-pill, --cy-font-functional, small)    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Beat Title: "Cold Open: What if AI graded homework?" (--cy-font-narrative) â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Drag Handle: â‹®â‹® (IconButton, --cy-text-muted, --cy-focus-ring)             â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ CANDIDATE THUMBNAIL (left, 96x54, --cy-beat-thumbnail radius)                  â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [16:9 Thumbnail]  Duration: 18s  Score: 92  Candidate-003                  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Hover: [Preview] [Swap Candidate] (overlay)                                â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ TRANSCRIPT EXCERPT (right, flex: 1, --cy-font-code, --cy-text-secondary)      â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ "So today we're going to talk about something that affects every student..."â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [View Full Transcript] (Ghost, --cy-text-secondary)                        â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ FOOTER ROW (--cy-space-3)                                                       â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ Character Chip: [P] Alex Chen (--cy-char-protagonist border, --cy-radius-pill)â”‚ â”‚
â”‚ â”‚ â”‚ Duration: [15s] (--cy-font-code, numeric input, --cy-space-1)              â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Emotional Arc: [Rising â–¼] (Select, --cy-font-functional)                   â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Actions: [Edit] [Regenerate] [Delete] (IconButtons, --cy-text-muted)       â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ DROP ZONE (between cards, dashed border, --cy-story-indigo-subtle bg)         â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [+] Add Beat Here                                                           â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
```

### 8.3 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Beat Canvas** | Horizontal Scroll Container | Scroll, Snap-to-beat (CSS scroll-snap) | `--cy-beat-gap`, `--cy-canvas-padding`, `--cy-space-6` (act gap) | JTBD-S5, FR-STORY-005 |
| **Act Divider** | Sticky Label | Sticky during scroll | `--cy-font-narrative`, `--cy-type-h3`, `--cy-story-indigo` | JTBD-S1 |
| **Beat Card** | Card | Default, Hover, Focus, Dragging (ghost), Selected, Drop-target | `--cy-beat-card`, `--cy-beat-elevated`, `--cy-accent` (drag), `--cy-story-indigo-subtle` (drop) | JTBD-S5, AC-STORY-005 |
| **Beat Accent Bar** | Top Border | Draft (indigo), Storyboarded (amber), Ready (green) | `--cy-beat-border-draft`, `--cy-beat-border-storyboarded`, `--cy-beat-border-ready` | JTBD-S1, JTBD-S7 |
| **Beat Type Badge** | Badge | Hook/Setup/Conflict/Climax/Resolution/CTA | `--cy-radius-pill`, `--cy-font-functional`, `--cy-type-small` | JTBD-S1 |
| **Drag Handle** | IconButton | Default, Focus, Grabbing | `--cy-text-muted`, `--cy-focus-ring`, `--cy-accent` (active) | JTBD-S5, D-S5 |
| **Candidate Thumbnail** | Image + Overlay | Default, Hover (overlay actions), Loading, Error | `--cy-beat-thumbnail`, `--cy-space-2` | JTBD-S1 |
| **Transcript Excerpt** | Text (clamped 3 lines) | Default, Expanded (modal) | `--cy-font-code`, `--cy-text-secondary`, `--cy-type-small` | JTBD-S1, D-S4 |
| **Character Chip** | Chip | Default, Focus, Selected | `--cy-char-protagonist`, `--cy-char-antagonist`, `--cy-char-narrator`, `--cy-char-supporting`, `--cy-radius-pill` | JTBD-S2 |
| **Duration Input** | Numeric Input | Default, Focus, Invalid | `--cy-font-code`, `--cy-border-control`, `--cy-status-danger` | JTBD-S1 |
| **Emotional Arc Select** | Select | Default, Open | `--cy-border-control` | JTBD-S1 |
| **Beat Actions** | IconButton Group | Default, Hover, Focus | `--cy-text-muted`, `--cy-accent` (hover) | JTBD-S5 |
| **Drop Zone** | Drop Target | Default, Drag-over (indigo bg) | `--cy-story-indigo-subtle`, `--cy-border-control` (dashed) | JTBD-S5 |
| **Add Beat Button** | Ghost Button | Default, Hover, Focus | `--cy-text-secondary`, `--cy-border-control` (dashed) | JTBD-S5 |
| **Characters Drawer** | Drawer Panel | Open, Closed, Loading | `--cy-drawer-width`, `--cy-drawer-elevated`, `--cy-drawer-slide` | JTBD-S2 |
| **Generation Panel** | Drawer Panel | Open, Closed, Progress stages | `--cy-drawer-width`, `--cy-drawer-elevated` | JTBD-S4 |
| **Export Panel** | Drawer Panel | Open, Closed, Validation states | `--cy-drawer-width`, `--cy-drawer-elevated` | JTBD-S6, AC-STORY-008 |
| **Export Button** | Primary Button | Default, Loading, Disabled (validation fail) | `--cy-story-amber`, `--cy-story-amber-subtle` | JTBD-S6, AC-STORY-008 |

### 8.4 Responsive Behavior

| Breakpoint | Layout | Drawers | Beat Reorder |
|------------|--------|---------|--------------|
| **Desktop (â‰¥1024px)** | 3-panel fixed | Always visible (sticky) | Drag-drop (mouse) + Keyboard (Space+arrows) |
| **Tablet (768-1023px)** | 1-panel canvas + 2 drawers (bottom sheets) | Swipe up / tab bar | Keyboard only (â†‘/â†“), touch targets 48px |
| **Mobile (<768px)** | Tabbed: [Canvas] [Beats] [Chars] [Gen] [Export] | Full-screen modals | Keyboard only (â†‘/â†“), FAB for primary action |

**Tablet Drawer Behavior:** Drawers slide from bottom (60% height max), swipe down to dismiss, backdrop blur 4px.

**Mobile Tab Bar:** Fixed bottom, 5 tabs, active highlighted amber, labels + icons.

### 8.5 State Variations

| State | Canvas | Characters Drawer | Generation Drawer | Export Drawer |
|-------|--------|-------------------|-------------------|---------------|
| **Empty (no beats)** | Centered: "No beats yet. Generate or add manually." | "No characters. Add from library or create new." | "Not generated. Click Generate in wizard." | "Generate story first" |
| **Loading (initial)** | Skeleton beat cards (3 per act) | Skeleton char cards | Progress stepper (loadâ†’generateâ†’validateâ†’persist) | Disabled |
| **Generation Running** | Beat cards pulse amber as created | Updates with generated chars | Live progress (SSE), tokens, cost | Disabled |
| **Generation Failed** | Existing beats remain | Error toast | Red stage, error message, [Regenerate] [Modify Settings] | Disabled |
| **Validation Error (Export)** | Beat with error: red accent bar | â€” | â€” | Inline error mapping to beat/candidate |
| **Dirty (unsaved)** | Header: "Unsaved changes" (amber) | â€” | â€” | Export disabled until save |

### 8.6 Keyboard Flow (Desktop)

```
Tab 1: Story Header [Export] â†’ Tab 2: First Beat Card (focus drag handle)
â†/â†’: Navigate between beat cards (horizontal)
â†‘/â†“: Navigate between acts (vertical)
Space on drag handle: Pick up beat â†’ â†/â†’ move â†’ Space drop
Enter on beat card: Open beat detail modal (edit title, duration, dialogue, candidate)
Tab 3: Characters Drawer [Add Char] â†’ Tab 4: First Character Card
Tab 5: Generation Drawer [Regenerate Beat 3] â†’ Tab 6: Export Drawer [Export]
Escape: Close any open modal/drawer, return focus to trigger
```

**Tablet/Mobile:** Tab bar navigation (â†/â†’ switches tabs), within tab: â†‘/â†“ navigates beats, Enter opens beat detail.

### 8.7 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Beat Canvas | JTBD-S1, JTBD-S5 | Horizontal timeline, drag-drop reorder |
| Beat Card | JTBD-S1, AC-STORY-004 | Beat with candidate link, transcript, character |
| Act Dividers | JTBD-S1 | Three-act structure |
| Character Chips | JTBD-S2 | Character assignment per beat |
| Characters Drawer | JTBD-S2, FR-STORY-006 | Story-scoped character management |
| Generation Drawer | JTBD-S4, FR-STORY-003 | Progress, regenerate per-beat |
| Export Drawer | JTBD-S6, AC-STORY-008 | Validation, Clip Studio handoff |
| Export Button | JTBD-S6, AC-STORY-008 | Primary CTA |
| Add Beat Drop Zone | JTBD-S5 | Insert beats anywhere |
| Beat Regenerate | JTBD-S4 | Per-beat regeneration |
| Unsaved Indicator | FR-STORY-005 | Autosave status |

---

## 9. Screen 6 â€” Character Library (`/studio/library/chars`)

### 9.1 Content Hierarchy (Desktop â‰¥1024px)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL                                                                           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ PAGE HEADER                                                                         â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ H1: "Character Library" (--cy-type-h1, --cy-font-functional)                   â”‚ â”‚
â”‚ â”‚ Subtitle: "Reusable characters across all stories in this workspace"           â”‚ â”‚
â”‚ â”‚ [+ New Character] (Primary, --cy-accent)                                       â”‚ â”‚
â”‚ â”‚ Filter: [Search...] [Role â–¼] [Story â–¼] [Archive â–¼]                             â”‚ â”‚
â”‚ â”‚ View Toggle: [Grid] [List]                                                     â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ CONTENT AREA                                                                        â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ GRID MODE (default, 4-col, --cy-beat-gap)                                       â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ CHARACTER CARD (280px min-width)                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ AVATAR (80px circle, --cy-beat-elevated)                               â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚   [Image or Initials]                                                  â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ROLE BADGE (top-right): [P] Protagonist (amber border)                 â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ NAME: "Alex Chen" (--cy-font-narrative, --cy-type-h3)                  â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ROLE: "Protagonist / Host" (--cy-font-functional, --cy-text-secondary) â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ TRAIT CHIPS (--cy-radius-pill, --cy-font-functional, --cy-type-small)  â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ [Technical] [Curious] [Authoritative] [Warm]                          â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ USAGE: "Used in 3 stories" (--cy-font-code, --cy-text-muted)          â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ACTIONS: [Edit] [Add to Story] [Archive] (IconButtons)                 â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ CHARACTER CARD: "Dr. Sarah Chen"  [S] Expert  [Academic] [Precise]         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ ...                                                                         â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ CHARACTER CARD: "Narrator"  [N] System  [Neutral] [Clear]                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ ...                                                                         â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ EMPTY STATE                                                                     â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [Illustration]                                                              â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ H2: "No characters yet"                                                     â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Body: "Create characters to reuse across stories. Define traits, voice,   â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ and visual references for consistent AI generation."                       â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [+ New Character] (Primary)                                                â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 9.2 Character Modal â€” Create/Edit Character

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ MODAL (--cy-z-modal, 560px wide, --cy-radius-overlay, --cy-drawer-elevated)        â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ HEADER: "New Character" / "Edit Character"          [Ã—] Close                   â”‚ â”‚
â”‚ â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚
â”‚ â”‚ TABS: [Basics] [Traits] [References]                                           â”‚ â”‚
â”‚ â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚
â”‚ â”‚ BASICS TAB                                                                      â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ Avatar Upload: [Dropzone 120px]  [Remove]                                   â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Name: [Alex Chen *] (TextField, required)                                   â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Role: [Protagonist â–¼] (Select: Protagonist, Antagonist, Narrator, Expert,  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   Sidekick, Custom)                                                         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Custom Role: [____________] (shown if Custom selected)                     â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Story Scope: [Library (all stories)] [Story: "Podcast Ep. 42" â–¼]          â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ TRAITS TAB                                                                      â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ Personality: [Textarea] "Curious, technical but accessible, asks follow-   â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   up questions, warm tone"                                                  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Expertise: [Textarea] "AI/ML research, educational technology, bias in    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   algorithms"                                                               â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Speaking Style: [Textarea] "Measured pace, uses analogies, avoids jargon  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   without explanation"                                                      â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Custom Traits (JSON): [Code Editor --cy-font-code]                         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   { "tone": "conversational", "formality": "medium", "verbosity": "high" } â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ REFERENCES TAB                                                                  â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ Voice Reference: [Dropzone] "Upload 10-30s WAV/MP3 for voice cloning"      â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   [Current: alex-voice-ref.wav] [Play] [Remove]                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Visual Reference: [Dropzone] "Upload reference image for storyboard"       â”‚ â”‚ â”‚
â”‚ â”‚ â”‚   [Current: alex-headshot.jpg] [View] [Remove]                             â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚
â”‚ â”‚ FOOTER: [Cancel] (Ghost)                              [Save Character] (Primary)â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 9.3 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Character Card** | Card | Default, Hover, Focus, Selected (for bulk) | `--cy-surface-panel`, `--cy-beat-elevated`, `--cy-radius-panel` | FR-STORY-006, JTBD-S2 |
| **Avatar** | Image/Initials | Loaded, Uploading, Empty (initials on indigo bg) | `--cy-beat-elevated`, `--cy-radius-overlay` (circle) | JTBD-S2 |
| **Role Badge** | Badge | Protagonist (amber), Antagonist (indigo), Narrator (teal), Expert (gray), Custom (muted) | `--cy-char-protagonist`, `--cy-char-antagonist`, `--cy-char-narrator`, `--cy-char-supporting` | JTBD-S2 |
| **Trait Chips** | Chip Group | Default, Removable (in modal) | `--cy-radius-pill`, `--cy-font-functional`, `--cy-type-small` | JTBD-S2 |
| **Usage Badge** | Metadata | â€” | `--cy-font-code`, `--cy-text-muted` | JTBD-S2 (reuse metric) |
| **Card Actions** | IconButton Group | Default, Hover, Focus | `--cy-text-muted`, `--cy-accent` (hover) | FR-STORY-006 |
| **Modal Tabs** | Tabs | Active (indigo underline), Hover, Focus | `--cy-accent`, `--cy-border-divider` | FR-STORY-006 |
| **Avatar Dropzone** | Dropzone | Default, Drag-over, Uploading, Error | `--cy-border-control` (dashed), `--cy-story-indigo-subtle` (drag-over) | D-S2 |
| **Voice Reference** | Audio Dropzone + Player | Default, Playing, Uploading | `--cy-font-code`, `--cy-accent` (play) | D-S2 |
| **Visual Reference** | Image Dropzone | Default, Drag-over, Loaded | `--cy-border-control` (dashed) | D-S2 |
| **Custom Traits Editor** | Code Editor | Default, Focus, Invalid JSON | `--cy-font-code`, `--cy-status-danger` (error) | JTBD-S2 |
| **Story Scope Select** | Combobox | Library (default), Specific Story | `--cy-border-control` | FR-STORY-006 |

### 9.4 Responsive Behavior

| Breakpoint | Grid | Modal |
|------------|------|-------|
| **Desktop (â‰¥1024px)** | 4-col (min 260px) | Centered 560px |
| **Tablet (768-1023px)** | 2-col (min 300px) | Full-width, max 560px |
| **Mobile (<768px)** | 1-col (full width) | Full-screen bottom sheet |

### 9.5 State Variations

| State | Grid | Modal |
|-------|------|-------|
| **Empty** | Illustration + CTA | â€” |
| **Loading** | Skeleton cards (4) | â€” |
| **Search/Filter Active** | Results count badge | â€” |
| **No Results** | "No characters match. Clear filters or create new." | â€” |
| **Modal Validation Error** | â€” | Inline field errors (red), focus first error |
| **Upload Progress** | â€” | Progress bar on dropzone |
| **Archived Characters** | Separate section, muted | Restore action |

### 9.6 Keyboard Flow

```
Tab 1: [+ New Character] â†’ Tab 2: Search â†’ Tab 3: Role Filter â†’ Tab 4: Story Filter
â†’ Tab 5: View Toggle â†’ Tab 6: First Character Card
â†/â†’/â†‘/â†“: Navigate cards
Enter on card: Open character detail (or [Edit] action)
Tab 7: Card [Edit] â†’ Tab 8: Card [Add to Story] â†’ Tab 9: Card [Archive]
Modal: Tab 1: Name â†’ Tab 2: Role â†’ Tab 3: Story Scope â†’ Tab 4: Traits tab
â†’ Tab 5: Personality â†’ Tab 6: Expertise â†’ Tab 7: Speaking Style â†’ Tab 8: Custom JSON
â†’ Tab 9: References tab â†’ Tab 10: Voice Upload â†’ Tab 11: Visual Upload
â†’ Tab 12: [Cancel] / [Save]
```

### 9.7 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Character Grid | FR-STORY-006, JTBD-S2 | Cross-story character library |
| Role Badge | JTBD-S2 | Visual role distinction |
| Trait Chips | JTBD-S2 | Structured traits display |
| Usage Count | JTBD-S2, Success Measure | Character reuse rate |
| Create/Edit Modal | FR-STORY-006 | Character CRUD |
| Traits Tab | JTBD-S2 | Personality, expertise, speaking style |
| References Tab | D-S2 | Voice + visual references |
| Story Scope | FR-STORY-006 | Library vs story-scoped |
| Add to Story | FR-STORY-006 | Link library char to story |
| Archive | FR-STORY-006 | Soft delete |

---

## 10. Screen 7 â€” Template Browser (`/studio/library/templates`)

### 10.1 Content Hierarchy (Desktop â‰¥1024px)

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ APP SHELL                                                                           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚ PAGE HEADER                                                                         â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ H1: "Template Browser" (--cy-type-h1)                                          â”‚ â”‚
â”‚ â”‚ Subtitle: "System templates (locked) and workspace templates (editable)"       â”‚ â”‚
â”‚ â”‚ [+ New Template] (Primary, --cy-accent)                                        â”‚ â”‚
â”‚ â”‚ Filter Tabs: [All] [System] [Workspace] [Podcast] [Educational] [Gaming] [Ent] â”‚ â”‚
â”‚ â”‚ View: [Grid] [List]                                                            â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â”‚ CONTENT AREA                                                                        â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ GRID MODE (3-col, --cy-beat-gap)                                               â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ TEMPLATE CARD (System) â€” "Three-Act Podcast Interview"                     â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ BADGE ROW: [System] (indigo)  [Podcast Interview] (profile)  [v1.0]    â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ PREVIEW: Horizontal beat strip (mini)                                   â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ [Hook] [Intro] [Deep Dive] [Evidence] [Limits] [Takeaway] [CTA]        â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ 7 beats  â€¢  ~75s  â€¢  3 acts                                            â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ DESCRIPTION: "Classic podcast structure: hook â†’ context â†’ deep dive    â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ â†’ synthesis â†’ CTA. Best for interview-format content."                 â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ USAGE: "Used in 12 stories"  Last used: 2 days ago                     â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ACTIONS: [Use Template] (Primary)  [Preview] (Ghost)  [â€¢â€¢â€¢ Menu]       â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚   Menu: Duplicate, View JSON, (no Edit/Delete for System)              â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ TEMPLATE CARD (Workspace) â€” "Team's Technical Tutorial"                    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ BADGE ROW: [Workspace] (amber)  [Educational Technical]  [v2.1]        â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ PREVIEW: [Problem] [Setup] [Demo] [Result] [Next Steps]                â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ 5 beats  â€¢  ~60s  â€¢  3 acts                                            â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ DESCRIPTION: "Internal tutorial template with code continuity checks." â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ USAGE: "Used in 8 stories"  Last used: 5 hours ago                     â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ACTIONS: [Use Template] (Primary)  [Edit] (Ghost)  [â€¢â€¢â€¢ Menu]          â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚   Menu: Duplicate, View JSON, Edit, Delete, Set as Default             â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚                                                                                 â”‚ â”‚
â”‚ â”‚ EMPTY STATE (no workspace templates)                                           â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ [Illustration]                                                              â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ H2: "No workspace templates yet"                                           â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Body: "Create custom templates for your team's recurring formats."         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [+ New Template] (Primary)                                                 â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 10.2 Create Template Flow â€” Modal Wizard

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ MODAL (--cy-z-modal, 640px wide, 3-step wizard)                                    â”‚
â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚ â”‚ STEPPER: [1 Basics] â†’ [2 Structure] â†’ [3 Review]                               â”‚ â”‚
â”‚ â”‚ HEADER: "New Workspace Template"                    [Ã—] Close                   â”‚ â”‚
â”‚ â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚
â”‚ â”‚ STEP 1: BASICS                                                                  â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ Name: [____________________*] (required)                                    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Description: [Textarea] "Brief description for template picker..."         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Content Profile: [Podcast Interview â–¼] (required, matches wizard)          â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Format Hint: [Reel â–¼] (optional, suggests default format)                  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ Target Duration: [90] seconds (number, 15-180)                             â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ [Next: Structure] (Primary, disabled until required fields valid)              â”‚ â”‚
â”‚ â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚
â”‚ â”‚ STEP 2: STRUCTURE (Beat Builder)                                               â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ ACT 1: HOOK                                                                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ [+ Add Beat] â†’ Beat Type: [Hook â–¼]  Title: [__________]  Est. Duration: [15s] â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Description: [________________________________________________________]  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ Suggested Character: [Protagonist â–¼]  Emotional Arc: [Rising â–¼]        â”‚ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ [Remove Beat]                                                            â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ [+ Add Beat] â†’ Beat Type: [Setup â–¼]  Title: [__________]  Est. Duration: [20s] â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â”‚ ...                                                                     â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚ â”‚
â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ [+ Add Act] (Ghost) â€” adds Act 2, Act 3 (max 3)                          â”‚ â”‚ â”‚
â”‚ â”‚ â”‚                                                                         â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ PRESET BUTTONS: [Load from System Template â–¼]  [Import JSON]            â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ [Back] (Ghost)                              [Next: Review] (Primary)           â”‚ â”‚
â”‚ â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤ â”‚
â”‚ â”‚ STEP 3: REVIEW                                                                  â”‚ â”‚
â”‚ â”‚ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚ â”‚
â”‚ â”‚ â”‚ SUMMARY: "Team's Technical Tutorial"  Educational Technical  5 beats  ~60s  â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ STRUCTURE PREVIEW: (read-only beat list)                                    â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ CHARACTERS: [Protagonist] [Expert] [Narrator] (from beats)                 â”‚ â”‚ â”‚
â”‚ â”‚ â”‚ JSON OUTPUT: [View/Expand] (--cy-font-code, syntax highlighted)            â”‚ â”‚ â”‚
â”‚ â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚ â”‚
â”‚ â”‚ [Back] (Ghost)                              [Create Template] (Primary)        â”‚ â”‚
â”‚ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### 10.3 Component Specifications

| Element | Type | States | Tokens | Requirement Ref |
|---------|------|--------|--------|-----------------|
| **Template Card** | Card | Default, Hover, Focus, System (locked), Workspace (editable) | `--cy-surface-panel`, `--cy-beat-elevated`, `--cy-radius-panel` | FR-STORY-007, JTBD-S3 |
| **Template Badge** | Badge | System (indigo), Workspace (amber) | `--cy-story-indigo`, `--cy-story-amber`, `--cy-radius-pill` | FR-STORY-007, D-S3 |
| **Profile Badge** | Badge | Podcast/Educational/Gaming/Entertainment | `--cy-font-functional`, `--cy-radius-pill`, `--cy-text-secondary` | JTBD-S3 |
| **Beat Strip Preview** | Mini Timeline | Horizontal, 7 max visible | `--cy-font-functional`, `--cy-type-micro`, `--cy-space-1` | JTBD-S3 |
| **Usage Stats** | Metadata | Count + relative time | `--cy-font-code`, `--cy-text-muted` | JTBD-S3, Success Measure |
| **Card Actions** | Button Group | Use (Primary), Preview (Ghost), Menu (Icon) | `--cy-accent`, `--cy-text-secondary` | FR-STORY-007 |
| **Menu Actions** | Dropdown | Use, Preview, Duplicate, View JSON, Edit (workspace), Delete (workspace) | `--cy-z-dropdown`, `--cy-surface-raised` | FR-STORY-007, D-S3 |
| **Wizard Stepper** | Step Indicator | Active, Completed, Pending | `--cy-accent`, `--cy-status-success`, `--cy-text-muted` | FR-STORY-007 |
| **Beat Builder Row** | Form Row | Add/Remove, Reorder (drag handle) | `--cy-space-3`, `--cy-border-control` | FR-STORY-007 |
| **Beat Type Select** | Select | Hook/Setup/Conflict/Climax/Resolution/CTA/Custom | `--cy-border-control` | JTBD-S1, JTBD-S3 |
| **Character Suggest** | Select | From library + story chars | `--cy-border-control` | JTBD-S2, JTBD-S3 |
| **Preset Buttons** | Button Group | Load System, Import JSON | `--cy-text-secondary`, `--cy-accent` | FR-STORY-007 |
| **JSON Preview** | Code Block | Expandable, syntax highlighted | `--cy-font-code`, `--cy-surface-panel` | FR-STORY-007, D-S7 |

### 10.4 Responsive Behavior

| Breakpoint | Grid | Wizard Modal |
|------------|------|--------------|
| **Desktop (â‰¥1024px)** | 3-col (min 300px) | 640px centered |
| **Tablet (768-1023px)** | 2-col (min 320px) | Full-width, max 640px |
| **Mobile (<768px)** | 1-col (full width) | Full-screen bottom sheet (steps as tabs) |

### 10.5 State Variations

| State | Grid | Wizard |
|-------|------|--------|
| **Empty (no workspace templates)** | Illustration + CTA | â€” |
| **Loading** | Skeleton cards (3) | â€” |
| **System Templates Only** | System cards visible, workspace section empty | â€” |
| **Wizard Validation Error** | â€” | Inline field errors, focus first |
| **Duplicate Name** | â€” | Inline error on Name field |
| **Import JSON Invalid** | â€” | Toast error, JSON parse error details |
| **Created Success** | Toast success, new card appears (highlight pulse) | Close modal, focus new card |

### 10.6 Keyboard Flow

```
Grid: Tab 1: [+ New Template] â†’ Tab 2: Filter Tabs â†’ Tab 3: View Toggle
â†’ Tab 4: First Template Card â†’ â†/â†’/â†‘/â†“ navigate
â†’ Enter on [Use Template] â†’ Opens story wizard with template pre-selected
â†’ Enter on [Edit] (workspace) â†’ Opens wizard Step 2 pre-filled
â†’ Enter on [Preview] â†’ Opens preview drawer (same as wizard Step 2)

Wizard: Tab 1: Name â†’ Tab 2: Description â†’ Tab 3: Profile â†’ Tab 4: Format â†’ Tab 5: Duration
â†’ Tab 6: [Next] â†’ Step 2: Tab 7: Act 1 Beat 1 fields â†’ Tab 8: [+ Add Beat] â†’ ...
â†’ Tab N: [+ Add Act] â†’ Tab N+1: Preset Buttons â†’ Tab N+2: [Back]/[Next]
â†’ Step 3: Tab: JSON Preview (expand) â†’ Tab: [Back]/[Create Template]
```

### 10.7 Requirement Traceability

| Wireframe Element | Requirement ID | Description |
|-------------------|----------------|-------------|
| Template Grid | FR-STORY-007, AC-STORY-007 | Show 4 system + workspace templates |
| System/Workspace Badges | D-S3 | Distinguish locked vs editable |
| Filter Tabs | JTBD-S3 | Filter by profile |
| Beat Strip Preview | JTBD-S3 | Visual structure at a glance |
| Usage Stats | Success Measure | Template adoption rate |
| Create Template Wizard | FR-STORY-007 | Workspace template creation |
| Beat Builder | FR-STORY-007 | Define acts/beats/characters |
| Preset: Load System | FR-STORY-007 | Start from system template |
| JSON Export/Import | D-S7 | Portable template format |
| Version Badge | D-S3 | Template versioning |

---

## 11. Cross-Screen State Summary

| State | Story List | Wizard S1 | Wizard S2 | Wizard S3 | Workspace | Char Library | Template Browser |
|-------|------------|-----------|-----------|-----------|-----------|--------------|------------------|
| **Empty** | âœ“ | âœ“ | âœ“ | âœ“ | âœ“ | âœ“ | âœ“ |
| **Loading** | âœ“ | âœ“ | âœ“ | âœ“ | âœ“ | âœ“ | âœ“ |
| **Error** | Toast | Toast | Toast | Toast + Inline | Toast + Inline | Toast | Toast |
| **Partial Failure** | âœ“ | â€” | â€” | â€” | âœ“ (gen failed) | â€” | â€” |
| **Disabled** | CTA (no rights) | Next (no select) | Select (none) | Generate (no consent) | Export (invalid) | â€” | â€” |
| **Success** | â€” | â€” | â€” | Toast + Redirect | Autosave indicator | Toast + Highlight | Toast + Highlight |
| **Dirty/Unsaved** | â€” | â€” | â€” | â€” | Header badge | â€” | â€” |

---

## 12. Accessibility Checklist (Per NFR-010, D-018)

| Requirement | Implementation Across Screens |
|-------------|------------------------------|
| **Keyboard Navigation** | All interactive elements reachable; focus order logical; drag-drop has keyboard alternative (â†‘/â†“) |
| **Focus Visible** | `--cy-focus-ring` 2px on all focusable elements; never hidden by sticky headers |
| **ARIA Roles** | Beat cards: `listitem`; Drawers: `role="dialog" aria-modal="true"`; Tabs: `tablist`/`tab`/`tabpanel`; Progress: `progressbar` |
| **Live Regions** | Generation progress: `aria-live="polite"`; Validation errors: `aria-live="assertive"`; Toast: `aria-live="polite"` |
| **Color Contrast** | Status pills 4.5:1; Trait badges 3:1; Text primary 15.7:1 on canvas |
| **Reduced Motion** | `--cy-motion-reduced` (0ms) disables beat reorder animation, drawer slide, pulse |
| **Focus Management** | Modal/drawer traps focus; restores to trigger on close; wizard steps manage focus |
| **Touch Targets** | â‰¥44px on tablet/mobile (CTAs, tabs, beat cards, drawer handles) |
| **Labels** | All inputs have `<label>`; icon buttons have `aria-label`; status has text + icon |

---

## 13. Token Mapping Summary (Direction A â†’ Design System)

| Direction A Token | Design System Token | Notes |
|-------------------|---------------------|-------|
| `--cy-story-indigo` | New semantic token | Extends base `--cy-accent` palette |
| `--cy-story-amber` | New semantic token | New accent for creative actions |
| `--cy-font-narrative` | New font stack | `'IBM Plex Serif'` for narrative text |
| `--cy-font-functional` | Maps to `--cy-type-body` | `'IBM Plex Sans'` for UI |
| `--cy-font-code` | Maps to `--cy-type-numeric` | `'JetBrains Mono'` for data |
| `--cy-beat-gap` | Maps to `--cy-space-4` | 16px |
| `--cy-canvas-padding` | Maps to `--cy-space-6` | 24px |
| `--cy-drawer-width` | New layout token | 384px |
| `--cy-beat-card` | Maps to `--cy-radius-overlay` | 12px |
| `--cy-beat-elevated` | New elevation | Softer than base `--cy-elevation-2` |
| `--cy-drawer-elevated` | Maps to `--cy-elevation-3` | 0 8px 24px |
| `--cy-beat-reorder` | Maps to `--cy-motion-panel` | 150ms vs 200ms |
| `--cy-drawer-slide` | Maps to `--cy-motion-panel` | 200ms |
| `--cy-z-drawer` | Maps to `--cy-z-overlay` | 50 vs 1100 (drawers below modals) |

---

## 14. Open Decisions Requiring Human Approval

| Decision ID | Decision | Options | Recommendation | Blocking |
|-------------|----------|---------|----------------|----------|
| **WD-01** | Beat card density on desktop | 280px fixed vs flexible (min 240px) | Flexible with min-width | Layout stability |
| **WD-02** | Character drawer default state | Open vs Closed on workspace load | Open (always visible context) | Screen real estate |
| **WD-03** | Generation drawer auto-open | Auto-open on generation start vs manual | Auto-open (visibility) | User control |
| **WD-04** | Template preview in wizard | Side-by-side (desktop) vs drawer (tablet) vs modal (mobile) | As specified per breakpoint | Implementation effort |
| **WD-05** | Beat reorder on tablet | Keyboard only (â†‘/â†“) vs touch drag-drop (48px targets) | Keyboard primary, touch secondary | D-S5, accessibility |
| **WD-06** | Export validation timing | On-demand (click Export) vs continuous (live) | On-demand with live summary | Performance |
| **WD-07** | Character trait schema | Fixed fields vs freeform JSON | Hybrid: fixed + custom JSON | D-S2, flexibility |
| **WD-08** | Story versioning UI | Not in MVP (per slice spec) | Defer to post-MVP | Scope |

---

## 15. Gate Status

**Current Gate:** Wireframes Complete â†’ **NEEDS APPROVAL**  
**Required Token:** `APPROVE WIREFRAMES STORY-STUDIO v1`  
**Blockers:** Open decisions WD-01 through WD-08 (can be resolved in parallel)  
**Next Phase:** Design System Extensions (`docs/design/06-STORY-STUDIO-DESIGN-SYSTEM.md`) upon approval

---

## 16. File Location & References

**File:** `docs/design/05-STORY-STUDIO-WIREFRAMES.md`  
**References:**
- Requirements: `docs/slices/AI-STORY-STUDIO-FOUNDATION-v1.md` (FR-STORY-001 through FR-STORY-008, AC-STORY-001 through AC-STORY-012, JTBD-S1 through JTBD-S7)
- UX Research: `docs/design/03-STORY-STUDIO-UX-RESEARCH.md` (Personas P1-P5, Journeys, D-S1 through D-S7)
- Visual Direction: `docs/design/04-STORY-STUDIO-VISUAL-DIRECTIONS.md` (Direction A tokens, layout)
- Design System: `docs/design/04-DESIGN-SYSTEM.md` (Base tokens, components, states)
- Responsive Strategy: `docs/design/08-RESPONSIVE-STRATEGY.md` (D-010, D-018, breakpoints)
- Accessibility: `docs/design/07-ACCESSIBILITY.md` (WCAG 2.2 AA, keyboard, live regions)

---

**End of Wireframe Specifications**
