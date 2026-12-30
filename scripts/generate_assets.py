#!/usr/bin/env python3
"""Generate animated dual-theme SVG assets for the The-darknova GitHub profile.

Uses only the Python standard library. Authenticates via GITHUB_TOKEN or
`gh auth token` and queries strictly PUBLIC non-fork repositories.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any

LOGIN = os.environ.get("GITHUB_USER", "The-darknova")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "generated"

GRAPHQL_URL = "https://api.github.com/graphql"

FONT_SANS = "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#070913",
        "bg_alt": "#0b1021",
        "card": "#0d1326",
        "card_soft": "#111936",
        "border": "#1e293b",
        "border_glow": "#334155",
        "text": "#f1f5f9",
        "text_muted": "#94a3b8",
        "text_dim": "#64748b",
        "cyan": "#22d3ee",
        "violet": "#a855f7",
        "magenta": "#ec4899",
        "emerald": "#10b981",
        "amber": "#f59e0b",
        "indigo": "#6366f1",
        "pill_bg": "#111827",
        "pill_border": "#26334d",
        "grid_dot": "#1e293b",
        "track": "#172038",
        "shadow_opacity": "0.45",
        "badge_text": "#e2e8f0",
    },
    "light": {
        "bg": "#f8fafc",
        "bg_alt": "#f1f5f9",
        "card": "#ffffff",
        "card_soft": "#f8fafc",
        "border": "#e2e8f0",
        "border_glow": "#cbd5e1",
        "text": "#0f172a",
        "text_muted": "#475569",
        "text_dim": "#64748b",
        "cyan": "#0891b2",
        "violet": "#6d28d9",
        "magenta": "#db2777",
        "emerald": "#059669",
        "amber": "#d97706",
        "indigo": "#4f46e5",
        "pill_bg": "#f1f5f9",
        "pill_border": "#cbd5e1",
        "grid_dot": "#cbd5e1",
        "track": "#e2e8f0",
        "shadow_opacity": "0.10",
        "badge_text": "#1e293b",
    },
}

LANG_COLORS: dict[str, str] = {
    "Rust": "#f97316",
    "Go": "#06b6d4",
    "TypeScript": "#3b82f6",
    "Python": "#eab308",
    "Shell": "#10b981",
    "JavaScript": "#facc15",
    "QML": "#a855f7",
    "PowerShell": "#38bdf8",
    "Nix": "#7c3aed",
    "HTML": "#f43f5e",
    "CSS": "#ec4899",
    "Java": "#ea580c",
    "PHP": "#8b5cf6",
    "C": "#94a3b8",
    "C++": "#ec4899",
    "Dockerfile": "#0ea5e9",
}

FEATURED_PROJECTS: list[dict[str, Any]] = [
    {
        "slug": "aegis-fleetscope",
        "repo": "aegis-fleetscope",
        "tag": "CLOUD SECURITY",
        "accent": "cyan",
        "fallback_lang": "Rust",
        "title": "Aegis FleetScope",
        "lines": [
            "Cloud-native compliance & security platform for Linux,",
            "containers & K8s (OpenSCAP + Trivy, mTLS, remediation).",
        ],
    },
    {
        "slug": "vesper",
        "repo": "vesper",
        "tag": "MULTI-AGENT",
        "accent": "violet",
        "fallback_lang": "TypeScript",
        "title": "Vesper",
        "lines": [
            "Self-hosted multi-agent repository orchestration",
            "service with human-in-the-loop Kanban dashboard.",
        ],
    },
    {
        "slug": "agent-cortex",
        "repo": "agent-cortex",
        "tag": "AI INFRA",
        "accent": "magenta",
        "fallback_lang": "Go",
        "title": "Agent Cortex",
        "lines": [
            "Local-first shared knowledge factory, zero-exposure",
            "secrets broker & multi-PC sync CLI for AI agents.",
        ],
    },
    {
        "slug": "portly",
        "repo": "portly",
        "tag": "SYSTEMS / GUI",
        "accent": "emerald",
        "fallback_lang": "Rust",
        "title": "Portly",
        "lines": [
            "Cross-platform port and process manager with",
            "unified CLI and Tauri v2 desktop interface.",
        ],
    },
    {
        "slug": "tcc-ipnet",
        "repo": "tcc-ipnet",
        "tag": "SOC & K8S LAB",
        "accent": "indigo",
        "fallback_lang": "Go",
        "title": "TCC IPNet",
        "lines": [
            "SOC incident response lab: memory forensics, K8s",
            "pivot simulation, containment & Kyverno policies.",
        ],
    },
    {
        "slug": "nova-arch",
        "repo": "nova-arch",
        "tag": "CUSTOM LINUX",
        "accent": "cyan",
        "fallback_lang": "QML",
        "title": "Nova Arch",
        "lines": [
            "Lean custom Arch Linux live, rescue & guided ISO",
            "with LUKS2, Btrfs/Snapper & Hyprland presets.",
        ],
    },
]

STACK_PILLARS: list[dict[str, Any]] = [
    {
        "title": "CLOUD & INFRA",
        "accent": "cyan",
        "items": [
            "Kubernetes",
            "Docker",
            "Arch Linux",
            "Nix",
            "KVM / libvirt",
            "Terraform",
            "Ansible",
            "Nginx",
            "NATS",
        ],
    },
    {
        "title": "CYBERSECURITY & SOC",
        "accent": "magenta",
        "items": [
            "Wazuh SIEM",
            "Kyverno",
            "OpenSCAP",
            "Trivy",
            "Tenable.sc",
            "CIS Hardening",
            "Forensics",
            "Zero Trust",
        ],
    },
    {
        "title": "SYSTEMS & LANGUAGES",
        "accent": "violet",
        "items": [
            "Rust",
            "Go",
            "Python",
            "TypeScript",
            "Bash / Zsh",
            "PowerShell",
            "TimescaleDB",
            "QML",
        ],
    },
    {
        "title": "AGENTIC & FULL-STACK",
        "accent": "emerald",
        "items": [
            "Multi-Agent Ops",
            "MCP",
            "React / Next.js",
            "Hono",
            "Tauri v2",
            "FastAPI",
            "SQLite",
            "Bun / Vite",
        ],
    },
]

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    bio
    followers {
      totalCount
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      privacy: PUBLIC
      isFork: false
      orderBy: { field: PUSHED_AT, direction: DESC }
    ) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        pushedAt
        isArchived
        primaryLanguage {
          name
          color
        }
        languages(first: 8, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def get_token() -> str:
    for env_name in ("GITHUB_TOKEN", "PROFILE_TOKEN", "GH_TOKEN"):
        token = os.environ.get(env_name, "").strip()
        if token:
            return token
    try:
        out = subprocess.check_output(["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL)
        token = out.strip()
        if token:
            return token
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    raise RuntimeError("No GitHub token found. Set GITHUB_TOKEN or authenticate with `gh auth login`.")


def fetch_github_data(token: str, login: str) -> dict[str, Any]:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "the-darknova-profile-generator/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {body[:400]}") from exc
    if "errors" in data and not data.get("data"):
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    user = (data.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"User {login!r} not found in GitHub GraphQL response.")
    return user


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int]:
    """Return (current_streak, longest_streak) from sorted contributionDays."""
    if not days:
        return 0, 0
    longest = 0
    run = 0
    for day in days:
        if day["contributionCount"] > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    current = 0
    idx = len(days) - 1
    # Allow today to be 0 if yesterday has activity (in-progress day).
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1
    return current, longest


def format_pushed(iso_str: str | None) -> str:
    if not iso_str:
        return "Active"
    try:
        parsed = dt.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return parsed.strftime("%b %Y")
    except ValueError:
        return "Active"


def aggregate_metrics(user: dict[str, Any]) -> dict[str, Any]:
    repos_node = user["repositories"]
    repo_list = [r for r in (repos_node.get("nodes") or []) if r]
    repo_map = {r["name"]: r for r in repo_list}

    total_stars = sum(int(r.get("stargazerCount") or 0) for r in repo_list)
    total_forks = sum(int(r.get("forkCount") or 0) for r in repo_list)
    public_repo_count = int(repos_node.get("totalCount") or len(repo_list))

    # Aggregate language bytes across public non-fork non-archived repositories.
    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in repo_list:
        if repo.get("isArchived"):
            continue
        edges = ((repo.get("languages") or {}).get("edges")) or []
        for edge in edges:
            node = edge.get("node") or {}
            name = node.get("name")
            size = int(edge.get("size") or 0)
            if not name or size <= 0:
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + size
            if node.get("color"):
                lang_colors[name] = node["color"]

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
    languages = [
        {
            "name": name,
            "pct": (size / total_bytes) * 100.0,
            "color": LANG_COLORS.get(name) or lang_colors.get(name) or "#64748b",
        }
        for name, size in top_langs
    ]

    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    weeks = cal.get("weeks") or []
    all_days = [d for w in weeks for d in (w.get("contributionDays") or [])]
    current_streak, longest_streak = compute_streaks(all_days)

    weekly_totals = [sum(int(d["contributionCount"]) for d in (w.get("contributionDays") or [])) for w in weeks]
    recent_16_weeks = weekly_totals[-16:] if len(weekly_totals) >= 16 else weekly_totals

    return {
        "name": user.get("name") or "Thedarknova",
        "login": user.get("login") or LOGIN,
        "bio": user.get("bio")
        or "An IT Engineer fueled by caffeine who traded peace of mind for a passion for Cloud, Systems, and Cybersecurity.",
        "followers": int((user.get("followers") or {}).get("totalCount") or 0),
        "public_repos": public_repo_count,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "total_contributions": int(cal.get("totalContributions") or 0),
        "commits": int(contrib.get("totalCommitContributions") or 0),
        "prs": int(contrib.get("totalPullRequestContributions") or 0),
        "issues": int(contrib.get("totalIssueContributions") or 0),
        "repos_created": int(contrib.get("totalRepositoryContributions") or 0),
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "recent_weeks": recent_16_weeks,
        "all_weeks": weeks,
        "languages": languages,
        "repo_map": repo_map,
        "synced_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def wrap_bio(bio: str, max_chars: int = 62) -> list[str]:
    words = bio.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        candidate = f"{cur} {w}".strip()
        if len(candidate) <= max_chars:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:2]


def render_hero(metrics: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"
    bio_lines = wrap_bio(metrics["bio"], 64)
    bio_svg = "\n    ".join(
        f'<text x="72" y="{236 + i * 24}" font-family="{FONT_SANS}" font-size="15.5" fill="{t["text_muted"]}" font-weight="400">{esc(line)}</text>'
        for i, line in enumerate(bio_lines)
    )

    # Subtle drifting starfield particles (pure SVG + CSS animations).
    stars = [
        (84, 52, 1.4, "0s", "4.2s", t["cyan"]),
        (210, 38, 1.1, "1.1s", "5.1s", t["violet"]),
        (430, 56, 1.3, "0.6s", "3.9s", t["magenta"]),
        (615, 42, 1.2, "2.0s", "4.8s", t["cyan"]),
        (745, 78, 1.5, "0.4s", "4.4s", t["violet"]),
        (830, 290, 1.2, "1.5s", "5.0s", t["magenta"]),
        (540, 298, 1.1, "0.8s", "4.6s", t["cyan"]),
        (165, 292, 1.3, "1.9s", "5.4s", t["emerald"]),
        (1135, 62, 1.6, "0.3s", "4.1s", t["cyan"]),
        (1152, 268, 1.4, "1.4s", "4.9s", t["magenta"]),
        (890, 48, 1.2, "2.3s", "4.5s", t["emerald"]),
        (1060, 286, 1.3, "0.9s", "5.2s", t["violet"]),
    ]
    star_opacity = "0.85" if is_dark else "0.50"
    star_svg = "\n    ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" opacity="{star_opacity}">'
        f'<animate attributeName="opacity" values="0.2;{star_opacity};0.2" dur="{dur}" begin="{delay}" repeatCount="indefinite"/>'
        f"</circle>"
        for x, y, r, delay, dur, col in stars
    )

    # Orbital supernova motif centered on the right.
    cx, cy = 975, 168
    glow_op = "0.42" if is_dark else "0.22"
    grid_op = "0.22" if is_dark else "0.35"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="340" viewBox="0 0 1200 340" role="img" aria-label="Thedarknova Hero Banner">
  <defs>
    <linearGradient id="bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="52%" stop-color="{t['bg_alt']}"/>
      <stop offset="100%" stop-color="{t['bg']}"/>
    </linearGradient>
    <linearGradient id="title-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}"/>
      <stop offset="48%" stop-color="{t['violet']}"/>
      <stop offset="100%" stop-color="{t['magenta']}"/>
    </linearGradient>
    <linearGradient id="aurora-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="0"/>
      <stop offset="28%" stop-color="{t['cyan']}" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="{t['violet']}" stop-opacity="0.85"/>
      <stop offset="82%" stop-color="{t['magenta']}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{t['magenta']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="nova-glow-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="{glow_op}"/>
      <stop offset="38%" stop-color="{t['violet']}" stop-opacity="{float(glow_op) * 0.72:.2f}"/>
      <stop offset="72%" stop-color="{t['magenta']}" stop-opacity="{float(glow_op) * 0.25:.2f}"/>
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="left-glow-{theme_name}" cx="15%" cy="22%" r="48%">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="{float(glow_op) * 0.45:.2f}"/>
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dots-{theme_name}" x="0" y="0" width="28" height="28" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="{grid_op}"/>
    </pattern>
    <clipPath id="hero-clip-{theme_name}">
      <rect x="0" y="0" width="1200" height="340" rx="20"/>
    </clipPath>
  </defs>
  <style>
    @keyframes spinCW {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spinCCW {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes pulseCore {{
      0%, 100% {{ transform: scale(1); opacity: 0.92; }}
      50% {{ transform: scale(1.12); opacity: 1; }}
    }}
    @keyframes blinkCursor {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes driftRibbon {{
      0%, 100% {{ transform: translateX(-18px); opacity: 0.55; }}
      50% {{ transform: translateX(18px); opacity: 0.95; }}
    }}
    @keyframes livePulse {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.45; transform: scale(1.35); }}
    }}
    .orbit-1 {{ transform-origin: {cx}px {cy}px; animation: spinCW 26s linear infinite; }}
    .orbit-2 {{ transform-origin: {cx}px {cy}px; animation: spinCCW 18s linear infinite; }}
    .orbit-3 {{ transform-origin: {cx}px {cy}px; animation: spinCW 38s linear infinite; }}
    .core {{ transform-origin: {cx}px {cy}px; animation: pulseCore 4.2s ease-in-out infinite; }}
    .cursor {{ animation: blinkCursor 1.1s steps(1) infinite; }}
    .ribbon {{ animation: driftRibbon 8s ease-in-out infinite; }}
    .live-dot {{ transform-origin: 90px 64px; animation: livePulse 2.4s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#hero-clip-{theme_name})">
    <rect width="1200" height="340" rx="20" fill="url(#bg-{theme_name})"/>
    <rect width="1200" height="340" fill="url(#dots-{theme_name})"/>
    <rect width="1200" height="340" fill="url(#left-glow-{theme_name})"/>
    <circle cx="{cx}" cy="{cy}" r="185" fill="url(#nova-glow-{theme_name})"/>

    <!-- Flowing Aurora Ribbon -->
    <g class="ribbon">
      <path d="M -40 288 Q 220 232 490 278 T 1040 250 T 1260 274 L 1260 350 L -40 350 Z" fill="url(#aurora-{theme_name})" opacity="0.10"/>
      <path d="M -40 296 Q 280 250 560 290 T 1080 264 T 1260 284" fill="none" stroke="url(#aurora-{theme_name})" stroke-width="2" opacity="0.55"/>
    </g>

    <!-- Drifting Starfield -->
    {star_svg}

    <!-- Orbital Supernova Motif -->
    <g>
      <circle cx="{cx}" cy="{cy}" r="126" fill="none" stroke="{t['border_glow']}" stroke-width="1" stroke-dasharray="3 7" opacity="0.65"/>
      <g class="orbit-3">
        <ellipse cx="{cx}" cy="{cy}" rx="122" ry="52" transform="rotate(-24 {cx} {cy})" fill="none" stroke="{t['cyan']}" stroke-width="1.4" opacity="0.52"/>
        <circle cx="{cx + 111}" cy="{cy - 50}" r="4" fill="{t['cyan']}"/>
        <circle cx="{cx - 111}" cy="{cy + 50}" r="3" fill="{t['magenta']}"/>
      </g>
      <g class="orbit-1">
        <ellipse cx="{cx}" cy="{cy}" rx="98" ry="42" transform="rotate(32 {cx} {cy})" fill="none" stroke="{t['violet']}" stroke-width="1.6" opacity="0.68"/>
        <circle cx="{cx + 83}" cy="{cy + 52}" r="4.5" fill="{t['violet']}"/>
      </g>
      <g class="orbit-2">
        <ellipse cx="{cx}" cy="{cy}" rx="68" ry="68" fill="none" stroke="{t['magenta']}" stroke-width="1.2" stroke-dasharray="14 8" opacity="0.55"/>
        <circle cx="{cx}" cy="{cy - 68}" r="3.5" fill="{t['emerald']}"/>
      </g>
      <g class="core">
        <circle cx="{cx}" cy="{cy}" r="30" fill="url(#title-{theme_name})" opacity="0.22"/>
        <circle cx="{cx}" cy="{cy}" r="19" fill="{t['card']}" stroke="url(#title-{theme_name})" stroke-width="2.5"/>
        <path d="M {cx} {cy - 11} L {cx + 3.2} {cy - 3.2} L {cx + 11} {cy} L {cx + 3.2} {cy + 3.2} L {cx} {cy + 11} L {cx - 3.2} {cy + 3.2} L {cx - 11} {cy} L {cx - 3.2} {cy - 3.2} Z" fill="url(#title-{theme_name})"/>
      </g>
    </g>

    <!-- Status Pill -->
    <rect x="72" y="48" width="234" height="32" rx="16" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1.2"/>
    <circle class="live-dot" cx="90" cy="64" r="4.5" fill="{t['emerald']}"/>
    <text x="104" y="68.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" letter-spacing="0.9" fill="{t['emerald']}">ONLINE</text>
    <text x="158" y="68.5" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text_dim']}">|</text>
    <text x="172" y="68.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="500" letter-spacing="0.5" fill="{t['text_muted']}">@The-darknova</text>

    <!-- Main Title -->
    <text x="72" y="148" font-family="{FONT_SANS}" font-size="60" font-weight="800" letter-spacing="-1.6" fill="url(#title-{theme_name})">{esc(metrics['name'])}</text>

    <!-- Subtitle -->
    <text x="74" y="182" font-family="{FONT_MONO}" font-size="14.5" font-weight="600" letter-spacing="0.8" fill="{t['text']}">Cloud  <tspan fill="{t['cyan']}">&#8226;</tspan>  Systems  <tspan fill="{t['violet']}">&#8226;</tspan>  Cybersecurity  <tspan fill="{t['magenta']}">&#8226;</tspan>  Agentic Engineering</text>

    <!-- Terminal Prompt Line -->
    <text x="74" y="210" font-family="{FONT_MONO}" font-size="12.5" fill="{t['cyan']}">$&gt;</text>
    <text x="96" y="210" font-family="{FONT_MONO}" font-size="12.5" fill="{t['text_dim']}">telemetry.sync --scope=public --mode=autonomous --status=nominal</text>
    <rect class="cursor" x="586" y="198" width="7.5" height="14" rx="1.5" fill="{t['magenta']}"/>

    <!-- Bio -->
    {bio_svg}

    <!-- Subtle Top Accent Line -->
    <rect x="0" y="0" width="1200" height="3.5" fill="url(#title-{theme_name})"/>
  </g>
  <rect x="0.75" y="0.75" width="1198.5" height="338.5" rx="20" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
"""


