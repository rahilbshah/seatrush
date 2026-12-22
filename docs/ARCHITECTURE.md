# SeatRush — Architecture (living document)

Update this file at the end of each phase. Components are listed in the
component registry in `CLAUDE.md`; folder layout is in `docs/PROJECT_STRUCTURE.md`. The history of *why* lives in `docs/adr/`;
this file shows only *what exists now*.

## Principles
1. **Correctness before speed.** Never trade the invariants in `PRODUCT.md` for latency.
2. **Measure before optimizing.** No cache, queue or new service without a load test or
   trace that shows the need.
3. **Every component can fail.** Design for timeouts, retries and duplicates from day one.
4. **Boring by default.** Prefer Postgres and Redis features over a new system.
5. **Everything is code.** Infrastructure, dashboards, load tests and runbooks live in git.

## Current state — Phase 0 (target)
```mermaid
flowchart LR
  Browser[React SPA - Vite] -->|HTTP/JSON| API[FastAPI]
  API --> PG[(PostgreSQL)]
  API --> R[(Redis - sessions or unused yet)]
```
Everything runs locally with Docker Compose. CI runs lint, type checks and tests.
`loadtest/` (k6) runs on the laptop and calls the API like any client.

## Where it is heading (sketch, not a commitment)
```mermaid
flowchart LR
  U[Fans] --> CDN[CloudFront]
  CDN --> S3[SPA on S3]
  CDN --> ALB[ALB]
  ALB --> WR[Waiting room]
  ALB --> API[API tasks - autoscaled]
  WR --> RQ[(Redis - queue positions)]
  API --> RC[(Redis - cache, holds, rate limits)]
  API --> PGW[(Postgres primary)]
  API --> PGR[(Read replica)]
  API --> OB[Outbox table] --> MQ[Broker / SQS]
  MQ --> W[Workers - tickets, email, refunds]
  PAY[Payment simulator] -->|webhooks| API
  API --> AG[AI support agent] --> LLM[LLM provider]
```

## Open questions (each becomes an ADR when its phase arrives)
- Auth: JWT with refresh rotation vs server-side sessions in Redis (Phase 0)
- Observability stack (Phase 2)
- Seat holds in Postgres vs Redis (Phase 3)
- Message broker (Phase 5)
- Queue position updates: polling vs SSE vs WebSocket (Phase 6)
- AWS compute: ECS Fargate vs EKS (Phase 7)
- AI model, provider and framework (Phase 8)
