# FT2 2016 forcing download progress

**Date:** 2026-12-22
**Audience:** `cawohdcst_ft2` operators
**Claim level:** reported (directory inventory at 2026-12-22T06:40:56Z). Not a CLS value comparison.
**Status:** Downloads still running in tmux `hindcast`. Staging is waiting. No 2016 production jobs. Not catalog VERIFIED and not scientifically ACCEPTED.

---

## Inventory (20160101–20170101, 367 days)

| Product | Complete | Missing | Span of complete days (not necessarily contiguous) |
|---------|---------:|--------:|-----------------------------------------------------|
| ERA5 surface | 367 | 0 | already complete at launch |
| ERA5 pressure-level | 30 | 337 | `20160101`–`20160130` |
| ERA5 waves | 87 | 280 | `20160101`–`20160327` |
| GLORYS | 334 | 33 | through early December; some late-Nov/Dec days still missing |
| WPS `real/` | 1 | 366 | `20160101` only (waits for ERA5) |
| SWAN bcs | 1 | 366 | `20160101` only |
| ROMS `ocnG` | 1 | 366 | `20160101` only |

ERA5 PL is the bottleneck. GLORYS is near the end of the year. Waves are into late March.

## Pipeline

| Window | State |
|--------|--------|
| `dl2016-glorys` | running (`get_glorys_reanalysis.py`) |
| `dl2016-era5` | running (`get_era5_pl_automate.py` and `get_era5_waves.py`) |
| `y2016-stage` | `STAGE_TRIAD_OK`; waiting for complete ERA5+GLORYS |
| `y2016-submit` | waiting for `2016_FORCING_OK` |
| Slurm queue | empty for this user |

Scratch avail ~265 TiB (gate 40). `f20151231` triad unchanged.

## What this note does not show

- It does not show 2016 hindcast days are running or finished.
- File counts are inventory only. Not integrity verification.
- WPS/SWAN/ROMS for 2016 have not started beyond the `20160101` pad from 2015.
