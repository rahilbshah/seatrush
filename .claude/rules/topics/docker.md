---
paths:
  - "**/Dockerfile*"
  - "**/compose*.yml"
  - "**/compose*.yaml"
  - "**/docker-compose*.yml"
  - "**/.dockerignore"
---
<!-- last-reviewed: 2026-11-30 -->
# Docker conventions
- Multi-stage builds; the final image has no compilers or build tools. (setup)
- Run as a non-root user. (setup)
- Pin base images to a specific version tag (not `latest`). (setup)
- Copy dependency files and install before copying source, for layer caching. (setup)
- Every service in Compose has a `healthcheck`, and dependents use
  `depends_on: condition: service_healthy`. (setup)
- Keep a `.dockerignore` (exclude `.git`, `.env`, `node_modules`, caches, tests data). (setup)
- Containers log to stdout/stderr only. (setup)
