# CR-ING-004-OWNER-AUTH v1 — Bounded owner authentication

**Status:** APPROVED by the product owner on 2026-12-04 with `APPROVE ING-004 OWNER-AUTH CHANGE v1 AND TEST DESIGN`.

**Parent slice:** ING-004. This change authorizes the missing authenticated workspace-ownership evidence, not parent acceptance or release.

## Required outcome

Only an authenticated, active owner of the source workspace can admit scene detection, retry detection, read its jobs/scenes, replace frames or download frames. A rights declaration is necessary but not sufficient. An owner of another workspace and an authenticated non-member have no access. Missing/invalid credentials return 401, foreign resources return 404, and same-workspace rights denial remains 403.

Durable workers recheck that the submitting principal is an active owner of the durable job workspace before media storage access. Revocation fails the job with `workspace_authorization_blocked` without consuming an analysis attempt. An unavailable authorization store remains retryable and never becomes a rights/ownership denial.

## Decisions

1. Use existing `python-jose[cryptography]` and `passlib[bcrypt]`; no new package.
2. Implement active users, workspaces and unique owner memberships. A bearer token identifies a user by signed subject, issuer, audience, expiry and HS256 signature; workspace authority comes only from the membership database.
3. Initially each owner has exactly one workspace. `X-Workspace-ID` is ignored and cannot authenticate or select a workspace. No member write access, invitations, registration, refresh tokens, generalized RBAC, SSO or account-management UI.
4. Store the submitting user ID in a durable scene job. Do not put credentials in job/outbox payloads or worker arguments.
5. Bind the ING-001/002 source and upload routes to the same authenticated owner. Transcription and frontend integration are separate scopes.
6. Use a minimal JSON owner login and current-principal endpoint. Return the existing top-level `ErrorResponse` shape for authentication and authorization-store errors. 503 denotes an unavailable authorization store.
7. Require an independent high-entropy JWT secret outside explicitly isolated development/test operation. Bootstrap credentials are environment-provided, development/test-only and never committed; production bootstrap requires a separately controlled operator process.
8. Existing workspace IDs remain intact. Migration provisions unowned workspaces only when their ID is unambiguous; it never assigns existing media to a new user implicitly. Local test fixtures explicitly bind their synthetic owner/workspace.

## Alternatives rejected

- Trusting `X-Workspace-ID`: spoofable and explicitly disclaimed by the existing contract.
- Workspace claims in a token without membership lookup: cannot enforce revocation and is not resource authorization.
- Server-side sessions: more revocation/session/CSRF persistence and client scope than required for this evidence.
- Broad identity/RBAC implementation: unnecessary to satisfy ING-004 §8.
- Ignoring workers or legacy deliveries: leaves a post-admission revocation bypass.

## Legacy compatibility

New scene admission uses only durable v1 jobs containing the submitting owner. Legacy tasks lacking an authenticated submitting owner fail closed before media storage access and cannot satisfy parent ownership evidence. Already-running work is not retroactively cancellable by this change; later durable delivery rechecks ownership before processing.

## Security and failure behavior

- No raw password/token/signing secret appears in logs, job payloads or test evidence.
- Passwords are bcrypt-hashed; tokens are short-lived and checked against active user state.
- Membership/storage lookup failures do not fall back to a default workspace or unsigned claims.
- Foreign-resource responses disclose no source title, media path or rights note.
- Deployment must provide TLS and secrets independently. Public owner registration and throttled production login remain outside this slice; exposing this bounded login publicly without those controls is not authorized.

## Test design and evidence

The approved `TD-ING-004-AUTH-001` through `TD-ING-004-AUTH-010` design is implemented proportionately for the owner-only policy. Member write-access cases are not applicable. Tests exercise real bearer parsing and database membership, not an override of the authorization decision.

Required evidence:

- Real login, valid owner, missing/malformed/tampered/expired token, inactive user, authenticated non-member and cross-workspace rejection.
- Every scene route, source authority and keyframe download; denied mutations create no job, outbox, frame or storage effects.
- Durable worker owner revocation before storage, transient authorization-store failure without permanent denial, and fail-closed legacy delivery.
- Idempotent detection still binds the original owner and cannot transfer a receipt to another owner.
- Clean migration, existing-source preservation, unique memberships, and upgrade/downgrade/upgrade on disposable databases. PostgreSQL variants remain `not run` without a dedicated test URL.
- Focused regressions, full backend suite and independent verification.

## Dependencies and risks

The already-declared Passlib/bcrypt combination requires an actual runtime compatibility check; incompatibility must be repaired within the declared dependency policy, not hidden with plaintext or unsigned tokens. This is a minimal owner authentication boundary, not a production-ready identity platform. Existing unrelated uncommitted work must remain untouched.

## Rollback

Revert the bounded auth source/config/test changes and downgrade the identity migration only on a disposable or backed-up database after confirming no identity-bound processing state must be retained. Migration does not move/delete media. Restoring header authentication is forbidden; rollback must disable scene processing instead.
