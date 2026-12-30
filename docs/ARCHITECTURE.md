# Darknova Glacier & Arcane Obsidian Profile Architecture

This repository renders the GitHub profile page for `@The-darknova` using zero-dependency, pure-SVG animated graphics harmonized with the bespoke detached character avatars in `assets/avatars/`.

## Design System Tokens

Sampled directly from the character artwork (glacier-ice shirt `#9ACCDD`, slate-teal tie `#5D7B86`, espresso knit vest `#2D1F1B` / `#50342A`, and smoking grimoire):

| Token | Dark Mode | Light Mode | Role |
| :--- | :--- | :--- | :--- |
| Background | `#080c14` / `#0d1422` | `#f8fafc` / `#f1f5f9` | Canvas & subtle gradient depth |
| Card | `#0f172a` | `#ffffff` | Primary module containers |
| Card Soft | `#131d33` | `#f8fafc` | Inner KPI pods and pillar columns |
| Glacier Blue (`cyan`) | `#38bdf8` | `#0284c7` | Primary accent, shirt glint, orbital ring |
| Arcane Teal (`teal`) | `#2dd4bf` | `#0d9488` | Tie accent, grimoire aura, defense pillar |
| Twilight Indigo (`indigo`) | `#818cf8` | `#4f46e5` | Cosmic Darknova glow & systems pillar |
| Grimoire Amber (`amber`) | `#f59e0b` | `#d97706` | Warm highlight matching espresso vest & fuel |
| Emerald | `#10b981` | `#059669` | Live status indicator & sync state |

## Pipeline Overview

1. **Character Cutouts (`assets/avatars/`)**:
   - `bust-front.png` (`448x440`): Anchored cleanly in the hero orbital stage.
   - `fullbody-pose.png` (`203x440`): Showcased in the Operator Dossier panel with an arcane aura behind the smoking grimoire.
   - `chibi-pose.png` (`153x280`): Standing on the right wave of the closing footer.
   - All three are embedded into the generated SVGs as inline base64 PNG data URIs so `scripts/generate_assets.py` stays pure stdlib Python.

2. **Generator (`scripts/generate_assets.py`)**:
   - Standard-library Python 3 only (no external packages).
   - Queries the GitHub GraphQL API strictly for `privacy: PUBLIC` non-fork repositories.
   - Emits 26 paired `-dark.svg` and `-light.svg` modules into `assets/generated/`:
     - `hero-{dark,light}.svg`: Orbital hero banner featuring `bust-front.png` and live bio.
     - `dossier-{dark,light}.svg`: Operator Dossier featuring `fullbody-pose.png` and 4 spec rows.
     - `telemetry-{dark,light}.svg`: KPI pods, 16-week contribution velocity sparkline, and top languages bar.
     - `project-<slug>-{dark,light}.svg`: 6 clickable flagship mission cards with live stars, forks, language, and last push date.
     - `stack-{dark,light}.svg`: 4-pillar engineering stack matrix.
     - `snake-{dark,light}.svg`: Native zero-dependency animated contribution snake in the Glacier/Teal palette.
     - `divider-{dark,light}.svg`: Flowing glacier-cyan to teal to indigo section dividers.
     - `footer-{dark,light}.svg`: Dual-wave animated closing footer featuring `chibi-pose.png`.
   - Uses pure SVG and CSS `@keyframes` (no `<script>`, no `<foreignObject>`) so GitHub renders animations reliably.

3. **Automated Sync Workflow (`.github/workflows/update-profile.yml`)**:
   - Runs every 12 hours (`0 */12 * * *`), on manual dispatch, or when `scripts/**` or the workflow file changes.
   - Executes `python3 scripts/generate_assets.py` with zero third-party Docker action dependencies.
   - Commits `assets/generated/` only when content changes, with `[skip ci]` to prevent loops.
