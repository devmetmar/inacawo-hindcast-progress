# FT2 scratch cleanup

**Date:** 2026-12-29
**Audience:** hindcast team and managers
**Claim level:** reported. Inventory, schema/open checks, dry-run sizes, prune log, quota, and filesystem checks from 2026-12-29T11:21Z to 13:01Z, plus later read-only rechecks at 2026-12-30T02:36Z and 2027-01-02T07:17Z.
**Status:** Approved prune completed on 2026-12-29. Later rechecks are recorded below. Catalog status is unchanged. Not VERIFIED, not ACCEPTED.

---

## Summary

Scratch on account `cawohdcst_ft2` was pruned after the user approved the dry-run delete lists. The cleanup kept production postprocessed products and removed bulky raw history, completed-day run directories, selected WPS intermediates, `pre_cls_align` backups, and previously confirmed leftovers.

Eligible window at execution: **461 days**, `20150201`–`20151230` (333 days) and `20160101`–`20160507` (128 days).

Dry-run estimate: **3,355,180** files/entries and **225.85 TiB**. FT2 quota was **274.8T / 4,598,553 files** immediately before deletion at 12:38Z, **141.1T / 1,249,021 files** at 12:59Z, and **124.7T / 1,249,030 files** at 13:01Z. The later quota drop is reported Lustre accounting catch-up. `/scratch` moved from 93% / 138T free to 86% / 287T free.

A later reading at 2026-12-30T02:36Z found `/scratch` at **69%** with **618T** free, and FT2 quota at **62.94T / 1,460,826 files**. The 461 pruned days were still sparse. A further reading at 2027-01-02T07:17Z found `/scratch` at **73%** with **540T** free, and FT2 quota at **131.7T / 2,840,911 files**. The 461 pruned days were still sparse. Full raw history had grown again on later 2016 days.

This note records an operational cleanup. It does not raise any dataset to integrity VERIFIED or scientific ACCEPTED.

## Decision and approval

The user asked for an aggressive cleanup after each hindcast day was finished and postprocessed, following the files still kept on account `cawohdcst`. The agreed rule was:

- delete bulky raw history and the run directory only after that day’s post products passed the agreed pattern
- keep the ROMS restart file, production `cawo_post`, WPS `real/`, and forcing inputs
- stop after dry-run, show the exact delete commands, and wait for explicit approval

Plan confirmation was not treated as delete permission. The dry-run lists and commands were shown first. The user then approved deletion.

## Gate used before a day could lose history

A day `YYYYMMDD` was eligible only if all of these were true at execution time:

1. Raw complete in `cawo_output/fYYYYMMDD/`:
   - 24 `cawo_g2.8.0_his_YYYYMMDD_12_00002.nc` … `_00025.nc`
   - 25 `wrfhtr_d01_*` from `YYYY-MM-DD_12:00:00` through the next day `12:00:00`
   - 25 `wrfplev_d01_*` on the same window
   - `cawo_g2.8.0_rst_YYYYMMDD_12.nc` present
2. Post complete in `cawo_post/{ocean2d,ocean3d,wrf2d,wrf3d}/fYYYYMMDD/`:
   - `ocean2d` 24 hourly files, 13:00 through next-day 12:00
   - `ocean3d`, `wrf2d`, `wrf3d` 8 files each at 15/18/21/00/03/06/09/12
3. Schema/open clean against [`docs/postprocessed_product_specification.md`](../postprocessed_product_specification.md):
   - grid `ROW=1201`, `COL=2201`
   - `ocean2d` `NVARS=21`, includes `sea_surface_wave_mean_period`, excludes `wind_sea_wlen` and `prim_swell_wlen`
   - `ocean3d` 5 variables / 9 levels
   - `wrf2d` 13 variables, `ACCUM_PCP_TOT` units `mm`
   - `wrf3d` 5 variables / 6 levels, filenames `inacawo_hindcast_wrf3d_*`
   - file opens and the first data variable reads
4. No live job was reading or writing that day
5. The day was not the current 2016 restart day

