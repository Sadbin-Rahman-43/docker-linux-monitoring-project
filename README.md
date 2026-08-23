# Dockerized Service Monitoring Dashboard

A small, self-contained reference project that demonstrates a two-service Docker
Compose application: an NGINX front-end that renders a real-time monitoring
dashboard and a dependency-free Python HTTP service that exposes host metrics
over a JSON API. Both services communicate over a user-defined Docker network
using DNS-based service discovery, and the metrics collector persists its latest
status payload to a named Docker volume.

The repository is intended as a clean, readable example of container networking,
image building, declarative orchestration, and persistent storage with Docker
and Docker Compose.

---

## Table of contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation and usage](#installation-and-usage)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Docker networking](#docker-networking)
- [Persistent storage](#persistent-storage)
- [Monitoring and troubleshooting](#monitoring-and-troubleshooting)
- [Verification](#verification)
- [Security considerations](#security-considerations)
- [Cleanup](#cleanup)
- [Future improvements](#future-improvements)
- [References](#references)

---

## Overview

The application is composed of two services managed by Docker Compose:

1. **Dashboard** — a static single-page application served by NGINX on container
   port `80`, published on host port `9090`. It renders metric cards and a raw
   JSON view of the collector's response.
2. **Metrics collector** — a dependency-free Python HTTP service listening on
   container port `6000`. It exposes health, status, and metrics endpoints and
   writes the latest status payload to `/data/status.json` inside a Docker
   named volume.

The dashboard calls `/api/status` on its own origin. NGINX forwards that path
to the collector using Docker DNS, so the dashboard never depends on a
hard-coded container IP.

---

## Features

- Two-service architecture defined declaratively in a single Compose file.
- NGINX reverse proxy that forwards `/api/*` to the Python collector.
- Docker DNS-based service discovery (`collector:6000`) instead of hard-coded
  container IPs.
- Persistent storage of the latest metrics payload in a named Docker volume.
- Custom images built from minimal Alpine bases (NGINX) and `python:3.12-alpine`.
- Restart policy (`unless-stopped`) for both services.
- JSON API with `/health`, `/status`, and `/metrics` endpoints.
- No third-party Python dependencies; the collector uses only the standard
  library.

---

## Architecture

### Request flow

```
Browser
   |  http://<host>:9090
   v
+--------------------------+
|  dashboard container     |
|  NGINX :80               |
|                          |
|  /          -> static    |
|  /api/      -> proxy     |
+--------------+-----------+
               |  http://collector:6000/   (Docker DNS)
               v
+--------------------------+
|  collector container     |
|  Python HTTP :6000       |
|  /health, /status,       |
|  /metrics                |
+--------------+-----------+
               |  writes status.json
               v
+--------------------------+
|  named volume            |
|  collector-data          |
|  mounted at /data        |
+--------------------------+
```

### Mermaid diagram

```mermaid
flowchart LR
    Browser["Browser"] -->|":9090"| Dashboard["dashboard\n(NGINX :80)"]
    Dashboard -->|"collector:6000\n(Docker DNS)"| Collector["collector\n(Python :6000)"]
    Collector -->|"/data/status.json"| Volume[("named volume\ncollector-data")]
```

### Components

| Component        | Image                         | Container port | Host port | Purpose                                   |
| ---------------- | ----------------------------- | -------------: | --------: | ----------------------------------------- |
| `dashboard`      | `docker-monitoring/dashboard` |             80 |      9090 | Serves the dashboard and proxies `/api/*` |
| `collector`      | `docker-monitoring/collector` |           6000 |      6000 | Exposes `/health`, `/status`, `/metrics`  |
| `monitoring-net` | Docker bridge network         |              - |         - | Provides DNS-based service discovery      |
| `collector-data` | Docker named volume           |              - |         - | Persists `/data/status.json`              |

---

## Technology stack

- **NGINX 1.27 (Alpine)** — static asset serving and reverse proxy.
- **Python 3.12 (Alpine)** — collector HTTP service, standard library only.
- **Docker** — container runtime.
- **Docker Compose v2** — multi-service orchestration.
- **HTML, CSS, vanilla JavaScript** — dashboard front-end.

---

## Project structure

```text
docker-project/
|-- compose.yaml
|-- README.md
|-- .gitignore
|-- dashboard/
|   |-- Dockerfile
|   |-- .dockerignore
|   |-- nginx.conf
|   `-- public/
|       |-- index.html
|       |-- css/
|       |   `-- styles.css
|       `-- js/
|           `-- dashboard.js
|-- collector/
|   |-- Dockerfile
|   |-- .dockerignore
|   `-- application.py
`-- evidence/
    `-- screenshots/
```

---

## Prerequisites

- A Linux host with kernel support for modern Docker features.
- **Docker Engine 24+** with the Compose v2 plugin.
- The ability to bind to host ports `9090` and `6000`.
- Optional: a browser to view the dashboard.

Verify your environment:

```bash
docker --version
docker compose version
```

---

## Installation and usage

Clone the repository and start the stack from the project root:

```bash
git clone <your-repository-url> docker-project
cd docker-project
docker compose build --no-cache
docker compose up -d
```

Once the stack is running:

- Dashboard: <http://localhost:9090>
- Collector (direct): <http://localhost:6000/status>

Stop the stack without removing data:

```bash
docker compose stop
```

Rebuild after changing configuration or source files:

```bash
docker compose up -d --build
```

---

## Configuration

All configuration is declared in `compose.yaml`.

### Services

| Field                  | Value                                |
| ---------------------- | ------------------------------------ |
| `collector.image`      | `docker-monitoring/collector:latest` |
| `collector.ports`      | `6000:6000`                          |
| `collector.volumes`    | `collector-data:/data`               |
| `dashboard.image`      | `docker-monitoring/dashboard:latest` |
| `dashboard.ports`      | `9090:80`                            |
| `dashboard.depends_on` | `collector`                          |

### Environment variables

| Variable   | Service     | Default | Description                              |
| ---------- | ----------- | ------- | ---------------------------------------- |
| `DATA_DIR` | `collector` | `/data` | Directory where `status.json` is written |

### NGINX proxy

`dashboard/nginx.conf` defines a single upstream and forwards requests
under `/api/` to `http://collector:6000/`. The trailing slash in
`proxy_pass` is important: it rewrites the path so that `/api/status`
reaches the collector as `/status`.

### Custom image names and tags

The default image names are `docker-monitoring/dashboard:latest` and
`docker-monitoring/collector:latest`. Edit `compose.yaml` to publish under
your own namespace, for example `ghcr.io/<user>/dashboard:1.0.0`.

---

## API reference

All endpoints return JSON. The collector listens on container port `6000`.

### `GET /health`

Lightweight liveness probe.

```json
{
  "status": "healthy",
  "service": "metrics-collector"
}
```

### `GET /status`

Returns the current host snapshot and persists it to
`/data/status.json`.

```json
{
  "service": "metrics-collector",
  "status": "ok",
  "hostname": "...",
  "platform": "...",
  "python_version": "3.12.x",
  "process_id": 7,
  "load_average": {
    "1m": 0.0,
    "5m": 0.0,
    "15m": 0.0
  },
  "timestamp_utc": "2026-01-01T00:00:00+00:00"
}
```

### `GET /metrics`

Same snapshot as `/status`, wrapped in a `metrics` object.

```json
{
  "metrics": { "...same fields as /status..." }
}
```

### Unknown paths

Any other path returns `404` with a JSON error body listing the available
endpoints.

---

## Docker networking

Both services attach to a user-defined bridge network named `monitoring-net`.
On user-defined networks, Docker runs an embedded DNS resolver that resolves
service names (the `container_name` by default, or the Compose service name)
to container IPs.

The dashboard's NGINX configuration uses the hostname `collector`:

```nginx
location /api/ {
    proxy_pass http://collector:6000/;
}
```

Because Compose automatically creates and joins both services to
`monitoring-net`, the hostname `collector` resolves to the collector
container's current IP. If the collector is recreated and receives a new IP,
no configuration change is required.

Inspect the network:

```bash
docker network inspect monitoring-net
```

---

## Persistent storage

The collector writes `/data/status.json` inside the container. The directory
is backed by the named volume `collector-data`, which is managed by Docker
and survives container recreation.

Inspect the volume:

```bash
docker volume inspect collector-data
```

Read the persisted file from a temporary container without starting the
collector:

```bash
docker run --rm -v collector-data:/data alpine:3.20 \
  sh -c 'ls -l /data && cat /data/status.json'
```

Removing the volume also removes the data. See [Cleanup](#cleanup).

---

## Monitoring and troubleshooting

Inspect the running stack:

```bash
docker compose ps
docker compose logs --tail=100 dashboard
docker compose logs --tail=100 collector
docker stats --no-stream
```

Confirm host port bindings:

```bash
ss -tulnp | grep -E ':(6000|9090)'
```

Common issues:

- **Service exits immediately.** Inspect its logs with
  `docker compose logs <service>`. A Python traceback points to a problem in
  `collector/application.py`; an NGINX error points to `dashboard/nginx.conf`.
- **Port already in use.** `ss -tulnp` reveals the conflicting process. Stop
  it or change the host-side port in `compose.yaml`.
- **Dashboard reports "Collector unavailable".** Verify both containers are
  on `monitoring-net` with `docker network inspect monitoring-net`, and test
  the collector directly with `curl http://localhost:6000/status`.
- **Proxy returns 404.** Confirm that `proxy_pass` in `dashboard/nginx.conf`
  ends with a trailing slash and points to `http://collector:6000/`.
- **Persistent file missing.** Confirm `collector-data` exists with
  `docker volume ls` and that the collector was reached at least once
  (`/status` writes the file).

---

## Verification

After `docker compose up -d`, run the following to confirm the stack is
healthy:

```bash
# Compose services
docker compose ps

# Direct collector endpoints
curl -fsS -i http://localhost:6000/health
curl -fsS -i http://localhost:6000/status
curl -fsS -i http://localhost:6000/metrics

# Dashboard origin and NGINX proxy path
curl -fsS -I http://localhost:9090
curl -fsS http://localhost:9090/api/status

# Network and volume
docker network inspect monitoring-net
docker volume inspect collector-data

# Persisted file
docker run --rm -v collector-data:/data alpine:3.20 \
  sh -c 'ls -l /data && cat /data/status.json'
```

The dashboard at `http://localhost:9090` should display **Collector reachable**
with a green status indicator and populated metric cards.

### Restart policy

Both services use `restart: unless-stopped`. Docker restarts them
automatically after a process crash or a Docker daemon restart, but does not
restart a service that the operator stopped explicitly with
`docker compose stop`.

```bash
docker compose restart collector
docker compose ps
```

---

## Security considerations

- The collector exposes host-identifying information (hostname, platform,
  Python version, process ID, load average). Treat the endpoints as
  internal-only and avoid publishing them on the public internet.
- The dashboard binds on host port `9090`. Restrict access at the host
  firewall or place the stack behind a reverse proxy with TLS termination
  when exposing it beyond localhost.
- No authentication is implemented. Add an authenticating reverse proxy in
  front of NGINX if the dashboard needs to be reachable from untrusted
  networks.
- The Alpine images are intentionally minimal, but they should still be
  rebuilt periodically to pick up upstream security patches.
- Do not commit secrets, tokens, or private keys to the repository. The
  provided `.gitignore` excludes common secret and editor files.

---

## Cleanup

Stop and remove containers, networks, and the default Compose network,
but keep the named volume:

```bash
docker compose down
```

Stop, remove containers, **and delete the named volume** (this deletes
the persisted `status.json`):

```bash
docker compose down -v
```

Remove the locally built images:

```bash
docker image rm docker-monitoring/dashboard:latest
docker image rm docker-monitoring/collector:latest
```

---

## Future improvements

- Add structured JSON logging and request tracing across both services.
- Add a Prometheus exporter format on `/metrics` for native scrape support.
- Add a small Makefile or shell script that wraps build, up, logs, and down.
- Add a CI workflow that builds both images, runs the collector unit smoke
  test, and (optionally) publishes images to a registry.
- Add a TLS-enabled reverse proxy in front of the dashboard for production
  use.
- Replace the polling loop with Server-Sent Events for live updates.

---

## References

- [Docker Engine networking](https://docs.docker.com/engine/network/)
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/)
- [Docker Compose specification](https://docs.docker.com/compose/compose-file/)
- [Dockerfile reference](https://docs.docker.com/engine/reference/builder/)
- [Official NGINX Docker image](https://hub.docker.com/_/nginx)
- [NGINX `proxy_pass` documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass)
- [Python `http.server` module](https://docs.python.org/3/library/http.server.html)
