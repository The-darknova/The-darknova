#!/usr/bin/env python3
"""Generate minimal, editorial dual-theme SVG assets for the The-darknova GitHub profile.

Uses only the Python standard library. Authenticates via GITHUB_TOKEN or
`gh auth token` and queries strictly PUBLIC non-fork repositories.
Design system: "Obsidian Slate & Glacier" (Linear / Vercel / Stripe aesthetic).
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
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
AVATAR_DIR = ROOT / "assets" / "avatars"

GRAPHQL_URL = "https://api.github.com/graphql"

FONT_SANS = "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#0d1117",
        "card": "#11161f",
        "inset": "#161d27",
        "border": "#232c3b",
        "hairline": "#1f2836",
        "text": "#eef2f6",
        "text_sec": "#8b949e",
        "text_muted": "#5e6a7a",
        "accent": "#58a6ff",
        "accent_sec": "#4ea8b8",
        "warm": "#d4a373",
        "live": "#3fb950",
        "dot_grid": "#2a3548",
        "track": "#1a2230",
        "tag_text": "#c9d4e0",
        "icon": "#9fb0c4",
    },
    "light": {
        "canvas": "#ffffff",
        "card": "#ffffff",
        "inset": "#f6f8fa",
        "border": "#d8dee6",
        "hairline": "#e6ebf1",
        "text": "#0f172a",
        "text_sec": "#475569",
        "text_muted": "#64748b",
        "accent": "#0969da",
        "accent_sec": "#0f766e",
        "warm": "#9a6700",
        "live": "#1a7f37",
        "dot_grid": "#cbd5e1",
        "track": "#eaeef2",
        "tag_text": "#334155",
        "icon": "#475569",
    },
}

LANG_COLORS: dict[str, str] = {
    "Rust": "#c27848",
    "Go": "#4ea8b8",
    "TypeScript": "#58a6ff",
    "Python": "#b59d52",
    "Shell": "#5f9ea0",
    "JavaScript": "#c4ad5a",
    "QML": "#7c8bb8",
    "PowerShell": "#608db8",
    "Nix": "#7082b0",
    "HTML": "#b87358",
    "CSS": "#6c8ebf",
    "Java": "#b8825a",
    "PHP": "#7e85a8",
    "C": "#8b949e",
    "C++": "#5f8db0",
    "Dockerfile": "#4a8eb8",
}

FEATURED_PROJECTS: list[dict[str, Any]] = [
    {
        "slug": "aegis-fleetscope",
        "repo": "aegis-fleetscope",
        "tag": "CLOUD SECURITY",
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
        "title": "SECURITY & SOC",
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
        "title": "SYSTEMS & CODE",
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
        "title": "AGENTIC & WEB",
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


def load_avatar_data_uri(filename: str) -> str:
    path = AVATAR_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing avatar asset: {path}")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def fetch_github_data(token: str, login: str) -> dict[str, Any]:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "the-darknova-profile-generator/3.0",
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


def wrap_bio(bio: str, max_chars: int = 66) -> list[str]:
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


def render_hero(metrics: dict[str, Any], theme_name: str, fullbody_uri: str) -> str:
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"
    bio_lines = wrap_bio(metrics["bio"], 66)
    bio_svg = "\n    ".join(
        f'<text x="60" y="{198 + i * 22}" font-family="{FONT_SANS}" font-size="14.5" fill="{t["text_sec"]}" font-weight="400">{esc(line)}</text>'
        for i, line in enumerate(bio_lines)
    )

    motes = [
        (980, 148, 1.5, "0s", "5.2s"),
        (994, 134, 1.2, "1.4s", "4.8s"),
        (974, 122, 1.3, "2.8s", "5.6s"),
        (988, 112, 1.1, "0.7s", "6.0s"),
    ]
    mote_op = "0.55" if is_dark else "0.35"
    motes_svg = "\n    ".join(
        f'<circle cx="{mx}" cy="{my}" r="{r}" fill="{t["accent"]}" opacity="0">'
        f'<animate attributeName="cy" values="{my};{my - 22};{my - 36}" dur="{dur}" begin="{delay}" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;{mote_op};0" dur="{dur}" begin="{delay}" repeatCount="indefinite"/>'
        f"</circle>"
        for mx, my, r, delay, dur in motes
    )

    rim_op = "0.26" if is_dark else "0.10"
    dot_op = "0.18" if is_dark else "0.35"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="310" viewBox="0 0 1200 310" role="img" aria-label="Thedarknova Profile Header">
  <defs>
    <radialGradient id="hero-rim-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{rim_op}"/>
      <stop offset="52%" stop-color="{t['accent_sec']}" stop-opacity="{float(rim_op) * 0.45:.2f}"/>
      <stop offset="100%" stop-color="{t['card']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hero-grimoire-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{'0.52' if is_dark else '0.18'}"/>
      <stop offset="60%" stop-color="{t['accent_sec']}" stop-opacity="{'0.20' if is_dark else '0.06'}"/>
      <stop offset="100%" stop-color="{t['card']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="hero-dots-{theme_name}" x="0" y="0" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="0.9" fill="{t['dot_grid']}" opacity="{dot_op}"/>
    </pattern>
    <clipPath id="hero-clip-{theme_name}">
      <rect x="0" y="0" width="1200" height="310" rx="12"/>
    </clipPath>
  </defs>
  <style>
    @keyframes statusBreath {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    .status-dot {{ animation: statusBreath 2.6s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#hero-clip-{theme_name})">
    <rect width="1200" height="310" fill="{t['card']}"/>
    <rect width="1200" height="310" fill="url(#hero-dots-{theme_name})"/>

    <!-- Subtle ambient rim stage on right -->
    <circle cx="1028" cy="168" r="158" fill="url(#hero-rim-{theme_name})"/>
    <!-- Gentle glow behind smoking grimoire so wisps read cleanly in dark mode -->
    <circle cx="992" cy="156" r="56" fill="url(#hero-grimoire-{theme_name})"/>
    <ellipse cx="1026" cy="296" rx="58" ry="7" fill="{t['accent']}" opacity="{'0.14' if is_dark else '0.08'}"/>
    {motes_svg}

    <!-- Subtle Vertical Framing Divider separating copy and character stage -->
    <line x1="896" y1="36" x2="896" y2="274" stroke="{t['hairline']}" stroke-width="1"/>

    <!-- Character Full-Body Pose (bottom-anchored cleanly) -->
    <image href="{fullbody_uri}" x="955" y="24" width="136" height="276" preserveAspectRatio="xMidYMax meet"/>

    <!-- Quiet Status Pill -->
    <rect x="60" y="42" width="286" height="28" rx="14" fill="{t['inset']}" stroke="{t['border']}" stroke-width="1"/>
    <circle class="status-dot" cx="76" cy="56" r="3.5" fill="{t['live']}"/>
    <text x="88" y="60" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t['text_sec']}">Available  &#183;  Cloud, Systems &amp; Security</text>

    <!-- Editorial Wordmark -->
    <text x="60" y="132" font-family="{FONT_SANS}" font-size="52" font-weight="800" letter-spacing="-1.4" fill="{t['text']}">{esc(metrics['name'])}</text>

    <!-- Role Subtitle -->
    <text x="61" y="164" font-family="{FONT_SANS}" font-size="15.5" font-weight="500" fill="{t['accent']}">Cloud Infrastructure  <tspan fill="{t['text_muted']}">&#183;</tspan>  Systems Engineering  <tspan fill="{t['text_muted']}">&#183;</tspan>  Cybersecurity</text>

    <!-- Bio -->
    {bio_svg}

    <!-- Bottom Metadata Hairline Strip -->
    <line x1="60" y1="244" x2="848" y2="244" stroke="{t['hairline']}" stroke-width="1"/>
    <text x="60" y="270" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="0.6" fill="{t['accent']}">ARCH</text>
    <text x="98" y="270" font-family="{FONT_SANS}" font-size="12" fill="{t['text_sec']}">Cloud Security &amp; Multi-Agent Ops</text>

    <text x="334" y="270" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="0.6" fill="{t['accent_sec']}">DEFENSE</text>
    <text x="394" y="270" font-family="{FONT_SANS}" font-size="12" fill="{t['text_sec']}">SOC, Wazuh, Kyverno &amp; CIS</text>

    <text x="598" y="270" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="0.6" fill="{t['warm']}">STACK</text>
    <text x="644" y="270" font-family="{FONT_SANS}" font-size="12" fill="{t['text_sec']}">Rust, Go, Linux &amp; K8s</text>
  </g>
  <rect x="0.5" y="0.5" width="1199" height="309" rx="12" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def render_nav_pill(slug: str, width: int, label: str, icon_svg: str, theme_name: str, suffix: str = "") -> str:
    t = THEMES[theme_name]
    suffix_svg = (
        f'<text x="{width - 16}" y="23.5" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="{t["text_muted"]}">{esc(suffix)}</text>'
        if suffix
        else ""
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="38" viewBox="0 0 {width} 38" role="img" aria-label="{esc(label)}">
  <rect x="0.5" y="0.5" width="{width - 1}" height="37" rx="9" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
  <g transform="translate(15, 11)" fill="none" stroke="{t['icon']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
    {icon_svg}
  </g>
  <text x="39" y="23.5" font-family="{FONT_SANS}" font-size="12.8" font-weight="500" fill="{t['text']}">{esc(label)}</text>
  {suffix_svg}
</svg>
"""


