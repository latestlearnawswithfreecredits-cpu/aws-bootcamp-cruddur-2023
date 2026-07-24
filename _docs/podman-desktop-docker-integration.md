# Viewing Docker Desktop Containers in Podman Desktop

## Overview

You can use **Podman Desktop** as a UI to view and manage containers that are running in **Docker Desktop**. Podman Desktop automatically detects Docker's socket and displays those containers — no migration or duplication needed.

## How It Works

```
┌─────────────────────────────────────────────────────────┐
│                    Your Machine                          │
│                                                         │
│  ┌─────────────────┐       ┌──────────────────────┐    │
│  │  Docker Desktop  │       │   Podman Desktop     │    │
│  │  (runtime)       │       │   (UI / viewer)      │    │
│  │                  │       │                      │    │
│  │  ✓ backend-flask │◄──────│  Connects to Docker  │    │
│  │  ✓ frontend      │ sock  │  socket and displays │    │
│  │  ✓ postgres      │       │  all containers      │    │
│  │  ✓ dynamodb      │       │                      │    │
│  │  ✓ xray-daemon   │       │                      │    │
│  └─────────────────┘       └──────────────────────┘    │
│         │                                               │
│         ▼                                               │
│  Docker Socket:                                         │
│  ~/.docker/run/docker.sock                              │
└─────────────────────────────────────────────────────────┘
```

## Why This Works

Podman Desktop supports multiple container "providers". When it detects Docker Desktop is installed, it automatically connects to Docker's API socket and shows those containers alongside any Podman containers.

- **Docker CLI context:** `desktop-linux` (active)
- **Docker socket:** `~/.docker/run/docker.sock`
- **Podman machine:** running but not used as the primary runtime

## Step-by-Step Setup

### Step 1: Ensure Docker Desktop Is Running

Docker Desktop must be running for Podman Desktop to see its containers.

### Step 2: Open Podman Desktop

Open Podman Desktop — it should automatically detect Docker Desktop and show containers under a "Docker" provider section.

### Step 3: Verify Docker CLI Context

Make sure the `docker` CLI points to Docker Desktop:

```bash
docker context use desktop-linux
```

Verify:
```bash
docker context ls
```

Expected output (note the `*` on `desktop-linux`):
```
NAME              DESCRIPTION                               DOCKER ENDPOINT
default           Current DOCKER_HOST based configuration   unix:///var/run/docker.sock
desktop-linux *   Docker Desktop                            unix://~/.docker/run/docker.sock
podman            Podman                                    unix:///var/folders/.../podman-machine-default-api.sock
```

### Step 4: Start Containers (Docker Desktop)

```bash
cd aws-bootcamp-cruddur-2023
docker compose -f docker-compose.yaml up -d backend-flask frontend-react-js dynamodb-local postgres xray-daemon
```

These containers will appear in both Docker Desktop and Podman Desktop.

## Important Notes

- **Do NOT switch context to `podman`** unless you intentionally want to run containers in Podman's runtime
- Containers are only running in one place (Docker Desktop) — Podman Desktop is just a viewer
- If you accidentally switch context: `docker context use desktop-linux`
- Both Docker Desktop and Podman Desktop can coexist without conflicts

## Troubleshooting

### Containers not showing in Podman Desktop

1. Ensure Docker Desktop is running
2. In Podman Desktop, go to **Settings → Resources** and check that the Docker provider is detected
3. Restart Podman Desktop if needed

### Port conflicts

If both Docker Desktop and Podman machine try to use the same ports, you'll get bind errors. Since we're only using Docker Desktop as the runtime, this shouldn't happen. If it does:

```bash
podman machine stop
```

### Checking which context is active

```bash
docker context ls | grep "*"
```

Should show `desktop-linux *`.
