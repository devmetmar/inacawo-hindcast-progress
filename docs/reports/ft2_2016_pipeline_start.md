# FT2 2016 hindcast pipeline start

**Date:** 2026-12-22
**Audience:** `cawohdcst_ft2` operators
**Claim level:** reported (directory inventory, tmux process start, triad file counts). Not a CLS value comparison.
**Status:** 2016 production is **not** running yet. Downloads and staging are in tmux session `hindcast`. This is not catalog VERIFIED and not scientifically ACCEPTED.

---

## Warm start

| Item | Evidence |
|------|----------|
| Prior day | `f20151231` |
| ROMS rst | present, 14 GiB (`>= 10 GB` gate) |
| WRF rst | 5952 files at 2016-01-01 12Z |
| SWAN rst | 672 files `swan_rst.20160101.120000.dat*` |
| Mode | continuing, no `--day1`, `NRREC=-1` |

January 2015 postprocess gaps do not block this chain.

## Forcing at launch (20160101–20170101, 367 days)

| Product | Complete | Missing |
|---------|---------:|--------:|
| ERA5 surface | 367 | 0 |
| ERA5 pressure-level | 1 | 366 |
| ERA5 waves | 1 | 366 |
| GLORYS | 1 | 366 |
| WPS `real/` | 1 | 366 |
| SWAN bcs | 1 | 366 |
| ROMS `ocnG` | 1 | 366 |

CLS has no ERA5 after `20160101`. The failed 2016–2025 download is not restarted.

## tmux `hindcast` windows

- `dl2016-glorys` → `logs/hindcast/run_2016_glorys_download.sh`
- `dl2016-era5` → `logs/hindcast/run_2016_era5_download.sh` (`era5-pl,era5-waves`, skip sfc)
- `y2016-stage` waits for files, then WPS/SWAN/ROMS, prints `2016_FORCING_OK`
- `y2016-submit` waits for that gate, then six `afterok` DEV1 jobs

Logs: `$HOME/inacawo-iht/logs/hindcast/y2016_*_latest.log`

## Planned batches (not submitted until forcing OK)

| Label | Days | Prior |
|-------|------|-------|
| `jan_feb_2016` | 20160101–20160229 | 20151231 |
| `mar_apr_2016` | 20160301–20160430 | 20160229 |
| `may_jun_2016` | 20160501–20160630 | 20160430 |
| `jul_aug_2016` | 20160701–20160831 | 20160630 |
| `sep_oct_2016` | 20160901–20161031 | 20160831 |
| `nov_dec_2016` | 20161101–20161231 | 20161031 |

## What this note does not show

- It does not show 2016 hindcast days are finished.
- Directory gaps above are inventory only.
- Scientific acceptance is unchanged.
