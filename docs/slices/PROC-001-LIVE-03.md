# Slice Specification: PROC-001-LIVE-03 — Frontend Provider Selection UI

**Status:** PROPOSED (awaiting `APPROVE SLICE PROC-001-LIVE-03`)
**Parent Milestone:** PROC-001-LIVE (multi-source provider integration)
**Dependencies:** PROC-001-LIVE-02 (backend adapters + registry), approved design system v1
**Phase Gate:** Gate 7 (Implementation) — requires `APPROVE SLICE PROC-001-LIVE-03`
**QE Gate:** Requires `ACCEPT SLICE PROC-001-LIVE-03` after verification

---

## 1. Objective

Implement a **Provider Selection tab** in the Settings page (`/settings`) that allows users to:
- View all available AI evaluation providers (4 variants from PROC-001-LIVE-02)
- See providers grouped by source (Google AI Studio, OpenAI Direct, Azure OpenAI, Vertex AI)
- View capability details per provider (context window, modalities, languages, cost, rate limits)
- See real-time health status (healthy/degraded/unavailable)
- Select a default provider for clip evaluation
- Persist selection to backend/user preferences

---

## 2. Acceptance Criteria

| AC ID | Requirement | Verification |
|-------|-------------|--------------|
| **AC-01** | New "AI Providers" tab appears in Settings sidebar between "Language" and "Danger Zone" | Visual inspection, Cypress E2E |
| **AC-02** | Tab loads providers from `GET /api/v1/providers/evaluation` and displays all 4 variants grouped by source | Unit test (mock API), Cypress E2E |
| **AC-03** | Each provider card shows: provider name, model ID, source badge, context window, supported modalities, supported languages, cost per 1M tokens (input/output), rate limits, data retention, structured output support, streaming support | Visual inspection, snapshot test |
| **AC-04** | Each provider card shows health status (healthy/degraded/unavailable) fetched from `GET /api/v1/providers/evaluation/health` with 30s auto-refresh | Unit test (mock health), Cypress E2E |
| **AC-05** | User can select one provider as default via radio button; selection persists via `PATCH /api/v1/user/preferences` (new endpoint) | Unit test, Cypress E2E |
| **AC-06** | Selected provider highlighted visually; disabled providers (unhealthy) cannot be selected but remain visible | Visual inspection, Cypress E2E |
| **AC-07** | Loading, error, and empty states implemented per design system (Section 9: EmptyState/Skeleton) | Visual inspection, unit test |
| **AC-08** | Keyboard accessible: Tab navigation, Enter/Space to select, focus visible per `--cy-focus-ring` | Accessibility audit, axe-core |
| **AC-09** | Responsive: stacks cards on mobile (<768px), 2-col on tablet (768-1023px), 3-col on desktop (>=1024px) | Visual QA at 390/768/1024/1440px |
| **AC-10** | Source badges use design tokens: `--cy-accent` for primary source, `--cy-status-success` for healthy, `--cy-status-danger` for unhealthy | Visual QA, token audit |

---

## 3. Design Specification

### 3.1 Information Architecture

Add to existing Settings tabs (in `page.tsx`):
```typescript
const tabs = [
  { id: 'profile', name: 'Profile', icon: User },
  { id: 'notifications', name: 'Notifications', icon: Bell },
  { id: 'security', name: 'Security', icon: Shield },
  { id: 'appearance', name: 'Appearance', icon: Palette },
  { id: 'language', name: 'Language', icon: Globe },
  { id: 'ai-providers', name: 'AI Providers', icon: Brain },  // NEW
  { id: 'danger', name: 'Danger Zone', icon: Trash2 },
];
```

### 3.2 Provider Card Layout (per design system Section 9)

