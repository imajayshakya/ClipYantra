# NVIDIA API Catalog Readiness Assessment
## PROC-001 AI Evaluation Enhancement — Model: `nvidia/nemotron-nano-12b-v2-vl`

**Date:** 2026-12-09  
**Status:** DRAFT — Requires human decisions before implementation  
**Reference:** D-024 (APPROVED / READINESS BLOCKED), D-025 (PENDING VERIFICATION), PROC-001.md §NVIDIA verification

---

## 1. NVIDIA Readiness Status Summary

| Readiness Area | Status | Blocking? | Notes |
|---|---|---|---|
| **Account entitlement & endpoint availability** | 🔴 UNKNOWN | YES | Model page exists; account must be created, entitlements verified, API key generated |
| **Authentication** | ✅ VERIFIED | NO | Bearer token via `NVIDIA_API_KEY` header to `https://integrate.api.nvidia.com/v1` |
| **API compatibility** | ✅ VERIFIED | NO | OpenAI-compatible chat completions (`/v1/chat/completions`), streaming supported (`text/event-stream`), async (202) with polling |
| **Input/output limits** | ✅ VERIFIED | NO | 128K combined tokens, 5 images max, 12-tile layout, English only, video 2 FPS (8-128 frames) |
| **Structured-output support** | ✅ CONFIRMED ABSENT | NO | No `response_format` / JSON schema in official inference reference (checked 2026-12-05) |
| **Pricing** | 🔴 UNKNOWN | YES | Not published on public docs; requires account dashboard access |
| **Rate limits** | 🔴 UNKNOWN | YES | Not published; requires account dashboard access |
| **Data retention / privacy** | ⚠️ PARTIAL | YES | API Trial Terms govern hosted trial; Open Model License governs model weights. Zero-retention option status unknown |
| **Timeout/retry guidance** | 🔴 UNKNOWN | YES | No official SLA or timeout recommendations published |
| **Language support** | ✅ VERIFIED | NO | **English only** — non-English evaluation unsupported |

**Overall:** **NOT READY FOR LIVE CALLS** — 5/10 areas require human verification or account access. Mocked development can proceed; live integration blocked until verification complete.

---

## 2. Confirmed Facts and Unknowns Table

### ✅ Verified Facts (with sources)

