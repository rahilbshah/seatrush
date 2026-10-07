---
paths:
  - "**/Dockerfile*"
  - "**/compose*.yml"
  - "**/compose*.yaml"
  - "**/docker-compose*.yml"
  - "**/.dockerignore"
---
<!-- last-reviewed: 2026-10-06 -->
# Docker conventions
- Multi-stage builds; the final image has no compilers or build tools. (setup)
- Run as a non-root user.
- Pin base images to a specific version tag (not `latest`).
- Copy dependency files and install before copying source, for layer caching.
- Every service in Compose has a `healthcheck`, and dependents use
  `depends_on: condition: service_healthy`.
- Keep a `.dockerignore` (exclude `.git`, `.env`, `node_modules`, caches, tests data).
- Containers log to stdout/stderr only.
