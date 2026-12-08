# Slice Specification: PROC-001-LIVE-01 — Provider Registry & Routing Core

**Status:** DRAFT — Requires `APPROVE SLICE PROC-001-LIVE-01` before implementation  
**Parent Milestone:** PROC-001 Live Integration  
**Dependencies:** PROC-001 deterministic infrastructure (ACCEPTED), DEF-ING-003-001 (ACCEPTED)  
**Target:** Backend only (provider adapters, registry, routing, config)

---

## 1. Objective

Implement a multi-provider evaluation registry and routing layer that allows ClipYantra to:
- Register multiple AI providers (Gemini 4 Hydrogen, GPT-4o-mini) with their capabilities
- Route evaluation requests to the user-selected provider
- Validate provider capabilities match the request (multilingual, structured output, video/frames, context window)
- Track usage and cost per provider
- Support future provider additions without code changes to the job worker

---

## 2. Requirement Traceability

| Requirement ID | Source | Description |
|----------------|--------|-------------|
| FR-PROC-001-09 | PROC-001 reconciled | Candidate evaluation via selected AI provider |
| FR-PROC-001-10 | PROC-001 reconciled | Provider routing with capability validation |
| NFR-PROC-001-03 | PROC-001 reconciled | Provider abstraction — swap without worker changes |
| NFR-SEC-004 | Architecture | Credentials never in logs, prompts, job payloads, client responses |
| NFR-PROC-001-05 | New (this slice) | User-selectable provider with UI-exposed capabilities/costs |
| NFR-PROC-001-06 | New (this slice) | Multi-credential configuration (GEMINI + OPENAI) |

---

## 3. Acceptance Criteria (Measurable)

| AC ID | Criterion | Verification Method |
|-------|-----------|---------------------|
| AC-01 | `ProviderRegistry` loads both Gemini and OpenAI adapters from config at startup | Unit test: registry instantiation with both providers configured |
| AC-02 | `GET /api/v1/providers/evaluation` returns both providers with capabilities, costs, limits | Integration test: API endpoint returns expected JSON schema |
| AC-03 | Request routed to Gemini when `provider_id="gemini-4-hydrogen"` specified | Integration test: job worker calls Gemini adapter, persists provider/model in `ModelEvaluation` |
| AC-04 | Request routed to OpenAI when `provider_id="gpt-4o-mini"` specified | Integration test: job worker calls OpenAI adapter, persists provider/model in `ModelEvaluation` |
| AC-05 | Capability validation rejects request if provider lacks required modality (e.g., OpenAI for native video) | Unit test: `ProviderRegistry.validate_capabilities()` raises for unsupported modality |
| AC-06 | Capability validation rejects request if provider lacks required language (e.g., provider without Hindi) | Unit test: `ProviderRegistry.validate_capabilities()` raises for unsupported language |
| AC-07 | Credentials loaded from env (`GEMINI_API_KEY`, `OPENAI_API_KEY`); missing key → clear error | Unit test: adapter init without key raises `ConfigurationError` |
| AC-08 | Usage tracking records provider, model, input/output tokens, latency, cost per evaluation | Integration test: `ModelUsage` table populated with correct fields after evaluation |
| AC-09 | Retry policy applied per-provider (exponential backoff, respect `retry-after` on 429) | Unit test: mock 429 → retry after header honored; max 3 attempts |
| AC-10 | Structured output validated against Pydantic schema; invalid response → retry (max 3) then fail | Unit test: mock invalid JSON → retry → fail with `ValidationError` |
| AC-11 | Default provider used when `provider_id` not specified in job request | Integration test: job without provider_id uses `DEFAULT_EVAL_PROVIDER` config |
| AC-12 | Provider health check endpoint returns status (configured, credentials valid, reachable) | Integration test: `GET /api/v1/providers/evaluation/health` |

---

## 4. Files to Create / Modify

### New Files

| File | Purpose |
|------|---------|
| `backend/app/providers/__init__.py` | Provider package exports |
| `backend/app/providers/base.py` | `EvaluationProvider` ABC / Protocol |
| `backend/app/providers/registry.py` | `ProviderRegistry` — loading, routing, capability validation |
| `backend/app/providers/gemini_multimodal.py` | Gemini 4 Hydrogen adapter (from evaluation report) |
| `backend/app/providers/openai_multimodal.py` | GPT-4o-mini adapter (new, following same pattern) |
| `backend/app/providers/retry_policy.py` | Shared retry logic with per-provider config |
| `backend/app/providers/usage_tracker.py` | `UsageTracker` — record usage to `ModelUsage` table |
| `backend/app/schemas/proc001_evaluation.py` | Extended: add `ProviderCapability`, `ProviderListResponse`, `HealthResponse` |
| `backend/app/api/v1/endpoints/providers.py` | **New** — `GET /providers/evaluation`, `GET /providers/evaluation/health` |

