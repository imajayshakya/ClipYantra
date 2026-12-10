# Project state — 2026-12-10

**Mode:** GUIDED. **Current gate:** PROC-001 deterministic implementation **ACCEPTED**; PROC-001-AI-EVAL mocked development **ACCEPTED**; AI STORY STUDIO FOUNDATION v1 **REQUIREMENTS APPROVED**. All 2026-11-29 triage defects resolved. Next eligible action: AI STORY STUDIO FOUNDATION v1 UX research & user journeys. No live NVIDIA integration authorized.

**Decision, 2026-12-10:** Product owner accepted PROC-001 deterministic implementation and PROC-001-AI-EVAL mocked development. Frozen candidate fields, routes, state machines, non-destructive retries, and NVIDIA API Catalog provider selection (D-024/D-025) govern the implementation. Live NVIDIA integration remains blocked on 8 verification items. No live NVIDIA API calls made.

**Decision, 2026-12-10:** Product owner approved AI STORY STUDIO FOUNDATION v1 requirements baseline: story workspace, AI storyboarding, character library, templates, export to Clip Studio. Integration points: auth, media library, job orchestration, transcription, scenes, PROC-001 candidates, provider registry, storage. 5 new tables, 6 API groups, 7 frontend modules. Next gate: UX research & journeys.

**Evidence, 2026-12-10:** 
- Full Windows backend: **604 passed, 55 skipped** (PROC-001 slice: 85 passed)
- PROC-001 deterministic scope: candidate proposer, job pipeline, API endpoints, DB models, migration, schemas — all verified
- PROC-001-AI-EVAL mocked scope: `NvidiaApiCatalogProvider` adapter with JSON extraction (3 strategies), Pydantic validation, bounded repair (3 attempts), English-only enforcement, evidence grounding, `ModelEvaluation` persistence, idempotent evaluation with request identity, checkpoint recording
- Provider registry loads NVIDIA when `NVIDIA_API_CATALOG_API_KEY` configured; `_default_provider_id=None` when no providers loaded
- All tests pass without live API calls (mocked development only)

