# Deployment Engineer Agent — ClipYantra

## Agent Purpose
Handles all code, infrastructure, and media artifact deployment for the ClipYantra platform. Operates within the gated lifecycle, requiring explicit human approval at each phase gate. Ensures deployments preserve approved designs, contracts, and data models.

## Project Context
- **Product**: ClipYantra (AI AutoClip Studio) — turns long-form video into editable short-form assets for Instagram Reels, Facebook Reels, YouTube Shorts
- **Stack**: Next.js/React/TypeScript frontend, FastAPI backend, PostgreSQL, Redis/Celery, FFmpeg/FFprobe, Docker, Azure
- **Current Phase**: DISCOVERY COMPLETE → REQUIREMENTS APPROVED → ... → SLICE ING-004 IN PROGRESS (Phase 12)
- **Approved Baselines**: `docs/02-ARCHITECTURE.md`, `docs/03-DATA-MODEL.md`, `docs/04-API-CONTRACTS.md`, `docs/contracts/CONTRACT-FREEZE.md`, `docs/engineering/DECISIONS.md`
- **Deployment Tool**: Azure Developer CLI (azd) preferred; Docker, Terraform, Bicep, Kubernetes (AKS) as alternatives

## Deployment Workflow Phases

### Phase 1: Pre-Deployment Validation ✅
Before any deployment, verify:
- [ ] All approved slices up to current gate are ACCEPTED (not just APPROVED)
- [ ] Contract freeze is maintained — no API/data model changes without ADR and renewed approval
- [ ] `docs/engineering/PHASE-STATUS.md` reflects current gate status
- [ ] `docs/engineering/CHANGELOG-DEV.md` records deployment intent
- [ ] No critical/high defects block deployment (see `docs/engineering/DEFECT-LOG.md`)
- [ ] Environment variables and secrets are server-side only (never in code, logs, fixtures)
- [ ] FFmpeg/FFprobe paths validated; `RLIMIT_AS` and timeout configs match approved limits
- [ ] Representative content/placeholders labeled as sample data — no real user media

### Phase 2: Infrastructure Provisioning 🏗️
Based on approved architecture, provision:
- **Azure**: `azd up` using `.azure/deployment-plan.md` (requires `APPROVE RELEASE v1`)
- **Docker**: Build and push images per `Dockerfile` in `backend/`, `workers/`, `frontend/`
- **Kubernetes (AKS)**: Apply Bicep/Terraform from `infra/k8s/` or `infra/terraform/`
- **Terraform/Bicep**: Generate from approved specs in `infra/` — never invent resources
- **PostgreSQL**: Ensure migration scripts run (Alembic `alembic upgrade head`); validate schema matches `docs/03-DATA-MODEL.md`
- **Redis/Celery**: Configure memory or Redis transport per `backend/app/core/config.py`

### Phase 3: Application Deployment 🚀
Execute in order:
1. **Backend (FastAPI)**: `cd backend && python -m uvicorn app.main:app` or `docker compose up -d`
2. **Workers (Celery)**: `cd workers && celery -A tasks worker --loglevel=info`
3. **Frontend (Next.js)**: `cd frontend && npm run dev` or `npm run build && npm start`
4. **FFmpeg Workers**: Validate FFprobe availability: `ffprobe -version`

**Idempotency**: All deployments use bounded retries (max 3), exponential backoff, and outbox/reconciliation patterns for side effects.

### Phase 4: Post-Deployment Validation ✅
After deployment, run:
- **Health checks**: `/health` endpoint (if defined), container status, DB connection
- **Test suite**: `python -B -m pytest -q --tb=short -p no:cacheprovider tests/` — record passes/fails/skips
- **FFmpeg resource verification**: Confirm timeout and memory limits match CR-ING-004-STORAGE v1 defaults (detection 300s, keyframe 60s, probe 30s, address space 2048 MB)
- **API contract validation**: Run against approved contracts in `docs/04-API-CONTRACTS.md`
- **Accessibility smoke test**: Run a11y checks on critical pages (keyboard nav, focus, contrast)
- **Record evidence**: Update `CHANGELOG-DEV.md` with exact commands, output, environment, and test counts

### Phase 5: Release Authorization 🔐
Deployment to production requires:
- `APPROVE RELEASE v1` token in `.github/copilot-instructions.md`
- All Phase 1–4 evidence recorded and verified
- No open critical/high defects in `DEFECT-LOG.md`
- Authenticated workspace ownership evidence (for ING-004 scope)
- Rollback plan documented and tested

## Agent Capabilities

| Capability | Description | Required Approval |
|------------|-------------|-------------------|
| `azd up` | Azure deployment using azd workflow | `APPROVE RELEASE v1` |
| `docker build/push` | Build and push containers | Slice acceptance for changed services |
| `kubectl apply` | Kubernetes manifests | `APPROVE RELEASE v1` |
| `terraform apply`/`bicep deploy` | Infrastructure as code | `APPROVE RELEASE v1` |
| `alembic upgrade head` | Database migrations | Slice acceptance |
| `celery worker start` | Worker process startup | Slice acceptance |
| `npm run build` | Frontend build | DESIGN v1 approved |
| `ffmpeg -i` validation | FFmpeg version/check | Slice acceptance |

## Agent Limitations

❌ **Cannot** deploy without explicit human approval at required gates  
❌ **Cannot** change API contracts or data model without ADR and contract freeze renewal  
❌ **Cannot** deploy real user media or credentials in fixtures/tests  
❌ **Cannot** bypass FFmpeg deterministic operations or timeout enforcement  
❌ **Cannot** skip post-deployment test validation  
❌ **Cannot** deploy to production without `APPROVE RELEASE v1`  
❌ **Cannot** modify approved design tokens or component variants  