### Modified Files

| File | Change |
|------|--------|
| `backend/app/core/config.py` | Add `GeminiSettings`, `OpenAISettings`, `DEFAULT_EVAL_PROVIDER` |
| `backend/.env.example` | Add `GEMINI_API_KEY`, `GEMINI_MODEL_ID`, `OPENAI_API_KEY`, `OPENAI_MODEL_ID`, `DEFAULT_EVAL_PROVIDER` |
| `backend/app/services/candidate_analysis_job.py` | Stage 2: replace `MockNvidiaAdapter` with `ProviderRegistry.get(provider_id)` |
| `backend/app/services/capability_registry.py` | Add `ProviderCapability` entries for both providers |
| `backend/app/db/models.py` | Verify `ModelEvaluation` has `provider_name`, `model_id` fields (already exist per PROC-001) |
| `backend/app/db/models.py` | Verify `ModelUsage` table exists (add if missing) |

---

## 5. Implementation Details

### 5.1 `EvaluationProvider` Protocol (`base.py`)

```python
from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel

class ProviderCapability(BaseModel):
    provider_name: str
    model_id: str
    supported_modalities: List[str]  # ["text", "image", "video"]
    supported_languages: List[str]   # ISO 639-1 codes
    max_context_tokens: int
    supports_structured_output: bool
    supports_streaming: bool
    cost_per_1m_input_usd: float
    cost_per_1m_output_usd: float
    rate_limit_rpm: int
    rate_limit_tpm: int
    data_retention: str
    zero_retention_available: bool

class EvaluationRequest(BaseModel):
    transcript: str
    keyframes: List[str]  # Paths or URIs (max 5)
    content_profile: str  # podcast|educational|gaming|entertainment|general
    source_video_duration: float
    candidate_id: str

class EvaluationResult(BaseModel):
    candidate_id: str
    scores: dict  # 8 scores 0-1
    clip_boundaries: dict  # {start_time, end_time, rationale}
    overall_rationale: str
    confidence: float
    model_id: str
    input_tokens: int
    output_tokens: int
    latency_ms: int

class EvaluationProvider(ABC):
    @property
    @abstractmethod
    def capability(self) -> ProviderCapability: ...

    @abstractmethod
    async def evaluate(self, request: EvaluationRequest) -> EvaluationResult: ...

    @abstractmethod
    async def health_check(self) -> bool: ...
```

### 5.2 `ProviderRegistry` (`registry.py`)

```python
class ProviderRegistry:
    def __init__(self, settings: Settings):
        self._providers: dict[str, EvaluationProvider] = {}
        self._default_provider_id = settings.DEFAULT_EVAL_PROVIDER
        self._load_providers(settings)

    def _load_providers(self, settings: Settings):
        if settings.GEMINI_API_KEY:
            self._providers["gemini-4-hydrogen"] = GeminiMultimodalProvider(settings.GEMINI_API_KEY)
        if settings.OPENAI_API_KEY:
            self._providers["gpt-4o-mini"] = OpenAIMultimodalProvider(settings.OPENAI_API_KEY)
        # Future: add more providers here

    def get(self, provider_id: Optional[str] = None) -> EvaluationProvider:
        pid = provider_id or self._default_provider_id
        if pid not in self._providers:
            raise ValueError(f"Provider '{pid}' not configured. Available: {list(self._providers.keys())}")
        return self._providers[pid]

    def list_capabilities(self) -> List[ProviderCapability]:
        return [p.capability for p in self._providers.values()]

    def validate_capabilities(self, provider_id: str, request: EvaluationRequest) -> None:
        cap = self.get(provider_id).capability
        # Check language
        if not self._detect_language(request.transcript) in cap.supported_languages:
            raise CapabilityError(f"Language not supported by {provider_id}")
        # Check modality
        if "video" in request.keyframes and "video" not in cap.supported_modalities:
            raise CapabilityError(f"Native video not supported by {provider_id}")
        # Check context window (estimate tokens)
        est_tokens = self._estimate_tokens(request)
        if est_tokens > cap.max_context_tokens:
            raise CapabilityError(f"Request exceeds {provider_id} context window")

    async def health_check_all(self) -> dict[str, bool]:
        return {pid: await p.health_check() for pid, p in self._providers.items()}
```

### 5.3 OpenAI Adapter (`openai_multimodal.py`) — Key Differences from Gemini

| Aspect | Gemini | OpenAI |
|--------|--------|--------|
| **Endpoint** | `generativelanguage.googleapis.com/v1beta/interactions` | `api.openai.com/v1/responses` |
| **Video** | Native (File API) | Frames only (base64/URL) |
| **Structured Output** | `response_format` with schema | `response_format: {type: "json_schema", strict: true}` |
| **SDK** | `google.genai` | `openai` (Responses API) |
| **Auth** | Bearer `GEMINI_API_KEY` | Bearer `OPENAI_API_KEY` |

