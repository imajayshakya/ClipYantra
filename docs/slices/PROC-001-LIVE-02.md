# Slice: PROC-001-LIVE-02 — Multi-Source Provider Integration

## Objective
Extend Provider Registry to support multiple API sources per model family:
- **OpenAI family**: OpenAI direct, Azure OpenAI
- **Gemini family**: Google AI Studio, Google Cloud Vertex AI

## Requirement IDs
- FR-PROVIDER-MULTI-SOURCE (derived from FR-EVAL-001, FR-EVAL-002)
- NFR-PROVIDER-PORTABILITY (provider abstraction, credential isolation)

## Acceptance Criteria

### AC-01: Azure OpenAI Adapter
- [ ] Implements `EvaluationProvider` protocol
- [ ] Uses OpenAI Python SDK with `azure_endpoint`, `api_version`, `api_key` (or Entra ID token)
- [ ] Supports same models as OpenAI direct (gpt-4o-mini, gpt-4o, o1-mini)
- [ ] Structured output via Responses API (strict JSON schema)
- [ ] Frame-only video handling (max 5 keyframes)
- [ ] Health check validates Azure endpoint connectivity

### AC-02: Google Cloud Vertex AI Adapter (Gemini)
- [ ] Implements `EvaluationProvider` protocol
- [ ] Uses `google-cloud-aiplatform` SDK with Vertex AI endpoint
- [ ] Supports same models as Google AI Studio (gemini-4-hydrogen, gemini-1.5-pro, gemini-1.5-flash)
- [ ] Native video via Vertex AI File API
- [ ] Structured output via Vertex AI response schema
- [ ] Health check validates Vertex AI project/location connectivity

### AC-03: Unified Provider Registration
- [ ] Registry loads providers from config with source selection
- [ ] Config schema: `PROVIDER_SOURCE=azure|google_ai_studio|vertex_ai`
- [ ] Each provider instance has unique ID: `azure/gpt-4o-mini`, `vertex_ai/gemini-4-hydrogen`
- [ ] Capability metadata includes `source` field

### AC-04: Credential Management
- [ ] Azure OpenAI: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_DEPLOYMENT_NAME`
- [ ] Vertex AI: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `GOOGLE_APPLICATION_CREDENTIALS` (or ADC)
- [ ] No credentials in logs, prompts, or responses
- [ ] Supports Entra ID / ADC for keyless auth

### AC-05: UI Provider Selection
- [ ] API endpoint returns source metadata per provider
- [ ] Frontend can display: "OpenAI (Direct)", "OpenAI (Azure)", "Gemini (Google AI Studio)", "Gemini (Vertex AI)"

### AC-06: Tests
- [ ] Unit tests for each new adapter (mocked HTTP)
- [ ] Integration tests for registry with multi-source config
- [ ] Capability validation tests per source

## File List

### New Files
- `backend/app/providers/azure_openai_multimodal.py` — Azure OpenAI adapter
- `backend/app/providers/vertex_ai_multimodal.py` — Vertex AI Gemini adapter
- `backend/tests/unit/test_azure_openai_multimodal.py`
- `backend/tests/unit/test_vertex_ai_multimodal.py`
- `backend/tests/integration/test_multi_source_registry.py`

### Modified Files
- `backend/app/providers/registry.py` — Multi-source loading logic
- `backend/app/core/config.py` — New env vars for Azure/Vertex AI
- `backend/.env.example` — Example credentials
- `backend/app/providers/__init__.py` — Export new adapters
- `backend/pyproject.toml` — Add `google-cloud-aiplatform`, `azure-identity`

## Dependencies
- `google-cloud-aiplatform>=1.70.0` — Vertex AI SDK
- `azure-identity>=1.15.0` — Azure auth (DefaultAzureCredential)
- Existing: `openai>=1.50.0`, `google-genai>=0.3.0`

## Risks
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Vertex AI API differences from Google AI Studio | Medium | High | Implement adapter with same interface, test both |
| Azure OpenAI deployment name vs model ID mapping | Medium | Medium | Configurable deployment name mapping |
| Entra ID / ADC auth complexity | Low | Medium | Use `DefaultAzureCredential`, `google.auth.default()` |
| Regional availability (Vertex AI) | Low | Medium | Configurable location, health check validates |

## Rollback Plan
- Disable new providers via config flags
- Revert registry to single-source loading
- Remove new dependencies from pyproject.toml

## Definition of Ready
- [ ] Slice approved by human
- [ ] Azure OpenAI resource provisioned for testing
- [ ] Google Cloud project with Vertex AI enabled for testing
- [ ] Credentials available in test environment

## Definition of Done
- [ ] All ACs verified with tests
- [ ] Live smoke tests pass for both new sources
- [ ] Registry loads all 4 provider variants correctly
- [ ] No regressions in existing Gemini/OpenAI direct tests