```
┌─────────────────────────────────────────────────────────────┐
│ [Source Badge]  Provider Name              [Health Indicator] │
│ ──────────────────────────────────────────────────────────── │
│ Model: model-id                                               │
│ Context: 128K tokens  |  Modalities: text, image, video       │
│ Languages: en, hi, es, fr, de, ja, ko, zh (+N more)          │
│ Cost: $0.15/1M in  |  $0.60/1M out                           │
│ Rate: 500 RPM  |  200K TPM                                    │
│ Retention: 30 days  |  Zero-retention: Yes                   │
│ [✓] Structured Output  [✓] Streaming                          │
│                                                               │
│ ( ) Set as default  ← Radio button (only one selectable)     │
└─────────────────────────────────────────────────────────────┘
```

### 3.3 Source Grouping

Providers rendered in groups with section headers:
- **Google AI Studio** — `gemini-4-hydrogen`
- **OpenAI Direct** — `gpt-4o-mini`
- **Azure OpenAI** — `azure/gpt-4o-mini`
- **Vertex AI** — `vertex_ai/gemini-4-hydrogen`

### 3.4 Health Status Indicators

| Status | Icon | Color Token | Label |
|--------|------|-------------|-------|
| Healthy | ✓ CheckCircle | `--cy-status-success` | "Healthy" |
| Degraded | ⚠ AlertTriangle | `--cy-status-warning` | "Degraded" |
| Unavailable | ✗ XCircle | `--cy-status-danger` | "Unavailable" |
| Unknown | ? HelpCircle | `--cy-text-muted` | "Unknown" |

### 3.5 Source Badges

| Source | Badge Text | Color Token |
|--------|------------|-------------|
| Google AI Studio | "Google AI Studio" | `--cy-accent` |
| OpenAI Direct | "OpenAI" | `--cy-status-success` |
| Azure OpenAI | "Azure" | `--cy-accent-hover` |
| Vertex AI | "Vertex AI" | `--cy-status-warning` |

---

## 4. Technical Implementation

### 4.1 New Files

| File | Purpose |
|------|---------|
| `frontend/app/(dashboard)/settings/components/AIProvidersTab.tsx` | Main tab component |
| `frontend/app/(dashboard)/settings/components/ProviderCard.tsx` | Individual provider card |
| `frontend/app/(dashboard)/settings/components/ProviderGroup.tsx` | Source group wrapper |
| `frontend/app/(dashboard)/settings/components/HealthIndicator.tsx` | Health status badge |
| `frontend/app/(dashboard)/settings/components/SourceBadge.tsx` | Source identifier badge |
| `frontend/lib/api/providers.ts` | API client for provider endpoints |
| `frontend/lib/hooks/useProviders.ts` | React Query hook for provider data |
| `frontend/lib/hooks/useProviderHealth.ts` | React Query hook for health (30s refresh) |
| `frontend/types/providers.ts` | TypeScript types matching backend API |

### 4.2 Modified Files

| File | Change |
|------|--------|
| `frontend/app/(dashboard)/settings/page.tsx` | Add "AI Providers" tab, import `AIProvidersTab` |
| `frontend/components/ui/icons/index.ts` | Add `Brain` icon (or similar) |

### 4.3 API Contract (Existing Backend)

```typescript
// GET /api/v1/providers/evaluation
interface ProvidersListResponse {
  providers: ProviderCapabilityResponse[];
  default_provider: string | null;
}

interface ProviderCapabilityResponse {
  provider_name: string;
  model_id: string;
  supported_modalities: string[];
  supported_languages: string[];
  max_context_tokens: number;
  supports_structured_output: boolean;
  supports_streaming: boolean;
  cost_per_1m_input_usd: number;
  cost_per_1m_output_usd: number;
  rate_limit_rpm: number;
  rate_limit_tpm: number;
  data_retention: string;
  zero_retention_available: boolean;
}

// GET /api/v1/providers/evaluation/health
interface HealthCheckAllResponse {
  providers: { provider_id: string; healthy: boolean }[];
}

// PATCH /api/v1/user/preferences (NEW - to be implemented)
interface UserPreferencesRequest {
  default_evaluation_provider?: string;
}
interface UserPreferencesResponse {
  default_evaluation_provider: string | null;
}
```