`20150113` failed this gate: `ocean2d` is still 8 files, `wrf3d` files are still named `post3d_*`, and there is no ROMS restart.

## Timeline

| Time (UTC) | Event |
|---|---|
| 11:21Z | First eligible-list rebuild. Running day was then `f20160507`. |
| 11:21Z–12:10Z | Schema/open of 459 days / 22,032 post files: 0 issues. |
| 12:11Z | Chain had moved. `f20160508` was running; `f20160506` post was complete. |
| 12:11Z–12:12Z | Follow-up schema/open of `f20160506` and `f20160507`: 96 files, 0 issues. Eligible list rebuilt to 460 days through `f20160506`. |
| 12:12Z–12:17Z | Dry-run of paths and sizes. Abort list empty. |
| 12:18Z | `f20160507` post finished and was no longer the restart day. It was added after a fresh completeness check. Final eligible list: 461 days through `f20160507`. |
| 12:19Z | Delete commands shown. No files deleted. |
| 12:38Z | User approved deletion. Live recheck: `HDCST-FT` `f20160509`, post writing `f20160508`, 2018 `run_real` in progress. |
| 12:38:50Z | Prune started. Pre-delete quota 274.8T / 4,598,553 files. |
| 12:40:01Z–12:40:10Z | Phase 1: raw history delete. |
| 12:40:11Z | Phase 1b: 461/461 restart files still present; sample history files gone. |
| 12:40:11Z–12:57:40Z | Phase 2: eligible run directories deleted. |
| 12:57:40Z–12:59:00Z | Phase 3: WPS intermediates, backups, leftovers deleted. |
| 12:59:26Z | Post-prune verification: 0 issues. |
| 13:01:48Z | Later quota reading 124.7T / 1,249,030 files. `HDCST-FT` then running `f20160510`. |

The 2016 chain advanced during the work. The delete lists were rebuilt before dry-run and rechecked again immediately before deletion. Days that became live were left untouched.

## What was deleted on each eligible day

For each eligible `fYYYYMMDD`:

Deleted from `cawo_output/fYYYYMMDD/`:

- 24 ROMS/SWAN history files
- 25 `wrfhtr_d01_*` files
- 25 `wrfplev_d01_*` files

Kept in the same directory:

- `cawo_g2.8.0_rst_YYYYMMDD_12.nc`

Deleted entirely:

- `cawo_hindcast_run/fYYYYMMDD`, including `wrfrst*`, `swan_rst*`, `wrfout*`, namelists, binaries, and logs

Kept:

- production post directories `cawo_post/{ocean2d,ocean3d,wrf2d,wrf3d}/fYYYYMMDD`

Sample after prune: `cawo_output/f20150630/` contains only `cawo_g2.8.0_rst_20150630_12.nc`, and `cawo_hindcast_run/f20150630` is gone.

## Dry-run inventory

All sizes below are the dry-run `du`/`stat` inventory, not the later quota delta.

| Set | Count | Size |
|---|---|---|
| Raw history files | 34,114 files | 120.67 TiB |
| Eligible run dirs | 461 dirs / 3,097,204 entries | 47.15 TiB |
| WPS `metgrid` + `ungrib` | 1,112 dirs / 61,078 entries | 19.71 TiB |
| Output `pre_cls_align` backups | 132 dirs / 9,799 entries | 35.91 TiB |
| Post `pre_cls_align` backups | 113 dirs / 904 entries | 0.23 TiB |
| Confirmed leftovers | 15 paths / 152,081 entries | 2.17 TiB |
| **Delete total** | **3,355,180** | **225.85 TiB** |
| ROMS restart files kept on eligible days | 461 files | 6.11 TiB |

Dry-run abort checks:

- every delete path stayed under `$SCRATCH_FT2`
- no restart file was in the history delete list
- no production `cawo_post/fYYYYMMDD` directory was in the delete list
- no keep restart file was missing
- no listed delete path was missing

## WPS intermediates

WPS prune removed only `metgrid/` and `ungrib/`, and only when `real/` contained regular files `wrfinput_d01`, `wrfbdy_d01`, and `wrflowinp_d01`. `real/` was kept.