def render_nav_pills(theme_name: str) -> dict[str, str]:
    t = THEMES[theme_name]
    globe_icon = (
        '<circle cx="8" cy="8" r="6.5"/>'
        '<path d="M1.5 8h13"/>'
        '<path d="M8 1.5c1.8 2 2.6 4.2 2.6 6.5S9.8 12.5 8 14.5C6.2 12.5 5.4 10.3 5.4 8S6.2 3.5 8 1.5Z"/>'
    )
    x_icon = (
        f'<path d="M2.5 2h2.7l3.2 4.6L12.4 2h1.3L9.1 7.3 14 14h-2.7L7.9 9.1 3.7 14H2.4l4.8-5.6L2.5 2Z" fill="{t["icon"]}" stroke="none"/>'
    )
    linkedin_icon = (
        f'<path d="M3.2 5.9H1.1V13h2.1V5.9ZM2.15 2a1.25 1.25 0 1 0 0 2.5 1.25 1.25 0 0 0 0-2.5ZM14 13h-2.1V9.3c0-.9-.32-1.5-1.15-1.5-.63 0-1 .42-1.16.83-.06.15-.08.35-.08.56V13H7.4s.03-6.45 0-7.1h2.1v1.01c.28-.43.78-1.05 1.9-1.05 1.38 0 2.42.9 2.42 2.84L14 13Z" fill="{t["icon"]}" stroke="none"/>'
    )
    repo_icon = (
        '<path d="M3.2 2.5h8.6a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H3.2a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1Z"/>'
        '<path d="M5.5 2.5v11"/>'
        '<path d="M7.8 6.2h2.8M7.8 8.8h2"/>'
    )
    return {
        "nav-website": render_nav_pill("nav-website", 210, "thedarknova.dev", globe_icon, theme_name, "↗"),
        "nav-x": render_nav_pill("nav-x", 164, "@The_darknova", x_icon, theme_name),
        "nav-linkedin": render_nav_pill("nav-linkedin", 122, "LinkedIn", linkedin_icon, theme_name),
        "nav-repos": render_nav_pill("nav-repos", 148, "Repositories", repo_icon, theme_name),
    }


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
        py = y + h - (v / max_v) * (h - 8) - 2
        pts.append((px, py))
    line_d = " ".join(f"{'M' if i == 0 else 'L'} {px:.1f} {py:.1f}" for i, (px, py) in enumerate(pts))
    area_d = f"{line_d} L {pts[-1][0]:.1f} {y + h:.1f} L {pts[0][0]:.1f} {y + h:.1f} Z"
    return line_d, area_d, pts