def build_sparkline_paths(values: list[int], x: float, y: float, w: float, h: float) -> tuple[str, str, list[tuple[float, float]]]:
    if not values:
        values = [0, 0]
    if len(values) == 1:
        values = [values[0], values[0]]
    max_v = max(values) or 1
    step = w / (len(values) - 1)
    pts: list[tuple[float, float]] = []
    for i, v in enumerate(values):
        px = x + i * step
        py = y + h - (v / max_v) * (h - 10) - 4
        pts.append((px, py))
    line_d = " ".join(f"{'M' if i == 0 else 'L'} {px:.1f} {py:.1f}" for i, (px, py) in enumerate(pts))
    area_d = f"{line_d} L {pts[-1][0]:.1f} {y + h:.1f} L {pts[0][0]:.1f} {y + h:.1f} Z"
    return line_d, area_d, pts


def render_telemetry(metrics: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    kpis = [
        ("ANNUAL CONTRIBUTIONS", f"{metrics['total_contributions']:,}", "Last 12 months", t["cyan"]),
        ("COMMITS &amp; PRS", f"{metrics['commits']:,} / {metrics['prs']:,}", f"{metrics['issues']:,} issues opened", t["violet"]),
        ("STREAK (NOW / BEST)", f"{metrics['current_streak']}d / {metrics['longest_streak']}d", "Consecutive active days", t["magenta"]),
        ("PUBLIC REPOS &amp; STARS", f"{metrics['public_repos']} / {metrics['total_stars']}", f"{metrics['followers']} followers", t["emerald"]),
    ]

    pod_svg_parts: list[str] = []
    pod_w = 266
    pod_gap = 18
    start_x = 40
    for i, (label, val, sub, accent) in enumerate(kpis):
        px = start_x + i * (pod_w + pod_gap)
        pod_svg_parts.append(
            f'<g>'
            f'<rect x="{px}" y="62" width="{pod_w}" height="82" rx="12" fill="{t["card_soft"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'<rect x="{px + 14}" y="62" width="44" height="3" rx="1.5" fill="{accent}"/>'
            f'<text x="{px + 18}" y="86" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t["text_dim"]}">{label}</text>'
            f'<text x="{px + 18}" y="116" font-family="{FONT_SANS}" font-size="25" font-weight="800" fill="{t["text"]}">{val}</text>'
            f'<text x="{px + 18}" y="133" font-family="{FONT_SANS}" font-size="11.5" fill="{t["text_muted"]}">{esc(sub)}</text>'
            f"</g>"
        )

    # 16-week contribution velocity sparkline (left panel).
    sx, sy, sw, sh = 56, 196, 520, 44
    line_d, area_d, pts = build_sparkline_paths(metrics["recent_weeks"], sx, sy, sw, sh)
    last_x, last_y = pts[-1]
    peak_val = max(metrics["recent_weeks"]) if metrics["recent_weeks"] else 0

    # Top languages neon bar + legend (right panel).
    lx, ly, lw, lh = 626, 196, 518, 12
    bar_parts: list[str] = []
    cur_x = lx
    langs = metrics["languages"]
    total_pct = sum(l["pct"] for l in langs) or 1.0
    for idx, lang in enumerate(langs):
        seg_w = (lang["pct"] / total_pct) * lw
        if idx == len(langs) - 1:
            seg_w = (lx + lw) - cur_x
        bar_parts.append(
            f'<rect x="{cur_x:.1f}" y="{ly}" width="{max(seg_w - 2, 2):.1f}" height="{lh}" fill="{lang["color"]}"/>'
        )
        cur_x += seg_w

    legend_parts: list[str] = []
    for idx, lang in enumerate(langs):
        col = idx % 3
        row = idx // 3
        item_x = lx + col * 176
        item_y = 228 + row * 20
        legend_parts.append(
            f'<circle cx="{item_x + 5}" cy="{item_y - 4}" r="4" fill="{lang["color"]}"/>'
            f'<text x="{item_x + 15}" y="{item_y}" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" fill="{t["text"]}">{esc(lang["name"])}</text>'
            f'<text x="{item_x + 115}" y="{item_y}" font-family="{FONT_MONO}" font-size="10.8" fill="{t["text_dim"]}">{lang["pct"]:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="292" viewBox="0 0 1200 292" role="img" aria-label="Live Engineering Telemetry">
  <defs>
    <linearGradient id="tel-line-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}"/>
      <stop offset="50%" stop-color="{t['violet']}"/>
      <stop offset="100%" stop-color="{t['magenta']}"/>
    </linearGradient>
    <linearGradient id="tel-area-{theme_name}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0.02"/>
    </linearGradient>
    <clipPath id="lang-clip-{theme_name}">
      <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="6"/>
    </clipPath>
  </defs>
  <style>
    @keyframes telPulse {{
      0%, 100% {{ opacity: 1; r: 4; }}
      50% {{ opacity: 0.45; r: 6.5; }}
    }}
    @keyframes sparkDraw {{
      0% {{ stroke-dashoffset: 900; }}
      100% {{ stroke-dashoffset: 0; }}
    }}
    .spark-glow {{ stroke-dasharray: 900; animation: sparkDraw 2.4s ease-out forwards; }}
    .sync-dot {{ animation: telPulse 2.2s ease-in-out infinite; }}
  </style>

  <rect x="0.75" y="0.75" width="1198.5" height="290.5" rx="18" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.5"/>

  <!-- Section Header -->
  <circle cx="48" cy="34" r="4.5" fill="{t['cyan']}"/>
  <text x="62" y="39" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="1.4" fill="{t['text']}">LIVE ENGINEERING TELEMETRY</text>
  <text x="1160" y="39" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['text_dim']}">PUBLIC SOURCE METRICS</text>

  <!-- KPI Pods -->
  {"".join(pod_svg_parts)}

  <!-- Left Lower Panel: 16-Week Velocity Sparkline -->
  <rect x="40" y="160" width="552" height="92" rx="12" fill="{t['card_soft']}" stroke="{t['border']}" stroke-width="1.2"/>
  <text x="56" y="182" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="0.8" fill="{t['text_dim']}">16-WEEK CONTRIBUTION VELOCITY</text>
  <text x="576" y="182" text-anchor="end" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" fill="{t['cyan']}">PEAK {peak_val}/WK</text>
  <path d="{area_d}" fill="url(#tel-area-{theme_name})"/>
  <path class="spark-glow" d="{line_d}" fill="none" stroke="url(#tel-line-{theme_name})" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="{t['magenta']}">
    <animate attributeName="r" values="3.5;6;3.5" dur="2.1s" repeatCount="indefinite"/>
  </circle>

  <!-- Right Lower Panel: Top Languages -->
  <rect x="608" y="160" width="552" height="92" rx="12" fill="{t['card_soft']}" stroke="{t['border']}" stroke-width="1.2"/>
  <text x="626" y="182" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="0.8" fill="{t['text_dim']}">TOP LANGUAGES (PUBLIC REPOS)</text>
  <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="6" fill="{t['track']}"/>
  <g clip-path="url(#lang-clip-{theme_name})">
    {"".join(bar_parts)}
  </g>
  {"".join(legend_parts)}

  <!-- Footer Status Bar -->
  <circle class="sync-dot" cx="48" cy="272" r="4" fill="{t['emerald']}"/>
  <text x="62" y="276" font-family="{FONT_MONO}" font-size="10.6" letter-spacing="0.7" fill="{t['text_dim']}">SYNCED {esc(metrics['synced_utc'])}  &#8226;  LIVE VIA GITHUB ACTIONS</text>
  <text x="1160" y="276" text-anchor="end" font-family="{FONT_MONO}" font-size="10.6" fill="{t['text_dim']}">PRIVACY: PUBLIC REPOS ONLY</text>
</svg>
"""


def render_project_card(project: dict[str, Any], repo_data: dict[str, Any] | None, theme_name: str) -> str:
    t = THEMES[theme_name]
    accent = t[project["accent"]]
    primary_lang = ((repo_data or {}).get("primaryLanguage") or {}).get("name") or project["fallback_lang"]
    lang_color = LANG_COLORS.get(primary_lang, accent)
    stars = int((repo_data or {}).get("stargazerCount") or 0)
    forks = int((repo_data or {}).get("forkCount") or 0)
    pushed = format_pushed((repo_data or {}).get("pushedAt"))

    desc_svg = "\n  ".join(
        f'<text x="26" y="{94 + i * 21}" font-family="{FONT_SANS}" font-size="13.5" fill="{t["text_muted"]}">{esc(line)}</text>'
        for i, line in enumerate(project["lines"])
    )

    tag_text = project["tag"]
    tag_w = max(92, len(tag_text) * 8 + 24)
    slug_id = project["slug"].replace("-", "_")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="580" height="170" viewBox="0 0 580 170" role="img" aria-label="{esc(project['title'])}">
  <defs>
    <linearGradient id="proj-bar-{slug_id}-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="{t['violet']}"/>
    </linearGradient>
    <radialGradient id="proj-glow-{slug_id}-{theme_name}" cx="92%" cy="10%" r="48%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="{'0.16' if theme_name == 'dark' else '0.09'}"/>
      <stop offset="100%" stop-color="{t['card']}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="0.75" y="0.75" width="578.5" height="168.5" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="0.75" y="0.75" width="578.5" height="168.5" rx="16" fill="url(#proj-glow-{slug_id}-{theme_name})"/>
  <rect x="26" y="0.75" width="84" height="3.5" rx="1.75" fill="url(#proj-bar-{slug_id}-{theme_name})"/>

  <!-- Tag Pill -->
  <rect x="26" y="22" width="{tag_w}" height="24" rx="12" fill="{t['pill_bg']}" stroke="{accent}" stroke-opacity="0.55" stroke-width="1"/>
  <text x="{26 + tag_w / 2:.1f}" y="38" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" letter-spacing="0.7" fill="{accent}">{esc(tag_text)}</text>

  <!-- Repo Link Hint -->
  <text x="554" y="38" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['text_dim']}">{esc(pushed)}  &#8599;</text>

  <!-- Title -->
  <text x="26" y="70" font-family="{FONT_SANS}" font-size="22" font-weight="800" letter-spacing="-0.4" fill="{t['text']}">{esc(project['title'])}</text>

  <!-- Description -->
  {desc_svg}

  <!-- Divider -->
  <line x1="26" y1="128" x2="554" y2="128" stroke="{t['border']}" stroke-width="1"/>

  <!-- Bottom Meta -->
  <circle cx="32" cy="147" r="5" fill="{lang_color}"/>
  <text x="44" y="151" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text']}">{esc(primary_lang)}</text>

  <text x="165" y="151" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text_muted']}">&#9733; {stars}</text>
  <text x="235" y="151" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text_muted']}">&#9906; {forks}</text>
  <text x="554" y="151" text-anchor="end" font-family="{FONT_MONO}" font-size="10.8" fill="{t['text_dim']}">The-darknova/{esc(project['repo'])}</text>
</svg>
"""


def render_stack(theme_name: str) -> str:
    t = THEMES[theme_name]
    col_w = 266
    col_gap = 18
    start_x = 40
    pillar_svg_parts: list[str] = []

    for p_idx, pillar in enumerate(STACK_PILLARS):
        px = start_x + p_idx * (col_w + col_gap)
        accent = t[pillar["accent"]]
        delay = f"{p_idx * 0.45:.2f}s"

        pillar_svg_parts.append(
            f'<rect x="{px}" y="60" width="{col_w}" height="214" rx="14" fill="{t["card_soft"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'<rect x="{px + 16}" y="60" width="52" height="3" rx="1.5" fill="{accent}"/>'
            f'<circle cx="{px + 24}" cy="88" r="4" fill="{accent}">'
            f'<animate attributeName="opacity" values="0.45;1;0.45" dur="2.8s" begin="{delay}" repeatCount="indefinite"/>'
            f"</circle>"
            f'<text x="{px + 36}" y="92" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" letter-spacing="0.7" fill="{accent}">{esc(pillar["title"])}</text>'
        )

        # Render pills in clean 2-column grid (or spanning width when label is long).
        cur_x = px + 16
        cur_y = 112
        max_x = px + col_w - 16
        pill_h = 28
        gap_x = 8
        gap_y = 9
        for item in pillar["items"]:
            pw = max(64, int(len(item) * 7.2) + 22)
            if cur_x + pw > max_x and cur_x > px + 16:
                cur_x = px + 16
                cur_y += pill_h + gap_y
            pillar_svg_parts.append(
                f'<rect x="{cur_x}" y="{cur_y}" width="{pw}" height="{pill_h}" rx="8" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>'
                f'<text x="{cur_x + pw / 2:.1f}" y="{cur_y + 18}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.6" font-weight="600" fill="{t["badge_text"]}">{esc(item)}</text>'
            )
            cur_x += pw + gap_x

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="304" viewBox="0 0 1200 304" role="img" aria-label="Engineering Stack Matrix">
  <rect x="0.75" y="0.75" width="1198.5" height="302.5" rx="18" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.5"/>
  <circle cx="48" cy="34" r="4.5" fill="{t['violet']}"/>
  <text x="62" y="39" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="1.4" fill="{t['text']}">ENGINEERING STACK MATRIX</text>
  <text x="1160" y="39" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['text_dim']}">4 CORE PILLARS</text>
  {"".join(pillar_svg_parts)}