| Slice | Recorded state | Responsible role / next gate |
|---|---|---|
| DEF-AUDIO-001 | Accepted 2026-11-29; 34 focused tests passed | Repair complete / included in passing parent regression run |
| DEF-UI-001 | **Frontend type-check/lint/test repair accepted 2026-12-06**; [acceptance record](engineering/APPROVAL-LOG.md) | Frontend / NFR-010 gate cleared for this defect |
| DEF-QE-001 | **CI test scripts accepted 2026-12-06**; [acceptance record](engineering/APPROVAL-LOG.md) | QE / NFR-010 gate cleared for this defect |
| DEF-QE-RESOURCE-DEPS | **POSIX test dependencies declared 2026-12-06**; [acceptance record](engineering/APPROVAL-LOG.md) | QE / NFR-010 gate cleared for this defect |
| DEF-UI-004 | Card preview prop type repair accepted 2026-11-29; [acceptance record](engineering/APPROVAL-LOG.md) | Frontend / no further action for this repair |
| DEF-UI-003 | Library list repair accepted 2026-11-29; [acceptance record](engineering/APPROVAL-LOG.md) | Frontend / no further action for this repair |
| FOUND-001 | Accepted; live PostgreSQL evidence explicitly waived for this slice only | Backend / no new action |
| ING-001, ING-002, ING-003 | Recorded as accepted in phase status | Backend / preserve earlier decisions |
| ING-004 | **ACCEPTED 2026-12-05** by the product owner. Local-only storage scope; §8 FFmpeg resource limits independently verified for the approved development/test scope. Owner-auth corrective Windows suite: 346 passed / 49 skipped; independent verification PASS. | Slice complete / PostgreSQL not run for this delta; no release authorization |
| ING-004-R5 | **ACCEPTED 2026-12-04**. Persisted scene-processing declaration gate verified on SQLite and PostgreSQL; [test evidence](engineering/CHANGELOG-DEV.md) and [acceptance](engineering/APPROVAL-LOG.md) | Repair complete / does not establish authenticated workspace ownership |
| Remote scene storage | Proposed follow-up, not authorized. Azure Blob remains optional under [D-014A](engineering/DECISIONS.md); optional S3/MinIO stays with ING-002 (FR-ING-002-06). Neither provider is verified by ING-004. | Architecture + backend/QE / separate provider-specific scope and evidence required |
| DEF-QE-ING-004-012 | Accepted 2026-11-29; full backend suite passed (317 tests) | Repair complete / included in accepted parent ING-004 |
| JOB-001 | Accepted in working tree, 2026-11-29; 22 focused checks passed | Foundation complete / [acceptance record](engineering/APPROVAL-LOG.md) |
| ING-004-R1 | Accepted 2026-11-29; 39 focused tests passed, including concurrent submissions and replay after completion | Repair complete / included in accepted parent ING-004 |
| ING-004-R2 | Accepted 2026-11-29 for local-storage AC-ING-004-006; 79 focused tests passed | Repair complete / included in accepted parent ING-004 |
| ING-004-R3 | Accepted 2026-11-29 for AC-ING-004-010; 19 focused tests passed on SQLite | Repair complete / included in accepted parent ING-004 |
| ING-004-R4 | Accepted 2026-12-29 for AC-ING-004-009; 37 focused tests passed | Repair complete / included in accepted parent ING-004 |
| PROC-001 | **ACCEPTED 2026-12-10**. Deterministic implementation complete and verified: candidate proposer (4 profiles), job pipeline (lease/checkpoint/retry), API endpoints, DB models (`ClipCandidate`, `ModelEvaluation`, `RoutingResolution`, `JobCheckpoint`), Alembic migration, frozen schemas. All 85 slice tests pass. Full backend: 604 passed, 55 skipped. | Slice complete / no further action for deterministic scope |
| PROC-001-AI-EVAL | **ACCEPTED 2026-12-10 — MOCKED DEVELOPMENT ONLY**. NVIDIA API Catalog adapter (`nvidia/nemotron-nano-12b-v2-vl`) with JSON extraction, Pydantic validation, bounded repair (3 attempts), English-only enforcement, evidence grounding, `ModelEvaluation` persistence, idempotent evaluation, checkpoint recording. Integrated into provider registry and candidate analysis job. All tests pass mocked. Live integration blocked on 8 verification items. | Backend / live integration requires human decisions |
| AI STORY STUDIO FOUNDATION v1 | **REQUIREMENTS APPROVED 2026-12-10**. Baseline approved: story workspace, AI storyboarding, character library, templates, export to Clip Studio. 5 new tables, 6 API groups, 7 frontend modules. | UX Research / **APPROVE UX STORY-STUDIO v1** required next |
| DEF-ING-003-001 | **ACCEPTED 2026-12-06** (all 6 ACs verified). Transcript ORM mismatch fixed, owner/rights checks added, authorization enforced at endpoints and worker. 352 tests passed. | Repair complete / included in accepted parent ING-004 |
| DEF-PROC-001-TEST-REPAIR | **ACCEPTED 2026-12-09**. All 75 PROC-001 tests pass (22 job + 34 proposal + 19 schema). Fixed test contract mismatches. | Backend / complete |

The [phase ledger](engineering/PHASE-STATUS.md) records the discovery, requirements, design, architecture, contract and scaffold baselines. The [approval log](engineering/APPROVAL-LOG.md) is not a complete mirror of the phase ledger; no missing approval has been reconstructed. See the [defect log](engineering/DEFECT-LOG.md) for owners and retest conditions, and the [risk register](engineering/RISKS.md) for standing risks.

**Next gate:** AI STORY STUDIO FOUNDATION v1 — **UX APPROVED v1 (2026-12-10), VISUAL DIRECTION APPROVED v1 (2026-12-10) — Option A: Narrative Canvas selected, WIREFRAMES APPROVED v1 (2026-12-10), DESIGN SYSTEM APPROVED v1 (2026-12-10)**. Design system extensions approved: 14 color tokens, 3 typography tokens, 5 spacing/layout tokens, 2 radius, 2 elevation, 3 motion, 3 z-index, 8 component specs. Proceeding to detailed screen specifications mapping wireframes to component contracts. Next approval: `APPROVE DESIGN STORY-STUDIO v1`.

**Outstanding NVIDIA Live Integration Decisions (blocking PROC-001 live evaluation):**
1. NVIDIA account creation & `nemotron-nano-12b-v2-vl` access verification
2. Pricing per 1K tokens (input/output) confirmation
3. Rate limits (RPM, TPM, concurrent) confirmation
4. Legal review: API Trial Terms vs Open Model License for ClipYantra use case
5. Zero-retention requirement decision
6. Fallback provider selection if NVIDIA fails (Gemini/OpenAI/Groq/Anthropic via new ADR)
7. Regional latency verification from target deployment (India/Asia)
8. Live smoke test approval: `APPROVE PROC-001 NVIDIA LIVE SMOKE TEST — SINGLE EVALUATION`

**Earlier decision, 2026-11-29:** distinguish merged code from verified behavior on the merge build. Do not copy earlier test totals forward as current results. The next repair scope requires owner confirmation; no design or contract change was approved by this triage.