def render_telemetry(metrics: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    kpis = [
        ("CONTRIBUTIONS (12M)", f"{metrics['total_contributions']:,}", "Rolling year"),
        ("COMMITS &amp; PRS", f"{metrics['commits']:,}", f"{metrics['prs']:,} PRs  &#183;  {metrics['issues']:,} issues"),
        ("ACTIVE STREAK", f"{metrics['current_streak']}d", f"Best {metrics['longest_streak']}d consecutive"),
        ("PUBLIC CODE", f"{metrics['public_repos']}", f"{metrics['total_stars']} stars  &#183;  {metrics['followers']} followers"),
    ]

    kpi_parts: list[str] = []
    col_w = 278
    start_x = 44
    for i, (label, val, sub) in enumerate(kpis):
        px = start_x + i * col_w
        if i > 0:
            kpi_parts.append(f'<line x1="{px - 22}" y1="68" x2="{px - 22}" y2="138" stroke="{t["hairline"]}" stroke-width="1"/>')
        kpi_parts.append(
            f'<text x="{px}" y="82" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="0.8" fill="{t["text_muted"]}">{label}</text>'
            f'<text x="{px}" y="116" font-family="{FONT_SANS}" font-size="30" font-weight="700" letter-spacing="-0.8" fill="{t["text"]}">{val}</text>'
            f'<text x="{px}" y="135" font-family="{FONT_SANS}" font-size="12" fill="{t["text_sec"]}">{sub}</text>'
        )

    sx, sy, sw, sh = 44, 198, 514, 42
    line_d, area_d, pts = build_sparkline_paths(metrics["recent_weeks"], sx, sy, sw, sh)
    last_x, last_y = pts[-1]
    peak_val = max(metrics["recent_weeks"]) if metrics["recent_weeks"] else 0

    lx, ly, lw, lh = 616, 196, 540, 6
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
        item_x = lx + col * 184
        item_y = 222 + row * 20
        legend_parts.append(
            f'<circle cx="{item_x + 4}" cy="{item_y - 3.5}" r="3.5" fill="{lang["color"]}"/>'
            f'<text x="{item_x + 14}" y="{item_y}" font-family="{FONT_SANS}" font-size="11.8" font-weight="500" fill="{t["text"]}">{esc(lang["name"])}</text>'
            f'<text x="{item_x + 108}" y="{item_y}" font-family="{FONT_MONO}" font-size="10.8" fill="{t["text_muted"]}">{lang["pct"]:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="264" viewBox="0 0 1200 264" role="img" aria-label="Live Telemetry">
  <defs>
    <linearGradient id="tel-fill-{theme_name}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{'0.22' if theme_name == 'dark' else '0.14'}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="lang-clip-{theme_name}">
      <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="3"/>
    </clipPath>
  </defs>
  <style>
    @keyframes telBreath {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.4; }}
    }}
    .sync-dot {{ animation: telBreath 2.6s ease-in-out infinite; }}
  </style>

  <rect x="0.5" y="0.5" width="1199" height="263" rx="12" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>

  <!-- Header -->
  <text x="44" y="34" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" letter-spacing="1.1" fill="{t['text']}">LIVE TELEMETRY</text>
  <circle class="sync-dot" cx="878" cy="30" r="3.5" fill="{t['live']}"/>
  <text x="1156" y="34" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" fill="{t['text_muted']}">PUBLIC REPOS  &#183;  SYNCED {esc(metrics['synced_utc'])}</text>
  <line x1="44" y1="50" x2="1156" y2="50" stroke="{t['hairline']}" stroke-width="1"/>

  <!-- 4 Borderless KPI Columns -->
  {"".join(kpi_parts)}

  <!-- Horizontal Hairline Divider -->
  <line x1="44" y1="154" x2="1156" y2="154" stroke="{t['hairline']}" stroke-width="1"/>

  <!-- Lower Left: 16-Week Activity Sparkline -->
  <text x="44" y="180" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="0.8" fill="{t['text_muted']}">16-WEEK ACTIVITY</text>
  <text x="558" y="180" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['text_sec']}">Peak {peak_val}/wk</text>
  <line x1="{sx}" y1="{sy + sh}" x2="{sx + sw}" y2="{sy + sh}" stroke="{t['hairline']}" stroke-width="1"/>
  <path d="{area_d}" fill="url(#tel-fill-{theme_name})"/>
  <path d="{line_d}" fill="none" stroke="{t['accent']}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="3.5" fill="{t['accent']}">
    <animate attributeName="r" values="3;5.2;3" dur="2.6s" repeatCount="indefinite"/>
  </circle>

  <!-- Vertical Hairline -->
  <line x1="586" y1="170" x2="586" y2="244" stroke="{t['hairline']}" stroke-width="1"/>

  <!-- Lower Right: Language Breakdown -->
  <text x="616" y="180" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="0.8" fill="{t['text_muted']}">LANGUAGE BREAKDOWN</text>
  <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="3" fill="{t['track']}"/>
  <g clip-path="url(#lang-clip-{theme_name})">
    {"".join(bar_parts)}
  </g>
  {"".join(legend_parts)}
