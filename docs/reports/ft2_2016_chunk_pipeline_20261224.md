# FT2 2016 chunked preprocess pipeline

**Date:** 2026-12-24
**Scan:** 2026-12-24T07:25Z
**Claim level:** reported. Not VERIFIED, not ACCEPTED.

## Change

Year-level `2016_FORCING_OK` submit waiter stopped (SIGKILL so WPS metgrid **658259** was not scancelled). New operator `run_2016_chunk_pipeline.sh`: four 3-month chunks. WPS `real`, SWAN, and ROMS run together per chunk. Hindcast+post (`run_2015_range_cls_align.sbatch`) starts when that chunk’s forcing exists. Hindcast chunks stay `afterok` (warm-start). 2015 output kept.

| Chunk | Hindcast days | Prior |
|-------|---------------|-------|
| q1_2016 | 20160101–20160331 | 20151231 |
| q2_2016 | 20160401–20160630 | 20160331 |
| q3_2016 | 20160701–20160930 | 20160630 |
| q4_2016 | 20161001–20161231 | 20160930 |

## Live

- Metgrid 658259 still on DEV1 (Q4 days).
- Q1–Q3 metgrid on disk including pads; Q1–Q3 `real`/SWAN/ROMS arrays submitted (skip/wait).
- Q4 preprocess waiting for remaining metgrid.
- **No** q1_2016 hindcast job yet (forcing not complete). Period 2016 READY. Task RUNNING.
- Scratch gate passed (avail ~236 TiB, need 187).
