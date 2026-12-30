# Darknova Telemetry Profile Architecture

This repository renders the GitHub profile page for `@The-darknova` using zero-dependency, pure-SVG animated graphics that update automatically via GitHub Actions.

## Design System Tokens

| Token | Dark Mode | Light Mode | Role |
| :--- | :--- | :--- | :--- |
| Background | `#070913` / `#0b1021` | `#f8fafc` / `#f1f5f9` | Canvas & subtle gradient depth |
| Card | `#0d1326` | `#ffffff` | Primary module containers |
| Card Soft | `#111936` | `#f8fafc` | Inner KPI pods and pillar columns |
| Cyan | `#22d3ee` | `#0891b2` | Primary telemetry & orbital accent |
| Violet | `#a855f7` | `#6d28d9` | Mid-spectrum gradient & highlights |
| Magenta | `#ec4899` | `#db2777` | Peak sparkline & supernova accent |
| Emerald | `#10b981` | `#059669` | Live status indicator & sync state |

## Pipeline Overview

1. **Generator (`scripts/generate_assets.py`)**:
   - Standard-library Python 3 only (no external packages).
   - Queries the GitHub GraphQL API strictly for `privacy: PUBLIC` non-fork repositories.
   - Emits paired `-dark.svg` and `-light.svg` modules into `assets/generated/`:
     - `hero-{dark,light}.svg`: Animated supernova hero banner with live bio.
     - `telemetry-{dark,light}.svg`: KPI pods, 16-week contribution velocity sparkline, and top languages bar.
     - `project-<slug>-{dark,light}.svg`: 6 clickable flagship mission cards with live stars, forks, language, and last push date.
     - `stack-{dark,light}.svg`: 4-pillar engineering stack matrix.
     - `snake-{dark,light}.svg`: Native zero-dependency animated contribution snake matching the Darknova palette.
     - `divider-{dark,light}.svg`: Flowing aurora section dividers.
     - `footer-{dark,light}.svg`: Dual-wave animated closing footer.
   - Uses pure SVG and CSS `@keyframes` (no `<script>`, no `<foreignObject>`) so GitHub renders animations reliably.

2. **Automated Sync Workflow (`.github/workflows/update-profile.yml`)**:
   - Runs every 12 hours (`0 */12 * * *`), on manual dispatch, or when `scripts/**` or the workflow file changes.
   - Executes `python3 scripts/generate_assets.py` with zero third-party Docker action dependencies.
   - Commits `assets/generated/` only when content changes, with `[skip ci]` to prevent loops.

## Customization

- **Featured Projects**: Edit `FEATURED_PROJECTS` in `scripts/generate_assets.py` and keep the matching card links in `README.md`.
- **Stack Pills**: Edit `STACK_PILLARS` in `scripts/generate_assets.py`.
- **Private Contribution Counts**: By default, the workflow uses the built-in `GITHUB_TOKEN`. To include private contribution activity counts in the calendar totals (without exposing any private repo names), create a fine-grained PAT with read-only access and save it as the repository secret `PROFILE_TOKEN`.