| # | Fact | Source |
|---|---|---|
| 1 | Model ID: `nvidia/nemotron-nano-12b-v2-vl`, version `v1.0` | [build.nvidia.com](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |
| 2 | Inference endpoint: `POST https://integrate.api.nvidia.com/v1/chat/completions` | [NVIDIA NIM API Reference](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-nano-12b-v2-vl-infer) |
| 3 | Authentication: Bearer token `Authorization: Bearer NVIDIA_API_KEY` | [NVIDIA NIM API Reference](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-nano-12b-v2-vl-infer) |
| 4 | API shape: OpenAI-compatible chat completions | [OpenAPI spec in NIM reference](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-nano-12b-v2-vl-infer) |
| 5 | Streaming: Supported (`text/event-stream` response) | [NIM reference responses](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-nano-12b-v2-vl-infer) |
| 6 | Async mode: Returns 202 with `NVCF-REQID` + `NVCF-STATUS` headers for polling | [NIM reference 202 response](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-nano-12b-v2-vl-infer) |
| 7 | Max 5 images per request, RGB only, no alpha | [Model page inputs](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |
| 8 | 12-tile layout constraint (512×512 per tile), max 12 tiles total | [Model page inputs](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |
| 9 | Combined input+output: 128K tokens | [Model page I/O](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |
| 10 | Language: **English only** | [Model page](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |
| 11 | Video: 2 FPS, min 8 frames, max 128 frames | [Model page inputs](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |
| 12 | No `response_format` / JSON schema in inference reference | [NIM reference](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-nano-12b-v2-vl-infer) (checked 2026-12-05) |
| 13 | License: NVIDIA Open Model License (commercial use, no NVIDIA ownership of outputs) | [Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) |
| 14 | Trial terms: NVIDIA API Trial Terms of Service govern hosted API | [Trial Terms PDF](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) |
| 15 | Architecture: CRadioV2-H vision encoder + Nemotron-Nano-12B-v2 language (12.6B params) | [Model page architecture](https://build.nvidia.com/nvidia/nemotron-nano-12b-v2-vl) |

### 🔴 Unknowns Requiring Human Verification

| # | Unknown | Required Action |
|---|---|---|
| 1 | **Account entitlement** — Is the model enabled for the ClipYantra organization/account? | Human: Create NVIDIA account, check model access in API Catalog |
| 2 | **Pricing (per 1K tokens)** — Input/output cost for `nemotron-nano-12b-v2-vl` on API Catalog | Human: Check pricing in account dashboard or contact NVIDIA sales |
| 3 | **Rate limits** — RPM, TPM, concurrent requests for this model | Human: Check rate limit headers in account dashboard or first live response |
| 4 | **Zero-retention option** — Is zero-retention available for API Catalog (vs self-hosted NIM)? | Human: Check account settings / API Catalog docs |
| 5 | **Data retention period** — How long are prompts/responses stored in trial vs paid? | Human: Review Trial Terms §Data Handling; confirm with NVIDIA |
| 6 | **Recommended timeouts** — Official latency SLA or p50/p99 guidance | Human: Run benchmarks; no public SLA found |
| 7 | **Regional availability** — Global deployment claimed; confirm latency from India/Asia | Human: Test from target deployment region |
| 8 | **Model versioning policy** — Will `v1.0` remain stable or auto-upgrade? | Human: Check API Catalog versioning docs |

### ⚠️ Assumptions (Not Verified)

| Assumption | Risk if Wrong |
|---|---|
| API Catalog pricing comparable to other NIM models (~$0.10-0.50/1M tokens) | Cost could be 10x higher; budget invalidated |
| Rate limits ≥ 100 RPM / 50K TPM (similar to competitors) | Throughput bottleneck; evaluation job timeouts |
| Zero-retention available on paid tier | PII/compliance risk for user content |
| Trial terms allow commercial evaluation use | Legal blocker for production |
| English-only is hard constraint (not just "optimized") | Non-English content would fail silently or produce garbage |

### 🚫 Explicitly NOT Supported

| Feature | Evidence |
|---|---|
| Native structured output / `response_format` | NIM reference has no such parameter; output is string only |
| Multi-language evaluation | Model page: "Language Supported: English only" |
| Alpha channel / transparency in images | "Alpha Channel: Not supported" |
| Reasoning mode for video inputs | "For video inputs, reasoning is not supported" |

---

## 3. Recommended Provider Strategy

### Recommended: **Hybrid Approach — Mocked Development + Parallel Verification**

| Phase | Action | Owner | Gate |
|---|---|---|---|
| **Phase 1 (Now)** | Implement NVIDIA adapter against **mocked provider**; build JSON extraction/repair; complete deterministic proposer; freeze PROC-001 schemas | Backend engineer | Code complete, tests pass (mocked) |
| **Phase 2 (Parallel)** | Human obtains NVIDIA account, verifies entitlements, pricing, rate limits, data handling | Product/Engineering lead | All 8 unknowns resolved → document in ADR |
| **Phase 3 (Conditional)** | If verified: Live smoke test (1 eval) → update ADR to APPROVED → enable in registry | Backend engineer | Smoke test passes; cost/rate acceptable |
| **Phase 4 (Fallback)** | If blocked: Document rejection; implement alternative provider (Gemini/OpenAI) per D-024 "no automatic fallback" | Architect | ADR updated to REJECTED; new ADR for alternative |

### Why Not Self-Hosted NIM?
- D-024 explicitly selected **NVIDIA API Catalog**, not self-hosted NIM
- Self-hosted requires GPU infra (A100/H100), ops burden, model management
- API Catalog offloads infra; pay-per-use fits evaluation workload
- Existing `NVIDIA_NIM_*` config is for **transcription** (Parakeet), not evaluation

### Why Not Immediate Alternative Provider?
- D-024: "NVIDIA API Catalog only; no self-hosted NIM alias or automatic provider fallback"
- Changing provider requires new ADR + approval gate
- Mocked development unblocks PROC-001 deterministic path

---

## 4. Structured Output Validation Design

Since **native JSON schema enforcement is absent**, implement a **defense-in-depth parsing pipeline**:

### 4.1 Pydantic Response Schema (Strict)

```python
# backend/app/schemas/evaluation.py
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Literal

class RubricScore(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hook: float = Field(..., ge=0.0, le=1.0)
    context: float = Field(..., ge=0.0, le=1.0)
    payoff: float = Field(..., ge=0.0, le=1.0)
    standalone: float = Field(..., ge=0.0, le=1.0)
    visual: float = Field(..., ge=0.0, le=1.0)
    emotional: float = Field(..., ge=0.0, le=1.0)

class ClipBoundaries(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_time: float = Field(..., ge=0)
    end_time: float = Field(..., gt=0)
    rationale: str = Field(..., min_length=10, max_length=500)

class EvaluationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    candidate_id: str
    scores: RubricScore
    clip_boundaries: ClipBoundaries
    overall_rationale: str = Field(..., min_length=20, max_length=1000)
    confidence: float = Field(..., ge=0.0, le=1.0)
    model_id: str
    input_tokens: int = Field(..., ge=0)
    output_tokens: int = Field(..., ge=0)
    latency_ms: int = Field(..., ge=0)
```

### 4.2 JSON Extraction Strategy (Priority Order)

| Priority | Method | Pattern |
|---|---|---|
| 1 | **Markdown code fence** | ```` ```json {...} ``` ```` |
| 2 | **Raw JSON object** | `{...}` at root of response |
| 3 | **First JSON object** | Regex: `\{.*?\}` (non-greedy, with balance check) |
| 4 | **Key-value pairs** | Fallback: extract `key: value` lines |

```python
def extract_json(text: str) -> dict:
    """Try multiple extraction strategies."""
    # 1. Markdown fence
    fence_match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
    if fence_match:
        return json.loads(fence_match.group(1))
    
    # 2. Raw JSON at start/end
    text = text.strip()
    if text.startswith('{') and text.endswith('}'):
        return json.loads(text)
    
    # 3. First balanced JSON object
    # (Implementation: scan for balanced braces)
    ...
    
    raise ValueError("No valid JSON found in response")
```

### 4.3 Validation Pipeline

```python
def validate_evaluation(raw_json: dict, candidate_context: CandidateContext) -> EvaluationResult:
    # 1. Schema validation (Pydantic)
    result = EvaluationResult(**raw_json)
    
    # 2. Evidence grounding: timestamps must exist in candidate_context.segments
    for evidence in result.scores.evidence_refs:
        assert any(s.start_ms <= evidence.timestamp_ms <= s.end_ms 
                   for s in candidate_context.segments), \
            f"Invented timestamp {evidence.timestamp_ms}"
    
    # 3. Rubric completeness: all 6 dimensions present
    required = {"hook", "context", "payoff", "standalone", "visual", "emotional"}
    assert set(result.scores.model_dump().keys()) == required
    
    # 4. Boundary sanity: within candidate window ±5s tolerance
    assert abs(result.clip_boundaries.start_time - candidate_context.start_sec) <= 5
    assert abs(result.clip_boundaries.end_time - candidate_context.end_sec) <= 5
    
    return result
```

### 4.4 Bounded Repair & Retry

```python
MAX_REPAIR_ATTEMPTS = 3

async def evaluate_with_repair(request: EvaluationRequest) -> EvaluationResult:
    for attempt in range(MAX_REPAIR_ATTEMPTS):
        response = await nvidia_client.chat_completions(request)
        try:
            raw = extract_json(response.text)
            return validate_evaluation(raw, request.candidate_context)
        except (json.JSONDecodeError, ValidationError, AssertionError) as e:
            if attempt == MAX_REPAIR_ATTEMPTS - 1:
                raise ProviderError(f"Failed after {MAX_REPAIR_ATTEMPTS} attempts: {e}")
            # Feed error back to model
            request = request.with_repair_feedback(str(e))
    raise ProviderError("Unreachable")
```

### 4.5 Rejection & Fallback Behavior

| Failure Mode | Action |
|---|---|
| All repair attempts exhausted | Mark `ModelEvaluation` status=`failed`, error=details; candidate gets `score_breakdown=null`, `status="needs_review"` |
| Provider 429/5xx after retries | Same as above; job checkpoints allow resume |
| Provider 401/403 | Immediate job failure; alert on config issue |
| Schema validation passes but evidence invalid | Reject; do not persist invalid scores |

---

## 5. Alternatives Comparison

| Criterion | **A. NVIDIA API Catalog** | **B. Self-Hosted NIM** | **C. Alternative Providers** | **D. Deterministic Only** |
|---|---|---|---|---|
| **Availability** | 🔴 Unknown (account required) | ✅ Immediate (HF weights) | ✅ All available now | ✅ Complete |
| **Operational Complexity** | Low (managed) | **High** (GPU cluster, scaling, updates) | Low (managed APIs) | **None** |
| **Cost (est. per eval)** | 🔴 Unknown (~$0.001-0.01?) | GPU-hr: ~$1-3/hr (A100) | OpenAI: ~$0.005; Gemini: ~$0.001; Groq: ~$0.0001 | $0 |
| **Privacy / Data Retention** | 🔴 Trial Terms apply; zero-retention? | ✅ Full control; zero-retention | Varies (OpenAI: 30d default; Gemini: config; Groq: no train) | ✅ No external call |
| **Latency (p50)** | 🔴 Unknown (global CDN) | ✅ <500ms local | OpenAI: ~1-2s; Gemini: ~1s; Groq: ~200ms | 0ms |
| **Quality (VL + reasoning)** | ✅ 12B VL, document VQA | ✅ Same model | GPT-4o: stronger reasoning; Gemini 2.0: strong VL; Qwen2-VL: strong | Heuristics only |
| **Multilingual** | ❌ English only | ❌ English only | ✅ All support 50+ langs | N/A |
| **Structured Output** | ❌ None | ❌ None | ✅ OpenAI/Gemini support JSON schema | N/A |
| **PROC-001 Alignment** | ✅ D-024 selected | ❌ D-024 rejected | ❌ Requires new ADR | ❌ Fails AI evaluation outcome |
| **Risk** | Account/pricing unknown | Infra/ops burden | Approval gate required | Requirements gap |

**Recommendation:** Proceed with **A (NVIDIA API Catalog)** as primary per D-024, with **mocked development unblocking PROC-001**. Do not invest in B. If A fails verification, escalate for ADR to select from C.

---

## 6. ADR Draft for DECISIONS.md

```markdown
| D-025 | 2026-12-09 | NVIDIA API Catalog readiness for nemotron-nano-12b-v2-vl: proceed with mocked development; live integration blocked pending 8 verification items | **PENDING VERIFICATION** | D-024 selected NVIDIA API Catalog but readiness unknown. This ADR documents verification requirements and unblocks deterministic PROC-001 work. See NVIDIA_READINESS.md for full analysis. |
```

### ADR-025: NVIDIA API Catalog Provider Readiness for PROC-001

**Status:** PENDING VERIFICATION  
**Date:** 2026-12-09  
**Supersedes:** None (extends D-024)  
**Related:** PROC-001.md, CONTRACT-FREEZE.md, D-016, D-024

---

### Context

D-024 (2026-12-05) approved PROC-001 reconciliation and **selected NVIDIA API Catalog** (`nvidia/nemotron-nano-12b-v2-vl`) as the evaluation provider, with the explicit note: *"Candidate model nvidia/nemotron-nano-12b-v2-vl, pending availability/credential/readiness verification. [...] No price, rate limit, retention/data-handling commitment, account entitlement, timeout budget or live smoke result is established. These are blockers to a paid/live provider call, not reasons to invent defaults."*

This ADR formalizes the verification requirements and unblocks **deterministic implementation** (candidate proposer, schemas, job pipeline) while deferring **live AI evaluation** until verification completes.

---

### Options Considered

| Option | Description | Verdict |
|---|---|---|
| **A. Proceed with mocked NVIDIA adapter; verify in parallel** | Build adapter against mock; human verifies account/pricing/rate-limits; live smoke test gates enablement | ✅ **SELECTED** — unblocks PROC-001 deterministic path; respects D-024 |
| **B. Switch to alternative provider (Gemini/OpenAI/Groq)** | Requires new ADR + approval; D-024 explicitly selected NVIDIA | ❌ Rejected — violates D-024 "no automatic fallback" |
| **C. Self-host NVIDIA NIM** | Deploy on GPU cluster; full control | ❌ Rejected — D-024 "no self-hosted NIM alias"; high ops burden |
| **D. Block all PROC-001 work until verification** | Wait for all unknowns to resolve | ❌ Rejected — deterministic proposer, schemas, pipelines are provider-independent |

---

### Decision

**Proceed with Option A.**  

1. **Mocked development authorized:** Implement `NvidiaApiCatalogProvider` against mocked responses. Complete all provider-independent PROC-001 work (candidate proposer, ranking, job pipeline, schemas, tests).
2. **Verification checklist (human-owned):** The following MUST be resolved before live calls:
   - [ ] NVIDIA account created; model entitlement confirmed
   - [ ] `NVIDIA_API_CATALOG_API_KEY` secret configured (distinct from `NVIDIA_NIM_*`)
   - [ ] Pricing per 1K tokens (input/output) documented
   - [ ] Rate limits (RPM, TPM, concurrent) documented
   - [ ] Data retention policy confirmed (trial vs paid; zero-retention availability)
   - [ ] Timeout/retry guidance established (benchmarks or SLA)
   - [ ] Regional latency from target deployment measured
   - [ ] Legal review: API Trial Terms vs Open Model License for ClipYantra use case
3. **Live smoke test gate:** Single evaluation call with explicit human approval. On success → ADR status → **APPROVED**. On failure → ADR status → **REJECTED**, new ADR for alternative provider.
4. **Configuration:** Add `NVIDIA_API_CATALOG_API_KEY`, `NVIDIA_API_CATALOG_BASE_URL` (default `https://integrate.api.nvidia.com/v1`), `NVIDIA_API_CATALOG_MODEL_ID` (default `nvidia/nemotron-nano-12b-v2-vl`) to Settings. **Do not reuse `NVIDIA_NIM_*`.**
5. **Provider registry:** Add NVIDIA to `ProviderRegistry._load_providers()` only when `NVIDIA_API_CATALOG_API_KEY` is set.

---

### Consequences

**Positive:**
- PROC-001 deterministic work unblocked (candidate proposer, job pipeline, schemas, DB migration)
- No vendor lock-in during development (mocked adapter swappable)
- Explicit verification checklist prevents "works on my machine" surprises
- D-024 selection honored; no premature provider change

**Negative:**
- AI evaluation outcome (4-profile scores) remains **unverified** until live test
- Mocked tests cannot validate actual model quality, latency, cost
- English-only constraint means non-English content paths untested end-to-end
- If verification fails, rework required for alternative provider

**Neutral:**
- Existing `NVIDIA_NIM_*` transcription config unchanged
- No changes to `CandidateProposer` (deterministic)
- No changes to PROC-001 frozen contracts

---

### Outstanding Verification Items (Must Resolve Before Live)

| # | Item | Owner | Target Date |
|---|---|---|---|
| 1 | NVIDIA account + model access | Product/Eng Lead | 2026-12-16 |
| 2 | Pricing confirmation | Product/Eng Lead | 2026-12-16 |
| 3 | Rate limits documentation | Eng Lead | 2026-12-16 |
| 4 | Data retention / zero-retention | Legal + Eng Lead | 2026-12-16 |
| 5 | Timeout benchmarks | Backend Eng | 2026-12-18 |
| 6 | Regional latency test | Backend Eng | 2026-12-18 |
| 7 | Legal terms review | Legal | 2026-12-16 |
| 8 | Live smoke test execution | Backend Eng | 2026-12-20 |

---

### Rollback Strategy

If verification fails or live test unacceptable:

1. Update ADR-025 status → **REJECTED**
2. Create ADR-026: "Alternative provider selection for PROC-001 AI evaluation"
3. Options: Gemini (structured output, multilingual), OpenAI (structured output), Groq (speed/cost), Anthropic
4. Implement new provider adapter (existing `ProviderRegistry` pattern)
5. Re-run PROC-001 integration tests with new provider
6. No changes to `CandidateProposer`, schemas, job pipeline, DB

---

## 7. Proposed AI Evaluation Slice Specification


### Slice ID: `PROC-001-AI-EVAL` (Independent Vertical Slice)

**Depends on:** PROC-001 deterministic proposer (candidates with null scores), ING-003 (transcripts), ING-004 (scenes/keyframes)  
**Blocks:** PROC-002 (Candidate Generation), EDIT-001 (Clip Studio)  
**Owner:** Backend engineer + AI engineer  
**Estimated effort:** 3-4 days (mocked); +1 day live verification

---

### Scope

| In Scope | Out of Scope |
|---|---|
| `NvidiaApiCatalogProvider` adapter (mocked) | Live API calls without explicit approval |
| JSON extraction + validation pipeline | Changing `CandidateProposer` behavior |
| `ModelEvaluation` persistence (provider, model, scores, raw_output_ref, latency, cost) | Automatic provider fallback |
| Provider registry integration (when `NVIDIA_API_CATALOG_API_KEY` set) | Multilingual evaluation (English only) |
| Job pipeline `evaluate` stage (consumes proposer candidates) | Rendering, editing, publishing |
| Idempotent evaluation (per-window request identity) | Real-time/streaming evaluation |
| Provider-independent unit tests (mocked) | Deterministic proposer changes |
| Regression tests for PROC-001 deterministic path | |

---

### Data Flow

```
PROC-001 Job (candidate_analysis)
    │
    ├─► Stage 1: candidate_proposer.propose() → List[CandidateWindow] (DONE in PROC-001)
    │
    ├─► Stage 2: FOR EACH window:
    │     ├─ Fetch transcript segments + keyframes (max 5)
    │     ├─ Build EvaluationRequest
    │     ├─ Call provider.evaluate() → EvaluationResult
    │     ├─ Validate → ModelEvaluation record
    │     └─ Checkpoint: save proposer output + evaluations
    │
    └─► Stage 3: candidate_ranker.rank() → final ranked ClipCandidate records
```

---

### Database (Frozen — No Changes)

Uses existing `model_evaluations` table from PROC-001 reconciliation:

```sql
-- Already defined in PROC-001 migration
CREATE TABLE model_evaluations (
    evaluation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES clip_candidates(candidate_id) ON DELETE CASCADE,
    provider VARCHAR(64) NOT NULL,           -- 'nvidia_api_catalog'
    model VARCHAR(128) NOT NULL,             -- 'nvidia/nemotron-nano-12b-v2-vl'
    prompt_version VARCHAR(64) NOT NULL,     -- 'v1.0'
    rubric_scores JSONB NOT NULL,            -- {hook, context, payoff, standalone, visual, emotional}
    raw_output_ref VARCHAR(512),             -- storage key for raw response (debugging)
    latency_ms INTEGER NOT NULL,
    cost_estimate_usd DECIMAL(10,6),
    tokens_input INTEGER,
    tokens_output INTEGER,
    status VARCHAR(32) NOT NULL DEFAULT 'completed',  -- completed, failed, repaired
    error_details JSONB,                     -- if failed
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

### Idempotency Design

- **Per-window request identity:** `sha256(candidate_id + model_id + prompt_version + transcript_hash + keyframe_hashes)`
- Stored in `model_evaluations.request_identity` (add column if needed) or derived
- On retry: check existing evaluation with same identity → return cached result
- Bounded retries: max 3 provider calls per window (including repair attempts)

---

### Provider Interface Implementation

```python
# backend/app/providers/nvidia_api_catalog.py
class NvidiaApiCatalogProvider(EvaluationProvider):
    MODEL_ID = "nvidia/nemotron-nano-12b-v2-vl"
    BASE_URL = "https://integrate.api.nvidia.com/v1"
    MAX_KEYFRAMES = 5
    
    def __init__(self, api_key: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=60.0)  # Configurable
    
    @property
    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name="nvidia_api_catalog",
            model_id=self.MODEL_ID,
            source="nvidia_api_catalog",
            supported_modalities=["text", "image"],
            supported_languages=["en"],  # English only!
            max_context_tokens=128_000,
            supports_structured_output=False,  # CRITICAL: False
            supports_streaming=True,
            cost_per_1m_input_usd=0.0,   # TODO: fill after verification
            cost_per_1m_output_usd=0.0,  # TODO: fill after verification
            rate_limit_rpm=60,           # TODO: fill after verification
            rate_limit_tpm=10_000,       # TODO: fill after verification
            data_retention="api_trial_terms",  # TODO: verify
            zero_retention_available=False,    # TODO: verify
        )
    
    async def evaluate(self, request: EvaluationRequest) -> EvaluationResult:
        # 1. Validate language
        if self._detect_language(request.transcript) != "en":
            raise CapabilityError("English only", ...)
        
        # 2. Build messages (transcript + keyframes as image_url)
        messages = self._build_messages(request)
        
        # 3. Call with retry
        response = await self._chat_completions_with_retry(messages)
        
        # 4. Extract + validate JSON
        raw_json = extract_json(response.text)
        validated = validate_evaluation(raw_json, request)
        
        # 5. Return with usage
        return EvaluationResult(
            ...,
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
        )
    
    async def health_check(self) -> bool:
        # Lightweight model list or minimal completion
        ...
```

---

### Test Strategy

| Test Type | Coverage | Implementation |
|---|---|---|
| **Provider-independent unit tests** | Proposer, ranker, validation pipeline, JSON extraction | Mock `EvaluationProvider` protocol; no NVIDIA deps |
| **Mocked provider tests** | `NvidiaApiCatalogProvider` adapter logic | `httpx.AsyncClient` mocked; canned responses (valid, malformed, partial, error) |
| **JSON extraction tests** | 6 rubric dims, boundaries, confidence, evidence grounding | Fixtures: markdown fence, raw JSON, noisy text, missing fields |
| **Validation tests** | Schema, range, evidence grounding, boundary sanity | Pydantic + custom validators |
| **Repair/retry tests** | Max 3 attempts, feedback injection, eventual success/failure | Mock provider returns errors then success |
| **Integration tests (mocked)** | Full job pipeline: propose → evaluate → rank → persist | Celery eager mode; mocked provider in registry |
| **Regression tests** | Deterministic proposer unchanged; candidate schema frozen | Compare PROC-001 test outputs before/after |
| **Live smoke test (manual)** | Single evaluation with real API | Separate script; requires human approval + API key |

---

### Configuration (New Settings)

```python
# backend/app/core/config.py additions
nvidia_api_catalog_api_key: str | None = None
nvidia_api_catalog_base_url: str = "https://integrate.api.nvidia.com/v1"
nvidia_api_catalog_model_id: str = "nvidia/nemotron-nano-12b-v2-vl"
nvidia_api_catalog_timeout_seconds: int = 60
nvidia_api_catalog_max_retries: int = 3
```

**Note:** Prefix `NVIDIA_API_CATALOG_` distinct from `NVIDIA_NIM_*` (transcription).

---

## 8. Human Decisions Required

| # | Decision | Options | Owner | Deadline | Blocking? |
|---|---|---|---|---|---|
| 1 | **Create NVIDIA account & verify model access** | Proceed / Defer / Reject | Product/Eng Lead | 2026-12-16 | YES |
| 2 | **Confirm pricing is acceptable** | Accept / Negotiate / Reject | Product + Finance | 2026-12-16 | YES |
| 3 | **Confirm rate limits sufficient** | Accept / Request increase / Reject | Eng Lead | 2026-12-16 | YES |
| 4 | **Legal: API Trial Terms vs Open Model License for ClipYantra** | Accept / Mitigate / Reject | Legal | 2026-12-16 | YES |
| 5 | **Zero-retention requirement** | Required / Nice-to-have / Not needed | Legal + Product | 2026-12-16 | Conditional |
| 6 | **If any above fails: Select alternative provider** | Gemini / OpenAI / Groq / Anthropic / Other | Architect + Product | 2026-12-20 | Conditional |
| 7 | **Approve live smoke test (1 evaluation)** | Approve / Defer | Product + Eng Lead | 2026-12-20 | YES (for live) |
| 8 | **Approve PROC-001-AI-EVAL slice for implementation** | Approve / Modify / Defer | Technical Manager | 2026-12-16 | YES (for code) |

---

## 9. Explicit Approval Request Format

### Request 1: PROC-001-AI-EVAL Slice Implementation (Mocked)

> **APPROVE PROC-001-AI-EVAL SLICE v1 — MOCKED DEVELOPMENT ONLY**
>
> Authorize implementation of the AI evaluation vertical slice (`backend/app/providers/nvidia_api_catalog.py`, evaluation pipeline, `ModelEvaluation` persistence, provider registry integration, unit/integration tests with mocked provider). **No live API calls. No changes to CandidateProposer. No changes to PROC-001 frozen contracts.** Live integration gated by separate verification approvals.

**Required approvals:** Technical Manager, Architect

---

### Request 2: NVIDIA Account & Verification

> **APPROVE NVIDIA API CATALOG ACCOUNT CREATION & VERIFICATION**
>
> Authorize creation of NVIDIA organization account for ClipYantra to verify: model entitlement for `nvidia/nemotron-nano-12b-v2-vl`, pricing, rate limits, data retention terms, and regional latency. Results documented in ADR-025. No production workloads until live smoke test approved separately.

**Required approvals:** Product Manager, Engineering Lead, Legal (for terms review)

---

### Request 3: Live Smoke Test (Conditional on Request 2)

> **APPROVE PROC-001 NVIDIA LIVE SMOKE TEST — SINGLE EVALUATION**
>
> After verification items 1-7 resolved, authorize ONE live evaluation call to `https://integrate.api.nvidia.com/v1/chat/completions` with a representative candidate (transcript + 3 keyframes) to confirm: authentication, latency, response quality, cost tracking, error handling. On success → ADR-025 status APPROVED. On failure → ADR-025 status REJECTED + ADR-026 for alternative provider.

**Required approvals:** Technical Manager, Product Manager, Engineering Lead

---

## Appendix: Key File References

| File | Purpose |
|---|---|
| `docs/slices/PROC-001.md` | Slice spec, reconciliation, NVIDIA verification matrix |
| `docs/engineering/DECISIONS.md` | D-024 (selection), D-025 (this ADR draft) |
| `backend/app/providers/base.py` | `EvaluationProvider` protocol, `ProviderCapability`, `EvaluationRequest/Result` |
| `backend/app/providers/registry.py` | `ProviderRegistry` — add NVIDIA loading logic |
| `backend/app/services/capability_registry.py` | Transcription registry (reference pattern) |
| `backend/app/core/config.py` | Settings — add `NVIDIA_API_CATALOG_*` |
| `backend/app/schemas/processing.py` | Frozen PROC-001 schemas |
| `backend/tests/integration/test_proc001_schemas.py` | Schema contract tests |
| `backend/tests/integration/test_proc001_job.py` | Job pipeline tests |

---

**End of Document**  
*Prepared for human review and approval. No implementation authorized until explicit approvals recorded.*