</svg>
"""


def render_project_card(project: dict[str, Any], repo_data: dict[str, Any] | None, theme_name: str) -> str:
    t = THEMES[theme_name]
    primary_lang = ((repo_data or {}).get("primaryLanguage") or {}).get("name") or project["fallback_lang"]
    lang_color = LANG_COLORS.get(primary_lang, t["accent"])
    stars = int((repo_data or {}).get("stargazerCount") or 0)
    forks = int((repo_data or {}).get("forkCount") or 0)
    pushed = format_pushed((repo_data or {}).get("pushedAt"))

    desc_svg = "\n  ".join(
        f'<text x="26" y="{66 + i * 20}" font-family="{FONT_SANS}" font-size="13" fill="{t["text_sec"]}">{esc(line)}</text>'
        for i, line in enumerate(project["lines"])
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="586" height="156" viewBox="0 0 586 156" role="img" aria-label="{esc(project['title'])}">
  <rect x="0.5" y="0.5" width="585" height="155" rx="12" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>

  <!-- Row 1: Title + understated monospace domain label -->
  <text x="26" y="37" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" letter-spacing="-0.3" fill="{t['text']}">{esc(project['title'])}</text>
  <text x="560" y="36" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.8" fill="{t['accent']}">{esc(project['tag'])}  <tspan fill="{t['text_muted']}">&#8599;</tspan></text>

  <!-- Row 2: Description -->
  {desc_svg}

  <!-- Subtle Hairline -->
  <line x1="26" y1="110" x2="560" y2="110" stroke="{t['hairline']}" stroke-width="1"/>

  <!-- Row 3: Metadata -->
  <circle cx="30" cy="130" r="4" fill="{lang_color}"/>
  <text x="41" y="134" font-family="{FONT_SANS}" font-size="12" font-weight="500" fill="{t['text']}">{esc(primary_lang)}</text>

  <text x="148" y="134" font-family="{FONT_MONO}" font-size="11.2" fill="{t['text_sec']}">&#9733; {stars}</text>
  <text x="206" y="134" font-family="{FONT_MONO}" font-size="11.2" fill="{t['text_sec']}">&#9906; {forks}</text>
  <text x="560" y="134" text-anchor="end" font-family="{FONT_MONO}" font-size="10.6" fill="{t['text_muted']}">The-darknova/{esc(project['repo'])}  &#183;  {esc(pushed)}</text>
</svg>
"""


