---
paths:
  - "**/Dockerfile*"
  - "**/compose*.yml"
  - "**/compose*.yaml"
  - "**/docker-compose*.yml"
  - "**/.dockerignore"
---
<!-- last-reviewed: 2026-12-18 -->
# Docker conventions
- Multi-stage builds; the final image has no compilers or build tools. (setup; confirmed commit 862a509)
- Run as a non-root user. (setup; confirmed commit 862a509)
- Pin base images to a specific version tag (not `latest`). (setup; confirmed commit 862a509)
- Copy dependency files and install before copying source, for layer caching. (setup; confirmed commit 862a509)
- Every service in Compose has a `healthcheck`, and dependents use
  `depends_on: condition: service_healthy`. (setup; confirmed task 01)
- Keep a `.dockerignore` (exclude `.git`, `.env`, `node_modules`, caches, tests data). (setup; confirmed commit 862a509)
- Containers log to stdout/stderr only. (setup)
