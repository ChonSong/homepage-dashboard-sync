#!/usr/bin/env python3
"""
Homepage Dashboard Sync — generates Homepage YAML configs from live Docker
containers. No external dependencies (pure Python 3).
"""

import json
import os
import subprocess
import sys

HOMEPAGE_CONFIG = os.environ.get("HOMEPAGE_CONFIG", "/home/sean/docker/homepage/config")
HOST_IP = os.environ.get("HOST_IP", "192.168.1.103")

# Known container → service info
CONTAINER_MAP = {
    "hermes": {
        "name": "Hermes Agent",
        "icon": "https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/hermes.png",
        "desc": "AI Agent Core",
        "url": None,
    },
    "hermes-dashboard": {
        "name": "Hermes Dashboard",
        "icon": "https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/hermes.png",
        "desc": "Agent Dashboard UI",
        "url": f"http://{HOST_IP}:1331",
    },
    "hermes-element": {
        "name": "Chat (Cinny)",
        "icon": "https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/cinny.png",
        "desc": "Matrix Chat Client",
        "url": f"http://{HOST_IP}:8080",
    },
    "hermes-matrix": {
        "name": "Matrix Server (Conduit)",
        "icon": "https://cdn.jsdelivr.net/gh/walkxcode/dashboard-icons/png/matrix.png",
        "desc": "Matrix Homeserver",
        "url": f"http://{HOST_IP}:8008",
    },
    "homepage": None,  # skip self
}


def cmd(s):
    try:
        r = subprocess.run(s, shell=True, capture_output=True, text=True, timeout=15)
        return r.stdout.strip()
    except Exception:
        return ""


def get_containers():
    out = cmd("sg docker -c \"docker ps --format '{{.Names}}'\" 2>/dev/null")
    return [n.strip() for n in out.split("\n") if n.strip()] if out else []


def get_ports(name):
    out = cmd(
        f"sg docker -c \"docker inspect {name} --format '{{json .NetworkSettings.Ports}}'\" 2>/dev/null"
    )
    if not out:
        return []
    try:
        ports = json.loads(out)
        results = []
        for cport, bindings in (ports or {}).items():
            if bindings and bindings[0].get("HostPort"):
                host_p = bindings[0]["HostPort"]
                proto = cport.split("/")[1] if "/" in cport else "tcp"
                results.append((int(host_p) if host_p.isdigit() else 0, host_p, proto))
        return sorted(results)
    except (json.JSONDecodeError, TypeError):
        return []


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    print(f"  \u2713 {os.path.basename(path)}")
    return path


def append_indent(lines, indent, text, condition=True):
    if condition:
        lines.append(" " * indent + text)


def render_services(containers):
    lines = ["---", ""]

    # Infrastructure group
    lines.append("- Infrastructure:")
    for name in sorted(containers):
        m = CONTAINER_MAP.get(name)
        if m is None:
            continue
        label = m["name"]
        lines.append(f"    - {label}:")
        lines.append(f'        icon: {m["icon"]}')
        if m["url"]:
            lines.append(f'        href: {m["url"]}')
        lines.append(f'        description: {m["desc"]}')
        lines.append(f"        container: {name}")

    # Auto-discovered group (containers not in our map)
    unknown = [(n, get_ports(n)) for n in sorted(containers) if n not in CONTAINER_MAP]
    if unknown:
        lines.append("")
        lines.append("- Discovered:")
        for name, ports in unknown:
            display = name.capitalize()
            lines.append(f"    - {display}:")
            lines.append(f"        description: Docker container")
            lines.append(f"        container: {name}")
            if ports:
                # Filter out protocol-only ports or internal docker ports
                http_ports = [p for p in ports if p[2] == "tcp"]
                if http_ports:
                    lines.append(f"        href: http://{HOST_IP}:{http_ports[0][1]}")

    lines.append("")
    return "\n".join(lines)


def render_docker():
    return """---
docker:
  host: unix:///var/run/docker.sock
  stats: true
  statsPolling: 30000
"""


def render_widgets():
    return """---
- resources:
    cpu: true
    memory: true
    disk:
      - mount: /
        label: Root
        showErrors: true
    uptime: true

- search:
    provider: duckduckgo
    target: _blank
    focus: false

- datetime:
    text_size: xl
    format:
      time: h:mm A
      date: dddd, MMM D
"""


def render_settings():
    return """---
title: Home
language: en
layout:
  Infrastructure:
    style: row
    columns: 4
  Discovered:
    style: row
    columns: 4
color: slate
headerStyle: boxed
target: _blank
useEqualHeights: true
"""


def render_bookmarks():
    return """---
- Developer:
    - Github:
        - abbr: GH
          href: https://github.com/
    - Hermes Docs:
        - abbr: HD
          href: https://hermes-agent.nousresearch.com/docs

- Social:
    - Reddit:
        - abbr: RE
          href: https://reddit.com/

- Media:
    - YouTube:
        - abbr: YT
          href: https://youtube.com/
"""


def main():
    print("\U0001f50d Homepage Dashboard Sync")
    print(f"   Config: {HOMEPAGE_CONFIG}")
    print()

    containers = get_containers()
    cnames = ", ".join(containers) if containers else "none"
    print(f"\U0001f4e6 {len(containers)} container(s): {cnames}")
    print()

    print("\U0001f4c4 services.yaml")
    write(os.path.join(HOMEPAGE_CONFIG, "services.yaml"), render_services(containers))

    print("\n\U0001f433 docker.yaml")
    write(os.path.join(HOMEPAGE_CONFIG, "docker.yaml"), render_docker())

    print("\n\U0001f4ca widgets.yaml")
    write(os.path.join(HOMEPAGE_CONFIG, "widgets.yaml"), render_widgets())

    print("\n\u2699\ufe0f  settings.yaml")
    write(os.path.join(HOMEPAGE_CONFIG, "settings.yaml"), render_settings())

    print("\n\U0001f516 bookmarks.yaml")
    write(os.path.join(HOMEPAGE_CONFIG, "bookmarks.yaml"), render_bookmarks())

    print("\n\U0001f504 Restarting Homepage...")
    out = cmd("sg docker -c \"docker restart homepage\" 2>&1")
    if "homepage" in out:
        print("  \u2713 Homepage restarted")
    else:
        print(f"  \u26a0 {out}")

    print("\n\u2705 Done!  \u2192 http://localhost:3000")


if __name__ == "__main__":
    main()