def render_stack(theme_name: str) -> str:
    t = THEMES[theme_name]
    col_w = 278
    start_x = 44
    pillar_parts: list[str] = []

    for p_idx, pillar in enumerate(STACK_PILLARS):
        px = start_x + p_idx * col_w
        if p_idx > 0:
            pillar_parts.append(f'<line x1="{px - 20}" y1="68" x2="{px - 20}" y2="210" stroke="{t["hairline"]}" stroke-width="1"/>')
        pillar_parts.append(
            f'<circle cx="{px + 4}" cy="78" r="2.8" fill="{t["accent"] if p_idx % 2 == 0 else t["accent_sec"]}"/>'
            f'<text x="{px + 14}" y="82" font-family="{FONT_MONO}" font-size="10.4" font-weight="600" letter-spacing="0.8" fill="{t["text_sec"]}">{esc(pillar["title"])}</text>'
        )

        cur_x = px
        cur_y = 98
        max_x = px + col_w - 32
        pill_h = 26
        gap_x = 7
        gap_y = 8
        for item in pillar["items"]:
            pw = max(56, int(len(item) * 6.9) + 20)
            if cur_x + pw > max_x and cur_x > px:
                cur_x = px
                cur_y += pill_h + gap_y
            pillar_parts.append(
                f'<rect x="{cur_x}" y="{cur_y}" width="{pw}" height="{pill_h}" rx="6" fill="{t["inset"]}"/>'
                f'<text x="{cur_x + pw / 2:.1f}" y="{cur_y + 17}" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t["tag_text"]}">{esc(item)}</text>'
            )
            cur_x += pw + gap_x

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="236" viewBox="0 0 1200 236" role="img" aria-label="Core Stack">
  <rect x="0.5" y="0.5" width="1199" height="235" rx="12" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="44" y="34" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" letter-spacing="1.1" fill="{t['text']}">CORE STACK</text>
  <text x="1156" y="34" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" fill="{t['text_muted']}">INFRASTRUCTURE  &#183;  SECURITY  &#183;  SYSTEMS  &#183;  AI</text>
  <line x1="44" y1="50" x2="1156" y2="50" stroke="{t['hairline']}" stroke-width="1"/>
  {"".join(pillar_parts)}