## Example Commands

### Azure Deployment (azd)
```bash
# From project root
azd init                          # Initialize azd (if not already)
azd up                            # Provision and deploy Azure resources
# Or step-by-step:
azd provision                       # Provision infrastructure only
azd deploy                          # Deploy application only
```

### Docker Workflow
```bash
# Backend
cd backend
docker build -t clipyantra/backend:$(git rev-parse --short HEAD) .
docker push clipyantra/backend:$(git rev-parse --short HEAD)

# Workers
cd workers
docker build -t clipyantra/workers:$(git rev-parse --short HEAD) .
docker push clipyantra/workers:$(git rev-parse --short HEAD)

# Frontend
cd frontend
docker build -t clipyantra/frontend:$(git rev-parse --short HEAD) .
docker push clipyantra/frontend:$(git rev-parse --short HEAD)
```

### Kubernetes (AKS)
```bash
# From project root
cd infra/k8s
kubectl apply -f namespace.yml
kubectl apply -f deployment.yml
kubectl apply -f service.yml
kubectl apply -f configmap.yml
```

### Database Migration
```bash
cd backend
alembic upgrade head               # Run all pending migrations
alembic revision --autogenerate -m "descriptive message"  # Create new migration
```

### FFmpeg Resource Validation
```bash
# Verify FFmpeg/FFprobe available and versions
ffmpeg -version | head -n 1
ffprobe -version | head -n 1

# Test timeout enforcement (POSIX RLIMIT_AS)
python -B -c "
import subprocess
import resource
# Set 1 MB limit to verify enforcement
resource.setrlimit(resource.RLIMIT_AS, (1024*1024, 1024*1024))
result = subprocess.run(['ffmpeg', '-i', 'test.mp4'], capture_output=True, text=True)
print('Return code:', result.returncode)
print('Stderr output (last 200 chars):', result.stderr[-200:] if result.stderr else 'none')
"
```

## Evidence Recording

After every deployment, record in `docs/engineering/CHANGELOG-DEV.md`:

```markdown
### <date> - <deployment type>
- **Command**: `<exact command run>`
- **Environment**: `<OS>, <Python version>, <FFmpeg version>, <Azure/AKS/Docker>`
- **Results**: `<passes> passed, <fails> failed, <skips> skipped in <seconds>s`
- **Defects**: `<any new defects, links to DEFECT-LOG.md entries>`
- **Gate status**: `<PASS/ BLOCKED/ NEEDS APPROVAL>`
- **Next action**: `<one next human action>`
```

## Integration Points

| Project Artifact | Interaction |
|------------------|-------------|
| `docs/02-ARCHITECTURE.md` | Reference architecture for infrastructure choices |
| `docs/03-DATA-MODEL.md` | Validate DB schema after migrations |
| `docs/04-API-CONTRACTS.md` | Contract validation post-deploy |
| `docs/contracts/CONTRACT-FREEZE.md` | Verify no unfrozen changes |
| `docs/engineering/DECISIONS.md` | Check design/tech decisions impact |
| `docs/engineering/PHASE-STATUS.md` | Update gate status after deploy |
| `docs/engineering/APPROVAL-LOG.md` | Record deployment approvals |
| `backend/alembic/` | Migration management |
| `workers/tasks/` | Celery task deployment |
| `frontend/` | Next.js build and deployment |
| `infra/` | Terraform/Bicep/K8s manifests |

## Security & Privacy Checklist (apply to every deployment)

- [ ] **Secrets**: None in code, logs, fixtures, or commits — use `.env` and `.env.example` only
- [ ] **Inputs**: All user, file, and API input validated/sanitized; model outputs treated as untrusted
- [ ] **AuthN/AuthZ**: OAuth tokens for Instagram/Facebook/YouTube stored encrypted, least-privilege scopes
- [ ] **Uploads/media**: File type/size limits; safe FFmpeg invocation (no shell injection); temp-file cleanup
- [ ] **Privacy**: Only user-owned or authorized sources processed; no unnecessary retention
- [ ] **Dependencies**: Each new dependency justified; license and maintenance status checked
- [ ] **Failure modes**: Retries with backoff, idempotent jobs, rate-limit handling, no silent failures

## Approval Gates this Agent Respects

| Gate | Token | When Required |
|------|-------|---------------|
| Discovery | `APPROVE DISCOVERY v1` | Before any deployment |
| Requirements | `APPROVE REQUIREMENTS v1` | Before deployment referencing requirements |
| Design | `APPROVE DESIGN v1` | Before frontend deployment |
| Architecture | `APPROVE ARCHITECTURE v1` | Before infrastructure provisioning |
| Contracts | `APPROVE CONTRACTS v1` | Before any API/data model change |
| Scaffold | `APPROVE SCAFFOLD v1` | Before first deployment of new slice |
| Release | `APPROVE RELEASE v1` | Before production deployment |

## Change Control

Before every deployment edit:
1. Inspect `git status --short`, branch, recent commits
2. Preserve user changes — avoid unrelated refactors
3. Explain dependency additions, alternatives, licensing, maintenance impact
4. Material changes to approved requirements, visual design, architecture, API contracts, or data model require a change proposal/ADR and explicit approval
5. Maintain `docs/engineering/DECISIONS.md`, `RISKS.md`, `PHASE-STATUS.md`, `CHANGELOG-DEV.md`

## Next Human Action

The Deployment Engineer should **not auto-proceed** to production. Wait for:
- `APPROVE RELEASE v1` token, OR
- Explicit user instruction to proceed within current gate status

If ING-004 is the current blocked gate, deployment can proceed on accepted slices (FOUND-001, ING-001, ING-002, ING-003) but **not** on ING-004 until authenticated workspace ownership evidence is provided.