| Year | Days pruned | Paths |
|---|---|---|
| 2015 | 214 days that still had intermediates and `real_ok` | 428 |
| 2016 | `20160101`–`20161207`, 342 days with `real_ok` | 684 |
| **Total** | | **1,112** |

Skipped:

- 2016 days `20161208`–`20161231` (24 days) because `real/` was incomplete. Example at 13:01Z: `era5_20161208` still had `metgrid`, `ungrib`, and `real`, and `wrfbdy_d01` was still missing.
- all `era5_2017*`, `era5_2018*`, and `era5_2019*` because the later-year WPS campaign was running. At execution, `run_real` was writing 2018. At 13:01Z, `era5_20180103` still had `metgrid`, `ungrib`, and `real`.

The helper `logs/hindcast/year_input_lib.bash` refuses 2016 WPS prune, so the execution used the explicit path list.

## Backups and leftovers

Output `pre_cls_align` backups removed: 132 directories.

- `f20150101`–`f20150107` `.pre_cls_align_20261210_034735`
- `f20150301`–`f20150430` `.pre_cls_align_20261211_100345`
- `f20150501`–`f20150630` `.pre_cls_align_20261212_231120`
- `f20160103.pre_cls_align_20261225_034913`
- `f20160402.pre_cls_align_20261228_073956`
- `f20160402.pre_cls_align_20261228_073956.1`

Post `pre_cls_align` backups removed: 113 directories.

- `cawo_post/{ocean2d,ocean3d,wrf2d,wrf3d}/f20150201`–`f20150228` `.pre_cls_align_20261211_100345`
- `cawo_post/ocean2d/f20150630.pre_cls_align_20261212_231120`

These backup folders were also the copies that should not be taken to MANDALA with a full `cawo_post` tree. Production post directories were not deleted.

Confirmed leftovers removed, with dry-run sizes:

| Path | Dry-run size | Entries |
|---|---|---|
| Old personal folders (3) | 2.09 TiB | 151,343 |
| `$SCRATCH_FT2/mercator` | 33 GiB | 351 |
| `$SCRATCH_FT2/LO_data` | 35 GiB | 375 |
| `$SCRATCH_FT2/out.txt` | 897 KiB | 1 |
| `$SCRATCH_FT2/roms_diff.txt` | 1.3 KiB | 1 |
| `$SCRATCH_FT2/swan_diff.txt` | 100 KiB | 1 |
| `$SCRATCH_FT2/TEST1.txt` | 5.4 KiB | 1 |
| `$SCRATCH_FT2/TEST2.txt` | 3.3 KiB | 1 |
| `$SCRATCH_FT2/testdir_diff.txt` | 55 KiB | 1 |
| `$SCRATCH_FT2/wrf_diff.txt` | 536 B | 1 |
| `inacawo-iht/tm01_feb2015_backup_f20150201` | 6.6 GiB | 2 |
| `inacawo-iht/tm01_test_backup_f20150630` | 6.6 GiB | 2 |
| `inacawo-iht/src_tarballs/inacawo_coawst_src.tar.gz.pre_tm01_20261203` | 218 MiB | 1 |

The production tarball `inacawo_coawst_src.tar.gz` was kept.

## Days and trees kept, and why

| Path / day | Why it was kept | State at 13:01Z |
|---|---|---|
| `f20141231` | Sparse CLS warm-start source for `20150101` | output has only ROMS rst; run dir present |
| `f20150101`–`f20150107` | January 2015 CLS-aligned reference week; prune window started at `20150201` | full raw 75 files and run dir still present |
| `f20150113` | Post pattern failed; raw needed if post is rewritten | 24 his + 25 wrfhtr + 25 wrfplev, no rst, no run dir |
| `f20150131` | Sparse CLS warm-start source for February 2015 | output has only ROMS rst; run dir present |
| `f20151231` | 2015 year-end day and 2016 warm-start source | full raw 75 files and run dir still present |
| `f20160508` | Restart / recently completed day at delete time | full raw and run dir still present |
| `f20160509` | Restart source for the next live day | full raw and run dir still present |
| `f20160510` | Running hindcast day at 13:01Z | run dir present; raw still being written |
| Production `cawo_post` | Delivery products | eligible days still 24/8/8/8 |
| `cawo_input/{era5,era5_waves,mercator,swan_bcs,roms_forcing}` | Forcing and downloads | present |
| `$SCRATCH_FT2/data` | Offline input | present |
| `qc_quarantine` | QC hold area | present |
| Unconfirmed leftovers `LO_output`, `LO_roms`, `tmp`, `src`, `varinfo_list.p`, `data`, `inacawo-deps-cache` | Not approved for deletion | left in place |
| `cawohdcst` and `cawohdcst_ft` scratch | Other accounts | not touched |

