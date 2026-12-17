# ADR-0003: Authentication with server-side sessions in Redis

- **Status:** Accepted, 2026-12-17
- **Date:** 2026-12-17
- **Phase:** 0

## Context
Task 10 builds register / login / logout / me. We need to decide how a logged-in user is
recognised on each request. Constraints from `docs/PRODUCT.md`:
- During a drop, bots and scalpers must be stoppable **immediately** (Phase 6: rate
  limiting, admission control).
- One web app talks to one backend today. No mobile app or third party checks logins.
- Redis is already in the stack and on the hot path (readiness check now; waiting room and
  seat holds later).

## Options considered
### Option A — JWT access token + refresh token rotation
- Pros: a normal request needs no lookup (only a signature check); works when several
  services or third parties must check logins without a shared store; Rahil has built it
  before.
- Cons: not stateless in practice: rotation means the server keeps the previous refresh
  tokens to detect reuse ("The previous refresh token is invalidated, but information about
  the relationship is retained by the authorization server", RFC 9700 §4.14.2). Logout
  or a ban only blocks the next refresh; the access token stays valid until it expires.
  More moving parts: signing keys, two token types, rotation, reuse detection.

### Option B — Server-side session in Redis, session ID in a cookie
- Pros: logout and bans take effect on the next request (delete the key); one random ID,
  nothing to sign or rotate; Redis is already there; new to Rahil, so more to learn.
- Cons: one Redis lookup on every logged-in request; if Redis is down, every logged-in
  request fails (not only the waiting room); sessions are tied to the one Redis that all
  backend instances share.

## Decision
Option B: random session ID in an `httpOnly` cookie, session data in Redis with an expiry.
Passwords hashed with argon2 (roadmap).

## Reasoning (in my own words)
From Rahil's answers in chat, 2026-12-17:
- During a drop I must be able to ban a scalper and have it stop *now*; deleting the Redis
  key does that.
- We already use Redis for other features, so one Redis lookup per request doesn't change
  much.
- I've built JWT many times; sessions in Redis are new, and this project is for learning.

(Claude's correction, accepted: storage is not the difference. A JWT can also sit in an
`httpOnly` cookie instead of `localStorage`, so both options use a cookie and both need
CSRF protection.)

## Consequences
- Easier: logout, "log out everywhere", bans and forced re-login are a key delete.
- Harder: Redis becomes required for every logged-in request. Its timeouts
  (`core/redis.py`) and `/readyz` already treat it that way.
- Cookies: `HttpOnly`, `Secure` (in production), `SameSite`; CSRF protection follows from
  using cookies (see the OWASP Session Management Cheat Sheet).
- Session IDs need at least 64 bits of entropy and must be renewed after login (OWASP Session
  Management Cheat Sheet: "Renew the Session ID After Any Privilege Level Change").
- Revisit if: a mobile app, a third party, or a second service needs to check logins
  without our Redis.

## How we'll know it was wrong
- The session lookup shows up as a meaningful share of request latency in the Phase 2
  traces or the Phase 6 spike test.
- A second service or client needs to verify logins on its own.