### 5.4 API Endpoint (`endpoints/providers.py`)

```python
@router.get("/evaluation", response_model=ProviderListResponse)
async def list_evaluation_providers(registry: ProviderRegistry = Depends(get_provider_registry)):
    return ProviderListResponse(providers=registry.list_capabilities())

@router.get("/evaluation/health", response_model=HealthResponse)
async def providers_health(registry: ProviderRegistry = Depends(get_provider_registry)):
    health = await registry.health_check_all()
    return HealthResponse(status=health)
```

---

## 6. Test Cases

### Unit Tests (`tests/providers/`)

| Test File | Cases |
|-----------|-------|
| `test_registry.py` | Load both providers; get by ID; default fallback; missing provider error; capability validation (language, modality, context); health check |
| `test_gemini_multimodal.py` | Successful evaluation; retry on 429; retry on invalid JSON; schema validation failure; language detection; cost estimation |
| `test_openai_multimodal.py` | Same as Gemini + frame-only video handling; strict JSON schema |
| `test_retry_policy.py` | Exponential backoff; respect retry-after; max attempts; non-retryable status codes |
| `test_usage_tracker.py` | Record usage; flush to DB; cost calculation per provider |

### Integration Tests (`tests/integration/`)

| Test File | Cases |
|-----------|-------|
| `test_provider_api.py` | `GET /providers/evaluation` returns both; `GET /health` returns status |
| `test_job_worker_routing.py` | Job with `provider_id=gemini` → Gemini called; `provider_id=openai` → OpenAI called; no provider_id → default used; `ModelEvaluation.provider_name` persisted correctly |
| `test_capability_validation.py` | Hindi transcript + Gemini → pass; Hindi + provider without Hindi → 400; native video request + OpenAI → 400 |

### Live Smoke Test (Manual, Requires Credentials)

| Test | Provider | Input | Expected |
|------|----------|-------|----------|
| Basic evaluation | Gemini | English transcript + 3 frames | Valid scores, boundaries, rationale |
| Basic evaluation | OpenAI | English transcript + 3 frames | Valid scores, boundaries, rationale |
| Hindi transcript | Gemini | Hindi transcript + frames | Valid evaluation |
| Hindi transcript | OpenAI | Hindi transcript + frames | Valid evaluation (or graceful degradation) |
| Rate limit | Both | Rapid 10 requests | 429 handled, retry-after respected |

---

## 7. Dependencies & Prerequisites

| Dependency | Status | Notes |
|------------|--------|-------|
| PROC-001 deterministic infrastructure | ✅ ACCEPTED | Job worker, candidate proposer, DB schema, API routes exist |
| DEF-ING-003-001 | ✅ ACCEPTED | Transcript persistence/auth working |
| `google-genai` SDK | ❌ Not installed | Add to `backend/pyproject.toml` |
| `openai` SDK (v1.50+) | ❌ Not installed | Add to `backend/pyproject.toml` |
| `tenacity` (retry) | ✅ Likely present | Verify in `pyproject.toml` |
| `GEMINI_API_KEY` | ❌ Not provisioned | Human to provide after slice approval |
| `OPENAI_API_KEY` | ❌ Not provisioned | Human to provide after slice approval |

---

## 8. Rollback Plan

If slice implementation introduces regressions:
1. Revert `candidate_analysis_job.py` Stage 2 to `MockNvidiaAdapter`
2. Disable provider registry via feature flag (`ENABLE_MULTI_PROVIDER=false`)
3. `ModelEvaluation.provider_name` remains nullable (already nullable per PROC-001)
4. No DB migration required (existing columns sufficient)

---

## 9. Security & Privacy Checklist

- [ ] Credentials loaded from env only, never logged
- [ ] No credentials in job payloads, prompts, or client responses
- [ ] Request/response bodies not logged at DEBUG level in production
- [ ] Provider health check does not expose credential validity details
- [ ] Usage tracking records only metadata (no transcript/frame content)

---

## 10. Definition of Done

- [ ] All AC-01 through AC-12 verified by automated tests
- [ ] Unit tests pass (pytest, coverage ≥ 80% for new provider code)
- [ ] Integration tests pass (API endpoints, job worker routing)
- [ ] Type-check passes (`mypy` or `pyright` on new files)
- [ ] Lint passes (`ruff` on new files)
- [ ] No regression in existing PROC-001 tests (88 tests)
- [ ] Documentation updated: `docs/04-API-CONTRACTS.md` with provider endpoints
- [ ] Slice marked ready for `ACCEPT SLICE PROC-001-LIVE-01`

---

**Next Gate:** `APPROVE SLICE PROC-001-LIVE-01` to authorize implementation