# FT2 2016 forcing download progress

**Date:** 2026-12-24
**Audience:** operators
**Claim level:** reported (directory inventory at 2026-12-24T03:24:47Z plus preprocess log). Not integrity verification, not scientific acceptance.
**Status:** 2016 production is **not** running. ERA5 download and staging **stopped**. No `2016_FORCING_OK`. No 2016 `fYYYYMMDD` run dirs or postprocess products.

---

## Inventory (20160101–20170101, 367 days)

| Product | Complete | Missing | Notes |
|---------|---------:|--------:|-------|
| ERA5 surface | 367 | 0 | contiguous |
| ERA5 pressure-level | 366 | 1 | missing `20160811` (`era5_pl_part2.grib` absent; `part1` present) |
| ERA5 waves | 367 | 0 | contiguous |
| GLORYS | 367 | 0 | `GLORYS_2016_DOWNLOAD_OK` at 2026-12-22T06:53:46Z |
| WPS `real/` | 1 | 366 | `20160101` only |
| SWAN bcs 340 | 1 | 366 | `20160101` only |
| ROMS `ocnG` | 1 | 366 | `20160101` only |

Scratch avail ~249 TiB (gate 40). Warm-start triad `f20151231` was not re-counted this scan.

## Pipeline

| Window / process | State |
|------------------|--------|
| `dl2016-glorys` | finished OK 2026-12-22T06:53:46Z; process not running |
| `dl2016-era5` | failed 2026-12-23T14:37:07Z (`preprocess` rc=1) |
| `y2016-stage` | `STAGE_TRIAD_OK` then error: download processes exited before ERA5+GLORYS complete |
| `y2016-submit` | error 2026-12-23T14:38:02Z: staging exited before `2016_FORCING_OK` |
| Slurm queue | empty (`hpc_20261224T033010`, 0 jobs) |

tmux session `hindcast` still has the four windows, but the download/stage/submit scripts are not running.

ERA5 failure (reported from preprocess log): CDS HTTPS `SSLEOFError` / `MaxRetryError` while retrieving pressure-level for `20160811`. Waves for that day are on disk.

## 2015 January gap

Unchanged vs 2026-12-22 scan: ocean2d still missing 23 January days (`20150108`–`20150112`, `20150114`–`20150131`); `20150113` ocean2d still 8 files. Not part of the 2016 pipeline.

## What this note does not show

- It does not show 2016 hindcast days are running or finished.
- File counts are inventory only. Not checksum verification.
- WPS/SWAN/ROMS for 2016 have not started beyond the `20160101` pad from 2015.
