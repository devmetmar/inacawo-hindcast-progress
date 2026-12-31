# INACAWO Hindcast Progress Tracking

Operational source of truth for the internal INACAWO hindcast completion effort.

This repository tracks **progress, evidence, issues, and readiness**. It does **not** contain model source, dependencies, or scientific output files.

## Status

- Scope: 2015-01-01 to 2026-12-31, finished by the end of Q1 2027 (confirmed 2026-12-29, see [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) Q1).
- The historical period 1995-2014 is accepted.
- Unknown items are shown as `UNKNOWN` or `NOT_VERIFIED` — never assumed complete.
- Dataset locations use placeholders (`$CAWO_HINDCAST_BASE`, `$SCRATCH_HISTORICAL`); resolve them locally — do not commit absolute home/scratch paths.

## Dashboard

Two pages, regenerated with `python dashboard/generate.py`:

- **Progress** (`dashboard/public/index.html`), for everyone: forecast finish against the target, a row of key numbers, and a day map with one row per year and a mark on the day being simulated.
- **Status** (`dashboard/public/technical.html`), for the team: key numbers, progress through download, prep, model run and post-processing, what each running job is doing, issues, troubleshooting, job queue, running logs, input data per year, output per product with missing dates, and reports (one generated page each, under `dashboard/public/reports/`).

Open pages check for newer data every minute and reload by themselves.

Design direction is in [DESIGN.md](DESIGN.md); styles are in `dashboard/style.css` and the page script in `dashboard/page.js`. Fonts (Neuton, IBM Plex Mono, both SIL OFL) are served from `dashboard/public/assets/`. The theme is light by default; the button at the top right switches to dark and the browser remembers it.

"Files present" comes from directory listings. It does not mean verified or accepted.

See [docs/user_guide.md](docs/user_guide.md) for how to read the pages and update the data.

## Quick start

Assumes the hindcast conda env exists at `$HOME/inacawo-deps/miniforge3/envs/hindcast` and this repo is at `$HOME/inacawo-hindcast-progress`. `pytest` must be available in that environment or your user site.

```bash
# Prefer the hindcast conda environment
export PATH="$HOME/inacawo-deps/miniforge3/envs/hindcast/bin:$PATH"
cd "$HOME/inacawo-hindcast-progress"

python scripts/validate_data.py
python scripts/compute_progress.py
python dashboard/generate.py
# open dashboard/public/index.html

pytest -q
```

## Documentation map

| Document | Purpose |
|----------|---------|
| [DISCOVERY_REPORT.md](DISCOVERY_REPORT.md) | Phase 1 workspace/HPC/dataset findings |
| [AGENTS.md](AGENTS.md) | Rules for coding agents |
| [DESIGN.md](DESIGN.md) | Dashboard design direction |
| [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) | Owner decisions still required |
| [PROJECT_CHARTER.md](PROJECT_CHARTER.md) | Purpose, boundaries, rules |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to update tracking data |
| [docs/user_guide.md](docs/user_guide.md) | Day-to-day usage |
| [docs/progress_metrics.md](docs/progress_metrics.md) | How completion is calculated |

## Boundaries (mandatory)

- Modify **only** this repository for tracking work.
- Never launch, cancel, or alter HPC simulation jobs from here.
- Never commit credentials, tokens, NetCDF outputs, or sensitive full logs.
- Store **references** to scratch paths, not the datasets themselves.

## Remote

`origin` → `git@github.com:devmetmar/inacawo-hindcast-progress.git`

Do not push or change GitHub settings without explicit authorization.

## License

Copyright © 2026 Badan Meteorologi, Klimatologi, dan Geofisika (BMKG).
Proprietary. All rights reserved. See [LICENSE](LICENSE).