January 1–7 currently have complete raw and post counts. They were kept by the January exclusion, not because the post gate failed.

## Execution method

The prune ran in three phases after a path precheck:

1. Delete the 34,114 history files. Then confirm every eligible day still had its ROMS restart and that a sample history file was gone.
2. Delete the 461 eligible run directories.
3. Delete WPS intermediates, `pre_cls_align` backups, and confirmed leftovers.

Phase 1 took 9 seconds. Phase 2 took about 17.5 minutes. Phase 3 took 80 seconds. Total prune wall time was about 20 minutes, from 12:38:50Z to 12:59:00Z.

## Verification after prune

Reported checks at 12:59:26Z, with a later sample at 13:01:48Z:

- 461/461 eligible days still have `cawo_g2.8.0_rst_YYYYMMDD_12.nc`
- eligible output dirs no longer contain `his`, `wrfhtr`, or `wrfplev`
- eligible run dirs are gone
- production post counts remain 24/8/8/8 on the eligible days
- no `pre_cls_align` directory remains under `cawo_output` or `cawo_post`
- listed WPS, backup, and leftover delete paths are gone
- sample post files opened:
  - `ocean2d` `f20150201` 13:00
  - `ocean2d` `f20150630` 13:00
  - repaired `wrf3d` `f20160401` 2016-04-02 06:00
  - `ocean2d` `f20160507` 13:00
  - keep-day `ocean2d` `f20150101` 13:00
- restart triad for the then-running day was present on `f20160509`: ROMS rst, 5952 `wrfrst`, 672 `swan_rst`
- keep samples still matched the intended state: `f20150101` still had 75 raw files and its run dir; `f20150201` had only the restart file
- `y2016`, `y2016pre`, `HDCST-FT`, forcing, post, and 2018 `run_real` were still in the queue after the prune

At 13:01Z a separate `qc_post` array was also running. That job was not part of this cleanup.

## Quota and filesystem

| Check | FT2 quota | FT2 files | `/scratch` |
|---|---|---|---|
| Immediately before prune, 12:38:50Z | 274.8T | 4,598,553 | 93%, 138T free |
| Just after prune, 12:59Z | 141.1T | 1,249,021 | 87%, 270T free |
| Later reading, 13:01:48Z | 124.7T | 1,249,030 | 86%, 287T free |
| Recheck, 2026-12-30T02:36Z | 62.94T | 1,460,826 | 69%, 618T free |
| Recheck, 2027-01-02T07:17Z | 131.7T | 2,840,911 | 73%, 540T free |

The dry-run size of 225.85 TiB is the inventory of deleted paths. The quota change is smaller in the first post-prune reading and larger a few minutes later, which is consistent with delayed Lustre accounting. File count fell by about 3.35 million, matching the dry-run file/entry count.

The 30 December FT2 total near 63T is closer to the dry-run remainder than the 124.7T reading just after the prune. Shared `/scratch` free space also rose by more than FT2 alone, so other accounts and delayed filesystem accounting are part of the 69% figure. The 2 January rise in FT2 usage and file count matches later 2016 raw history being written again.

## Later rechecks

These later checks are reported live readings. They do not change catalog status.

### 2026-12-30T02:36Z