</svg>
"""


def render_footer(theme_name: str, chibi_uri: str) -> str:
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="118" viewBox="0 0 1200 118" role="img" aria-label="Profile Footer">
  <defs>
    <radialGradient id="ft-glow-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{'0.22' if is_dark else '0.09'}"/>
      <stop offset="100%" stop-color="{t['card']}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="ft-clip-{theme_name}">
      <rect width="1200" height="118" rx="12"/>
    </clipPath>
  </defs>
  <g clip-path="url(#ft-clip-{theme_name})">
    <rect width="1200" height="118" fill="{t['card']}"/>
    <circle cx="1104" cy="68" r="56" fill="url(#ft-glow-{theme_name})"/>
    <image href="{chibi_uri}" x="1075" y="10" width="74" height="106" preserveAspectRatio="xMidYMax meet"/>
    <text x="44" y="54" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" fill="{t['text']}">Thedarknova<tspan font-weight="400" fill="{t['text_sec']}">  &#183;  Cloud, Systems &amp; Cybersecurity</tspan></text>
    <text x="44" y="80" font-family="{FONT_MONO}" font-size="11" fill="{t['text_muted']}">thedarknova.dev  &#183;  @The_darknova  &#183;  Auto-synced every 12h via GitHub Actions</text>
  </g>
  <rect x="0.5" y="0.5" width="1199" height="117" rx="12" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def render_contribution_snake(metrics: dict[str, Any], theme_name: str) -> str:
    """Render a minimal single-hue Glacier Slate animated contribution snake SVG."""
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"
    weeks = metrics["all_weeks"][-52:] if metrics["all_weeks"] else []
    cols = max(len(weeks), 1)
    rows = 7
    palette = (
        ["#161b22", "#142a40", "#1b4b72", "#2b7bb9", "#58a6ff"]
        if is_dark
        else ["#ebedf0", "#cce3f8", "#7bb8eb", "#2b7bb9", "#0969da"]
    )
    snake_colors = (
        ["#eef2f6", "#93c5fd", "#58a6ff", "#3b82f6", "#2563eb", "#1d4ed8"]
        if is_dark
        else ["#0f172a", "#1e3a8a", "#0969da", "#2b7bb9", "#58a6ff", "#93c5fd"]
    )

    cell = 15
    gap = 4
    step = cell + gap
    grid_w = cols * step - gap
    start_x = (1200.0 - grid_w) / 2.0
    start_y = 54.0
    dur = 24.0
    active_pct = 96.0
    total_dist = float(rows * (cols - 1) + (rows - 1)) if cols > 1 else 1.0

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
            bg_cells.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3" fill="{palette[0]}"/>')
            if cnt > 0:
                lvl = 1 if cnt <= 2 else (2 if cnt <= 5 else (3 if cnt <= 10 else 4))
                if d_idx % 2 == 0:
                    dist = d_idx * (cols - 1) + d_idx + w_idx
                else:
                    dist = d_idx * (cols - 1) + d_idx + (cols - 1 - w_idx)
                pct = (dist / total_dist) * active_pct
                bucket = min(num_buckets - 1, max(0, int((pct / active_pct) * num_buckets)))
                active_cells.append(
                    f'<rect class="eat-{bucket}" x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="3" fill="{palette[lvl]}"/>'
                )

    snake_parts: list[str] = []
    for idx in range(5, -1, -1):
        delay = -idx * 0.07
        pad = idx * 0.8
        seg_size = cell - pad * 2
        op = max(0.35, 1.0 - idx * 0.12)
        snake_parts.append(
            f'<rect class="snake-seg" x="{pad:.1f}" y="{pad:.1f}" width="{seg_size:.1f}" height="{seg_size:.1f}" rx="3.5" '
            f'fill="{snake_colors[idx]}" opacity="{op:.2f}" style="animation-delay:{delay:.2f}s"/>'
        )

    legend_swatches: list[str] = []
    leg_start_x = 1044
    for i, col in enumerate(palette):
        legend_swatches.append(
            f'<rect x="{leg_start_x + i * 15}" y="195" width="10" height="10" rx="2" fill="{col}" stroke="{t["border"]}" stroke-width="0.6"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="222" viewBox="0 0 1200 222" role="img" aria-label="Contribution Activity Snake">
  <style>
    @keyframes snakeGlide {{
      {" ".join(glide_stops)}
    }}
    .snake-seg {{
      animation: snakeGlide {dur:.0f}s linear infinite;
      will-change: transform, opacity;
    }}
    {" ".join(bucket_css)}
  </style>

  <rect x="0.5" y="0.5" width="1199" height="221" rx="12" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>

  <text x="44" y="32" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" letter-spacing="1.1" fill="{t['text']}">CONTRIBUTION ACTIVITY</text>
  <text x="1156" y="32" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" fill="{t['text_muted']}">{metrics['total_contributions']:,} CONTRIBUTIONS  &#183;  {cols} WEEKS</text>

  <g>{"".join(bg_cells)}</g>
  <g>{"".join(active_cells)}</g>
  <g transform="translate({start_x:.1f}, {start_y:.1f})">
    {"".join(snake_parts)}
  </g>

  <text x="44" y="204" font-family="{FONT_MONO}" font-size="10.2" fill="{t['text_muted']}">Real GitHub contribution graph  &#183;  Glacier Slate palette</text>
  <text x="1036" y="204" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['text_muted']}">Less</text>
  {"".join(legend_swatches)}
  <text x="1125" y="204" font-family="{FONT_MONO}" font-size="10.2" fill="{t['text_muted']}">More</text>
</svg>
"""


