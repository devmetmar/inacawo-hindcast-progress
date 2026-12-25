# FT2 2016 pipeline resume

**Date:** 2026-12-24
**Claim level:** reported (directory inventory, tmux processes, Slurm WPS array). Not VERIFIED, not ACCEPTED.

## Forcing

ERA5 pressure-level gap `20160811` filled: both GRIB parts present (`ERA5_2016_DOWNLOAD_OK`). Surface, waves, and GLORYS remain complete for 20160101–20170101.

## Staging / submit

- Year-aware scratch gate at start: avail 248 TiB, remaining_days 366, need 187 TiB (410 GiB/day + 40 residual). Passed. 2015 output kept.
- Warm-start triad `f20151231` rechecked: wrfrst 5952, swan 672, ROMS rst 14.6 GiB.
- `STAGE_TRIAD_OK` and `STAGE_DOWNLOADS_OK` at 2026-12-24T04:17Z.
- WPS ungrib array submitted (job 657892, DEV1, 20160102–20170101). SWAN/ROMS and `2016_FORCING_OK` not yet reached.
- Submit waiter running in tmux `y2016-submit`; six hindcast batches not sbatched until `2016_FORCING_OK`.
- Period 2016 stays READY until those six jobs exist. Task RUNNING.

## Not done

- No 2016 `fYYYYMMDD` hindcast or postprocess products.
- ft2 January 2015 gap unchanged (CLS already holds that month).
