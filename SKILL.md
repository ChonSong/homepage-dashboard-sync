---
name: homepage-dashboard-sync
description: Auto-discover Docker containers and generate/update Homepage (gethomepage/homepage) config — services, widgets, Docker stats, system info, and optional Hermes agent telemetry
---

# Homepage Dashboard Sync

Keeps [Homepage](https://github.com/gethomepage/homepage) in sync with live infrastructure. Discovers running Docker containers, generates `services.yaml`, `docker.yaml`, `widgets.yaml`, and optionally adds Hermes agent status / system telemetry.

## When to Use

- First-time Homepage setup on a new host
- After adding/removing Docker containers
- Regular maintenance to keep the dashboard fresh
- Setting up observability widgets (resources, Docker stats, weather)

## Requirements

- Docker running with socket at `/var/run/docker.sock`
- Homepage container with config dir mounted at `HOMEPAGE_CONFIG` (default: `/home/sean/docker/homepage/config`)
- `curl` and `jq` installed inside the hermes container
- GitHub token in `gh` credential store for optional pushes

## Usage

Run the script to regenerate all config files and restart Homepage:

```bash
hermes skill homepage-dashboard-sync
```

Or from cron (recommended — daily sync):

```bash
hermes cron add --schedule "0 6 * * *" --skill homepage-dashboard-sync
```

## How It Works

1. **Scans running containers** via `sudo docker ps` — extracts names, images, ports, networks
2. **Generates `services.yaml`** — maps containers to homepage services with:
   - Detected exposed ports and URLs
   - Known service mappings (Conduit → matrix, Cinny → chat, Hermes → agent dashboard)
   - Proper icons and descriptions
3. **Generates `docker.yaml`** — enables per-container stats (CPU, memory, uptime)
4. **Generates `widgets.yaml`** — system resources, search bar, Docker stats
5. **Generates `settings.yaml`** — tab title, layout, theme, optional weather API
6. **Generates `bookmarks.yaml`** — useful links (GitHub, YouTube, Reddit)
7. **Reloads homepage** via `docker restart homepage`

## Telemetry Questions

The script supports optional Hermes agent telemetry widgets. Currently Homepage can show:
- **Docker container stats** for the hermes container (CPU/memory)
- **System resources** (host CPU, memory, disk)
- **Custom info widgets** via a JSON endpoint

To add Hermes-specific telemetry (last job run, agent uptime, skill stats), the Hermes agent would need to expose a lightweight HTTP endpoint that Homepage can scrape. Two approaches:

### Option A: Hermes Status Endpoint (Recommended)
Add a small HTTP server to Hermes that returns JSON:
```json
{"agent": "hermes", "uptime": "12h", "jobs_today": 47, "memory_mb": 128}
```
Then add an `info` type custom widget in homepage's `services.yaml`.

### Option B: Cron + File Widget
A cron job writes status to a JSON file, homepage reads it via custom widget.

## Container Mappings

| Container | Label | URL | Icon |
|-----------|-------|-----|------|
| hermes | Hermes Agent | — | generic |
| hermes-dashboard | Hermes Dashboard | http://192.168.1.103:1331 | generic |
| hermes-element | Chat (Cinny) | http://192.168.1.103:8080 | chat |
| hermes-matrix | Matrix (Conduit) | http://192.168.1.103:8008 | server |
| homepage | — | (self, excluded) | — |

## Files Generated

All written to `$HOMEPAGE_CONFIG/`:

- `services.yaml` — service groups and links
- `docker.yaml` — Docker integration config
- `widgets.yaml` — info widgets
- `settings.yaml` — global settings
- `bookmarks.yaml` — bookmark groups

## Troubleshooting

- **Homepage doesn't reflect changes** → `docker restart homepage`
- **Docker socket permission denied** → ensure `sudo` works for `docker ps`
- **Missing container icons** → check Homepage docs for icon names
- **Port not detected** → manually add to services.yaml if container exposes non-standard ports
