# FT2 2015 internal postprocess inventory

**Date:** 2026-12-22
**Audience:** `cawohdcst_ft2` operators
**Claim level:** reported (directory names and NetCDF file counts under `$CAWO_HINDCAST_BASE/cawo_post` at 2026-12-22). Not a CLS value comparison.
**Status:** February–December 2015 day directories are present for `ocean2d`, `ocean3d`, `wrf2d`, and `wrf3d`. January is incomplete (days 8–12 and 14–31 missing). Job `647984` (`nov_dec_2015`) COMPLETED with marker `NOV_DEC_2015_CLS_ALIGN_OK`. This is not catalog integrity VERIFIED and not scientifically ACCEPTED.

---

## Scope

| Item | Evidence |
|------|----------|
| Location | `$CAWO_HINDCAST_BASE/cawo_post/{ocean2d,ocean3d,wrf2d,wrf3d}` |
| Scan | 2026-12-22 directory names; `.nc` counts per day directory |
| Complete-day gate | `ocean2d` 24 files; `ocean3d` / `wrf2d` / `wrf3d` 8 files |
| November–December | Job `647984` COMPLETED 2026-12-21T14:28:46, elapsed `1-12:00:29`, `DAYS_OK=61`, `STAGE_VERIFY_OK` |
| Queue | `squeue` for this user was empty at the scan |

## Inventory (2015 calendar, 365 days)

| Month | Days | `ocean2d` dirs | complete `ocean2d` (24) | `ocean3d` (8) | `wrf2d` (8) | `wrf3d` (8) |
|-------|-----:|---------------:|------------------------:|--------------:|------------:|------------:|
| 2015-01 | 31 | 8 | 7 | 8 | 8 | 8 |
| 2015-02 | 28 | 28 | 28 | 28 | 28 | 28 |
| 2015-03 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-04 | 30 | 30 | 30 | 30 | 30 | 30 |
| 2015-05 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-06 | 30 | 30 | 30 | 30 | 30 | 30 |
| 2015-07 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-08 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-09 | 30 | 30 | 30 | 30 | 30 | 30 |
| 2015-10 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-11 | 30 | 30 | 30 | 30 | 30 | 30 |
| 2015-12 | 31 | 31 | 31 | 31 | 31 | 31 |
| **Total** | **365** | **342** | **341** | **342** | **342** | **342** |

NetCDF file totals in those 2015 day directories: `ocean2d` 8192, `ocean3d` 2736, `wrf2d` 2736, `wrf3d` 2736.

January directories present: `20150101`–`20150107` (CLS-aligned week 1, `ocean2d` 24 files) and `20150113` (legacy sample; `ocean2d` 8/24, other products 8/8). Missing January days: `20150108`–`20150112` and `20150114`–`20150131`.

## Orchestrator jobs (sacct)

| Job | Name | State | Start | End | Elapsed |
|-----|------|-------|-------|-----|---------|
| `633132` | `jan2015_w1_cls` | COMPLETED | 2026-12-10T03:47:34 | 2026-12-10T08:36:00 | 04:48:26 |
| `635614` | `feb_mar_apr_15` | COMPLETED | 2026-12-11T10:03:43 | 2026-12-12T23:11:17 | 1-13:07:34 |
| `635615` | `may_jun_2015` | COMPLETED | 2026-12-12T23:11:18 | 2026-12-14T11:31:06 | 1-12:19:48 |
| `647982` | `jul_aug_2015` | COMPLETED | 2026-12-17T03:13:24 | 2026-12-18T16:12:46 | 1-12:59:22 |
| `647983` | `sep_oct_2015` | COMPLETED | 2026-12-18T16:12:46 | 2026-12-20T02:28:17 | 1-10:15:31 |
| `647984` | `nov_dec_2015` | COMPLETED | 2026-12-20T02:28:17 | 2026-12-21T14:28:46 | 1-12:00:29 |

## What this note does not show

- It does not show that calendar year 2015 is finished. Twenty-three January days have no internal postprocess directories.
- Directory presence is inventory only. It is not integrity verification and not scientific acceptance.
- `created_at` remains UNKNOWN. Filesystem mtime is not used as creation evidence.
- CLS 2015 postprocessed coverage still ends on 2015-01-31. This note does not compare February–December values with CLS.

## Open items

- Produce and postprocess `20150108`–`20150112` and `20150114`–`20150131`.
- Replace or complete the `20150113` `ocean2d` sample (8 files vs 24).
- Catalog `integrity_status` and scientific acceptance stay `NOT_VERIFIED` / `NOT_VALIDATED`.