### 4.4 Provider Grouping Logic (Frontend)

```typescript
// Extract source from provider_id
function getSource(providerId: string): SourceGroup {
  if (providerId.startsWith('azure/')) return 'azure';
  if (providerId.startsWith('vertex_ai/')) return 'vertex_ai';
  if (providerId.startsWith('gemini')) return 'google_ai_studio';
  if (providerId.startsWith('gpt')) return 'openai_direct';
  return 'unknown';
}

const SOURCE_ORDER = ['google_ai_studio', 'openai_direct', 'azure', 'vertex_ai'];
const SOURCE_LABELS = {
  google_ai_studio: 'Google AI Studio',
  openai_direct: 'OpenAI',
  azure: 'Azure OpenAI',
  vertex_ai: 'Vertex AI',
};
```

---

## 5. Test Plan

### 5.1 Unit Tests (Vitest + React Testing Library)

| Test | Description |
|------|-------------|
| `AIProvidersTab.test.tsx` | Renders tab, fetches data, shows loading/error/empty states |
| `ProviderCard.test.tsx` | Displays all capability fields, health badge, radio selection |
| `ProviderGroup.test.tsx` | Groups providers by source, renders section header |
| `HealthIndicator.test.tsx` | Shows correct icon/color for each health state |
| `SourceBadge.test.tsx` | Shows correct label/color for each source |
| `useProviders.test.ts` | Fetches and caches provider list |
| `useProviderHealth.test.ts` | Polls health every 30s, updates on change |

### 5.2 Integration Tests (Cypress)

| Test | Description |
|------|-------------|
| `settings-ai-providers.cy.ts` | Full flow: navigate to settings → AI Providers tab → verify 4 providers grouped → select default → persist → refresh → verify selection retained |
| `settings-ai-providers-health.cy.ts` | Mock health endpoint → verify indicators update |
| `settings-ai-providers-a11y.cy.ts` | axe-core scan, keyboard navigation, focus visible |

### 5.3 Visual QA

- Viewports: 390px (mobile), 768px (tablet), 1024px (laptop), 1440px (desktop)
- States: loading, error, empty, 4 providers healthy, 1 degraded, 1 unavailable
- Theme: dark (approved baseline)

---

## 6. Security & Privacy

- No credentials exposed in UI (only provider metadata)
- Health checks are read-only
- Default provider preference stored per-user, not workspace-wide
- API calls use existing auth (session/JWT)

---

## 7. Rollback Plan

- Feature flag: `NEXT_PUBLIC_FEATURE_AI_PROVIDERS_UI` (default: true)
- If issues: disable flag, tab hidden, no backend changes needed
- No database migrations

---

## 8. Definition of Ready

- [ ] Slice spec approved (`APPROVE SLICE PROC-001-LIVE-03`)
- [ ] Backend endpoints verified working (PROC-001-LIVE-02 complete)
- [ ] Design system tokens available for source badges and health indicators
- [ ] Icon (`Brain` or similar) added to `components/ui/icons`

---

## 9. Definition of Done

- [ ] All ACs verified with evidence (test results, screenshots)
- [ ] Unit tests pass (>80% coverage for new components)
- [ ] Cypress E2E tests pass
- [ ] Accessibility audit passes (axe-core, keyboard)
- [ ] Visual QA at 4 viewports matches design
- [ ] No console errors or warnings
- [ ] `ACCEPT SLICE PROC-001-LIVE-03` issued by Product Owner

---

## 10. Next Slices (Post-Approval)

| Slice | Description |
|-------|-------------|
| `PROC-001-LIVE-04` | Backend: `PATCH /api/v1/user/preferences` endpoint for default provider |
| `PROC-001-LIVE-05` | Frontend: Provider selection in Clip Studio (per-job override) |
| `PROC-001-LIVE-06` | Backend: Provider routing logic uses user default as fallback |