def write_svg(path: pathlib.Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fullbody_uri = load_avatar_data_uri("fullbody-pose.png")
    chibi_uri = load_avatar_data_uri("chibi-pose.png")

    token = get_token()
    user = fetch_github_data(token, LOGIN)
    metrics = aggregate_metrics(user)

    count = 0
    for theme_name in ("dark", "light"):
        write_svg(OUT_DIR / f"hero-{theme_name}.svg", render_hero(metrics, theme_name, fullbody_uri))
        write_svg(OUT_DIR / f"telemetry-{theme_name}.svg", render_telemetry(metrics, theme_name))
        write_svg(OUT_DIR / f"stack-{theme_name}.svg", render_stack(theme_name))
        write_svg(OUT_DIR / f"footer-{theme_name}.svg", render_footer(theme_name, chibi_uri))
        write_svg(OUT_DIR / f"snake-{theme_name}.svg", render_contribution_snake(metrics, theme_name))
        count += 5

        for nav_slug, nav_svg in render_nav_pills(theme_name).items():
            write_svg(OUT_DIR / f"{nav_slug}-{theme_name}.svg", nav_svg)
            count += 1

        for project in FEATURED_PROJECTS:
            repo_data = metrics["repo_map"].get(project["repo"])
            write_svg(
                OUT_DIR / f"project-{project['slug']}-{theme_name}.svg",
                render_project_card(project, repo_data, theme_name),
            )
            count += 1

    print(
        f"Generated {count} profile SVGs for @{metrics['login']}: "
        f"{metrics['total_contributions']} contributions, "
        f"{metrics['current_streak']}d streak (best {metrics['longest_streak']}d), "
        f"{metrics['public_repos']} public repos, {metrics['total_stars']} stars."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