- `/scratch`: 69% used, 1.4P used, 618T free
- FT2 quota: 62.94T and 1,460,826 files
- Group `cls_ext`: 227T
- 2015 `20150201`–`20151230`: 333 days still had only the ROMS restart; run dirs were gone
- 2016 `20160101`–`20160507`: 128 days still sparse
- Keep days were unchanged: January 1–7, `20150113`, `20151231`
- Production `cawo_post` was still present
- Confirmed leftovers were still gone
- Forcing inputs and `$SCRATCH_FT2/data` were still present
- Running day: `f20160602`
- Post was writing `f20160601` (`ocean2d` 16/24)
- Restart triad on `f20160601` was present: ROMS rst, 5952 `wrfrst`, 672 `swan_rst`
- Full raw was accumulating again on 25 days, `20160508`–`20160601`

### 2027-01-02T07:17Z

- `/scratch`: 73% used, 1.4P used, 540T free
- FT2 quota: 131.7T and 2,840,911 files
- Group `cls_ext`: 295.7T
- 2015 `20150201`–`20151230`: 333/333 days still have only the ROMS restart; run dirs are gone
- 2016 `20160101`–`20160507`: 128/128 days still sparse
- Sample pruned days `f20150201`, `f20150630`, `f20151230`, `f20160101`, and `f20160507` still have post counts 24/8/8/8
- Keep days are unchanged: `f20141231` and `f20150131` still have only the ROMS restart and a run dir; January 1–7 and `20151231` still have 75 raw files and a run dir; `f20150113` still has 74 files, no restart, and no run dir
- No `pre_cls_align` directory remains under `cawo_output` or `cawo_post`
- Confirmed leftovers such as `$SCRATCH_FT2/mercator`, `$SCRATCH_FT2/LO_data`, and the old personal folders are still gone
- Forcing inputs and `$SCRATCH_FT2/data` are still present
- Running day: `f20161016` (`HDCST-FT`)
- Post is writing `f20161015` (`ocean2d` 14/24, `ocean3d` 5/8, `wrf2d` 8/8, `wrf3d` 8/8)
- Restart triad on `f20161015` is present: ROMS rst, 5952 `wrfrst`, 672 `swan_rst`
- Full raw is present again on 161 days, `20160508`–`20161015`. Those later days still keep run dirs. Sample later post counts: `f20160601` and `f20160901` and `f20161014` are 24/8/8/8
- WPS `real/` is still present on the 2015 and 2016 sample days. Current WPS tree: 2015 has 341 days with `real_ok` and no `metgrid`/`ungrib`; 2016 has 366 days with `real_ok`, of which 26 days still have `metgrid` and `ungrib` (`20161205`, `20161207`, and `20161208`–`20161231`). The 29 December prune skipped 2017–2019 WPS. Those years now also show `real_ok` and no `metgrid`/`ungrib`. That later WPS state is a separate observation, not part of the 29 December delete list.

`y2016`, `HDCST-FT`, forcing, and post jobs were in the queue at the 2 January reading.

## Consequences and limits

- The 461 pruned days can no longer be re-postprocessed from FT2 raw history. Production `cawo_post` and the ROMS restart files remain.
- Completed-day WRF and SWAN restart shards for those 461 days were removed with the run directories. The live 2016 chain still has the current restart triad.
- Rollback to pre-`cls_align` raw or post copies is no longer available from the deleted backup folders.
- Days after `20160507` still keep full raw output until they later pass the same gate. At 2027-01-02T07:17Z that later raw window was `20160508`–`20161015`, with `20161016` still running.
- Schema/open and file counts do not prove scientific quality. The earlier full-file QC note remains a separate reported check, and files written after that QC window were not re-read in full here.
- Catalog YAML, `integrity_status`, and scientific acceptance were not changed.
- This cleanup does not stop later 2016 raw growth. New days continue to write full history until a later prune.

## Related notes

- [`docs/postprocessed_product_specification.md`](../postprocessed_product_specification.md)
- [`docs/reports/ft2_postprocessed_qc_20261229.md`](ft2_postprocessed_qc_20261229.md)
- [`docs/reports/ft2_2015_year_inventory_20261222.md`](ft2_2015_year_inventory_20261222.md)
