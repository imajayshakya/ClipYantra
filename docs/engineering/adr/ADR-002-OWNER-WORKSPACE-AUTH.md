# ADR-002 — Owner-bound workspace authentication for ING-004

- **Date:** 2026-12-04
- **Status:** Accepted under `APPROVE ING-004 OWNER-AUTH CHANGE v1 AND TEST DESIGN`
- **Scope:** [CR-ING-004-OWNER-AUTH v1](../CR-ING-004-OWNER-AUTH-v1.md)

## Context

ING-004 verifies rights declarations and workspace matching, but `X-Workspace-ID` is an unauthenticated development input. The frozen contract requires resource/workspace authorization without freezing a concrete login mechanism. No active identity or membership persistence existed.

## Decision

Use signed short-lived bearer tokens for an active user, then resolve workspace authority from a unique owner membership in the database. Source and scene HTTP routes use that resolution. Durable jobs retain the submitting user ID so workers can recheck current owner membership before touching media. No browser token is sent to workers.

HS256 uses the existing JWT dependencies and an independently configured secret. Issuer, audience, subject, expiry and active-user state are validated. Workspace headers and token workspace claims do not grant authority.

Existing workspaces are retained without implicit user assignment. Development/test bootstrap is explicit; production bootstrap and broader identity operations remain separate controlled work. Legacy scene tasks without an authenticated submitting owner are denied.

## Consequences

Positive: the principal-to-workspace-to-media chain becomes verifiable; revocation before durable processing is enforceable; source provenance and scene access share one authority; no new package or worker framework is required.

Costs: a bounded identity migration, authenticated test fixtures, source-route changes and login/secret configuration are required. A single-owner workspace is deliberately limited. This does not provide public registration, invitations, refresh-token rotation, member write permissions, SSO, production credential administration, browser-token storage hardening or a production login throttle.

Failure/rollback: membership-store errors remain unavailable/retryable, not default-workspace access. Rollback must disable processing, never restore header-only authorization. See the change request for tests and migration safeguards.