</svg>
"""


def render_divider(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="16" viewBox="0 0 1200 16" role="presentation">
  <defs>
    <linearGradient id="div-grad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{t['cyan']}" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="{t['violet']}" stop-opacity="0.95"/>
      <stop offset="78%" stop-color="{t['magenta']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{t['magenta']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="div-sweep-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="{'0.65' if theme_name == 'dark' else '0.85'}"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="0" y="7" width="1200" height="2" rx="1" fill="url(#div-grad-{theme_name})"/>
  <rect x="-180" y="6.5" width="180" height="3" rx="1.5" fill="url(#div-sweep-{theme_name})">
    <animate attributeName="x" values="-180;1200" dur="4.2s" repeatCount="indefinite"/>
  </rect>
</svg>
"""


def render_footer(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="110" viewBox="0 0 1200 110" role="img" aria-label="Profile Footer">
  <defs>
    <linearGradient id="ft-wave1-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="0.32"/>
      <stop offset="50%" stop-color="{t['violet']}" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="{t['magenta']}" stop-opacity="0.32"/>
    </linearGradient>
    <linearGradient id="ft-wave2-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['magenta']}" stop-opacity="0.24"/>
      <stop offset="50%" stop-color="{t['cyan']}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{t['violet']}" stop-opacity="0.24"/>
    </linearGradient>
    <clipPath id="ft-clip-{theme_name}">
      <rect width="1200" height="110" rx="16"/>
    </clipPath>
  </defs>
  <g clip-path="url(#ft-clip-{theme_name})">
    <rect width="1200" height="110" fill="{t['bg_alt']}"/>
    <path fill="url(#ft-wave1-{theme_name})">
      <animate attributeName="d" dur="9s" repeatCount="indefinite" values="
        M0,58 Q300,26 600,58 T1200,58 L1200,110 L0,110 Z;
        M0,52 Q300,82 600,50 T1200,54 L1200,110 L0,110 Z;
        M0,58 Q300,26 600,58 T1200,58 L1200,110 L0,110 Z
      "/>
    </path>
    <path fill="url(#ft-wave2-{theme_name})">
      <animate attributeName="d" dur="12s" repeatCount="indefinite" values="
        M0,70 Q300,92 600,66 T1200,72 L1200,110 L0,110 Z;
        M0,66 Q300,40 600,72 T1200,64 L1200,110 L0,110 Z;
        M0,70 Q300,92 600,66 T1200,72 L1200,110 L0,110 Z
      "/>
    </path>
    <text x="600" y="42" text-anchor="middle" font-family="{FONT_MONO}" font-size="12" font-weight="600" letter-spacing="0.6" fill="{t['text']}">Engineered with caffeine, curiosity &amp; systems discipline  &#8226;  Live-synced via GitHub Actions</text>
    <text x="600" y="84" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.8" letter-spacing="0.8" fill="{t['text_muted']}">@The-darknova  &#8226;  CLOUD  &#8226;  SYSTEMS  &#8226;  CYBERSECURITY</text>
  </g>
  <rect x="0.75" y="0.75" width="1198.5" height="108.5" rx="16" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
"""


def render_contribution_snake(metrics: dict[str, Any], theme_name: str) -> str:
    """Render a native, zero-dependency Darknova-framed animated contribution snake SVG."""
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"
    weeks = metrics["all_weeks"][-52:] if metrics["all_weeks"] else []
    cols = max(len(weeks), 1)
    rows = 7
    palette = (
        ["#161b22", "#3b0764", "#6d28d9", "#a855f7", "#ec4899"]
        if is_dark
        else ["#ebedf0", "#ddd6fe", "#a78bfa", "#7c3aed", "#ec4899"]
    )
    snake_colors = (
        ["#22d3ee", "#06b6d4", "#38bdf8", "#818cf8", "#a855f7", "#c084fc"]
        if is_dark
        else ["#7c3aed", "#6d28d9", "#4f46e5", "#0284c7", "#0891b2", "#22d3ee"]
    )

    cell = 15
    gap = 4
    step = cell + gap
    grid_w = cols * step - gap
    start_x = (1200.0 - grid_w) / 2.0
    start_y = 56.0
    dur = 24.0
    active_pct = 96.0
    total_dist = float(rows * (cols - 1) + (rows - 1)) if cols > 1 else 1.0

    # Serpentine glide keyframes across all 7 rows (14 vertices).
    glide_stops: list[str] = []
    for r in range(rows):
        y = r * step
        x_left = 0.0
        x_right = (cols - 1) * step
        if r % 2 == 0:
            x0, x1 = x_left, x_right
            d0 = r * (cols - 1) + r
            d1 = d0 + (cols - 1)
        else:
            x0, x1 = x_right, x_left
            d0 = r * (cols - 1) + r
            d1 = d0 + (cols - 1)
        p0 = (d0 / total_dist) * active_pct
        p1 = (d1 / total_dist) * active_pct
        glide_stops.append(f"{p0:.2f}% {{ transform: translate({x0:.1f}px, {y:.1f}px); opacity: 1; }}")
        glide_stops.append(f"{p1:.2f}% {{ transform: translate({x1:.1f}px, {y:.1f}px); opacity: 1; }}")
    glide_stops.append(f"98% {{ transform: translate({(cols - 1) * step if (rows - 1) % 2 == 0 else 0:.1f}px, {(rows - 1) * step:.1f}px); opacity: 0; }}")
    glide_stops.append("99.9% { transform: translate(0px, 0px); opacity: 0; }")
    glide_stops.append("100% { transform: translate(0px, 0px); opacity: 1; }")

    # Bucketed eat animations (56 buckets) so CSS stays compact and crisp.
    num_buckets = 56
    bucket_css: list[str] = []
    for b in range(num_buckets):
        p_start = (b / num_buckets) * active_pct
        p_drop = min(active_pct - 0.1, p_start + 0.65)
        bucket_css.append(
            f"@keyframes eat-{b} {{"
            f" 0%, {p_start:.2f}% {{ opacity: 1; }}"
            f" {p_drop:.2f}%, {active_pct:.2f}% {{ opacity: 0.14; }}"
            f" 99.5%, 100% {{ opacity: 1; }}"
            f" }}"
            f" .eat-{b} {{ animation: eat-{b} {dur:.0f}s linear infinite; }}"
        )

    bg_cells: list[str] = []
    active_cells: list[str] = []
    for w_idx, w in enumerate(weeks):
        days = w.get("contributionDays") or []
        for d_idx in range(min(rows, len(days))):
            cnt = int(days[d_idx].get("contributionCount") or 0)
            cx = start_x + w_idx * step
            cy = start_y + d_idx * step
            bg_cells.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3.5" fill="{palette[0]}"/>')
            if cnt > 0:
                lvl = 1 if cnt <= 2 else (2 if cnt <= 5 else (3 if cnt <= 10 else 4))
                if d_idx % 2 == 0:
                    dist = d_idx * (cols - 1) + d_idx + w_idx
                else:
                    dist = d_idx * (cols - 1) + d_idx + (cols - 1 - w_idx)
                pct = (dist / total_dist) * active_pct
                bucket = min(num_buckets - 1, max(0, int((pct / active_pct) * num_buckets)))
                active_cells.append(
                    f'<rect class="eat-{bucket}" x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3.5" fill="{palette[lvl]}"/>'
                )

    # 6 tapering neon snake segments rendered relative to grid origin (start_x, start_y).
    snake_parts: list[str] = []
    for idx in range(5, -1, -1):
        delay = -idx * 0.07
        pad = idx * 0.8
        seg_size = cell - pad * 2
        op = max(0.38, 1.0 - idx * 0.12)
        stroke = f' stroke="#ffffff" stroke-opacity="0.55" stroke-width="1"' if idx == 0 else ""
        snake_parts.append(
            f'<rect class="snake-seg" x="{pad:.1f}" y="{pad:.1f}" width="{seg_size:.1f}" height="{seg_size:.1f}" rx="4" '
            f'fill="{snake_colors[idx]}" opacity="{op:.2f}"{stroke} style="animation-delay:{delay:.2f}s"/>'
        )
    # Subtle glowing halo on the snake head (index 0).
    snake_parts.append(
        f'<rect class="snake-seg" x="-2.5" y="-2.5" width="{cell + 5}" height="{cell + 5}" rx="5.5" '
        f'fill="none" stroke="{snake_colors[0]}" stroke-width="1.6" opacity="0.55" style="animation-delay:0s"/>'
    )

    # Legend swatches ("Less ... More").
    legend_swatches: list[str] = []
    leg_start_x = 1044
    for i, col in enumerate(palette):
        legend_swatches.append(
            f'<rect x="{leg_start_x + i * 16}" y="198" width="11" height="11" rx="2.5" fill="{col}" stroke="{t["border"]}" stroke-width="0.6"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="226" viewBox="0 0 1200 226" role="img" aria-label="Animated Contribution Snake">
  <style>
    @keyframes snakeGlide {{
      {" ".join(glide_stops)}
    }}
    @keyframes snakePulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    .snake-seg {{
      animation: snakeGlide {dur:.0f}s linear infinite;
      will-change: transform, opacity;
    }}
    .snake-dot {{
      animation: snakePulse 2.2s ease-in-out infinite;
    }}
    {" ".join(bucket_css)}
  </style>

  <rect x="0.75" y="0.75" width="1198.5" height="224.5" rx="18" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.5"/>

  <!-- Section Header -->
  <circle class="snake-dot" cx="48" cy="32" r="4.5" fill="{t['magenta']}"/>
  <text x="62" y="37" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="1.4" fill="{t['text']}">CONTRIBUTION SNAKE</text>
  <text x="1160" y="37" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['text_dim']}">{metrics['total_contributions']:,} CONTRIBUTIONS  &#8226;  {cols} WEEKS</text>

  <!-- Base Empty Grid -->
  <g>{"".join(bg_cells)}</g>

  <!-- Active Contribution Cells (eaten as snake passes) -->
  <g>{"".join(active_cells)}</g>

  <!-- Neon Snake -->
  <g transform="translate({start_x:.1f}, {start_y:.1f})">
    {"".join(snake_parts)}
  </g>

  <!-- Footer Status & Legend -->
  <text x="40" y="207" font-family="{FONT_MONO}" font-size="10.4" letter-spacing="0.7" fill="{t['text_dim']}">REAL GITHUB CONTRIBUTION GRAPH  &#8226;  LIVE-SYNCED VIA GITHUB ACTIONS</text>
  <text x="1036" y="207" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" fill="{t['text_dim']}">Less</text>
  {"".join(legend_swatches)}
  <text x="1129" y="207" font-family="{FONT_MONO}" font-size="10.4" fill="{t['text_dim']}">More</text>
</svg>
"""


def write_svg(path: pathlib.Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    token = get_token()
    user = fetch_github_data(token, LOGIN)
    metrics = aggregate_metrics(user)

    for theme_name in ("dark", "light"):
        write_svg(OUT_DIR / f"hero-{theme_name}.svg", render_hero(metrics, theme_name))
        write_svg(OUT_DIR / f"telemetry-{theme_name}.svg", render_telemetry(metrics, theme_name))
        write_svg(OUT_DIR / f"stack-{theme_name}.svg", render_stack(theme_name))
        write_svg(OUT_DIR / f"divider-{theme_name}.svg", render_divider(theme_name))
        write_svg(OUT_DIR / f"footer-{theme_name}.svg", render_footer(theme_name))

        for project in FEATURED_PROJECTS:
            repo_data = metrics["repo_map"].get(project["repo"])
            write_svg(
                OUT_DIR / f"project-{project['slug']}-{theme_name}.svg",
                render_project_card(project, repo_data, theme_name),
            )

        write_svg(OUT_DIR / f"snake-{theme_name}.svg", render_contribution_snake(metrics, theme_name))

    print(
        f"Generated profile SVGs for @{metrics['login']}: "
        f"{metrics['total_contributions']} contributions, "
        f"{metrics['current_streak']}d streak (best {metrics['longest_streak']}d), "
        f"{metrics['public_repos']} public repos, {metrics['total_stars']} stars."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
