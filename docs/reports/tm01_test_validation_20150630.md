# TM01 / `sea_surface_wave_mean_period` fix — test-run validation (2015-06-30)

**Date:** 2026-12-03
**Audience:** `cawohdcst_ft2` operators; CLS/BMKG hindcast reviewers
**Claim level:** reported
**Status:** One continuing hindcast day (2015-06-30) rerun with the patched
binary and postprocessed. This is a technical test-run report, not integrity
VERIFIED and not scientific ACCEPTED. No validation threshold was supplied by
the dataset owner; comparisons below are descriptive (no pass/fail threshold
invented). Background: `docs/reports/cls_vs_ft2_output_comparison.md`
(inventory) and manual rev01 section 2.2 in `docs/resources/`.

---

## 1. Changes applied

| Layer | Change | Evidence |
|-------|--------|----------|
| COAWST source (both extracted trees `coawst_ramp_tides`, `coawst_no_ramp_tides`, plus the `~/models/cawo_3way_swell_mods_*` origin trees) | `SWAN/Src/swanout1.F:957` and `:1440`: `Cpltype(...)=50` → `11`; `SWAN/Src/waves_coupler.F:941`: `IVTYPE.eq.50` → `IVTYPE.eq.11` (TM01 routed through the TMBOT coupling channel, received by ROMS as `Pwave_bot`) | Patched files are now byte-identical to the CLS production copies in `$SCRATCH_HISTORICAL/data/home_cawohdcst/models/cawo_3way_swell_mods_no_ramp_tides/SWAN/Src/` |
| Source tarball | Repacked `$CAWO_HINDCAST_BASE/src_tarballs/inacawo_coawst_src.tar.gz` with the same patch; `SHA256SUMS` updated: `617afa3a…` → `413e3629…`. Previous tarball kept as `inacawo_coawst_src.tar.gz.pre_tm01_20261203` | `sha256sum -c SHA256SUMS` OK; patch confirmed inside the tarball; `WRF/configure.wrf` placeholder preserved |
| Binaries | Rebuilt both variants: Slurm jobs 621487 (ramp, 15m21s, COMPLETED) and 621488 (no-ramp, 15m06s, COMPLETED) on DEV1 | `binaries/no_ramp_tides/coawstM` md5 `d85602d8…` → `e9a23c3f…`; `binaries/ramp_tides/coawstM` `bbe04153…` → `4576b567…`; `RAMP_TIDES` strings 0 (no-ramp) / 2 (ramp) as required. Note: `build_info.txt` still records the October extraction sha of the tarball; the trees were patched in place and the tarball repacked afterwards. |
| Templates (`inacawo-iht`) | `hindcast_run/in_templates/roms.in.template` and `day1/roms.in.template`: `Hout(idWpbt) == F` → `T`; `namelist.input.template` (continuing days): added `reset_simulation_start = .true.,`. `swan.in.template` unchanged (attachment verified functionally identical to the local file; no `BLOCK … TM01` added) | `git diff` in `inacawo-iht`: 3 template files |
| Postprocess (`inacawo-iht`) | `postprocess/post_roms2d/post_roms2d_xesmf.py`: `WAVE_REMAP` gains `"Pwave_bot": "sea_surface_wave_mean_period"` plus CF attributes for that variable; local `WlPT01/WlPT02` mappings kept; README note that raw `Pwave_bot` is repurposed TM01 | `git diff`: script + README |

## 2. Test run

| Item | Value |
|------|-------|
| Day | 2015-06-30 (continuing day, no-ramp binary; last day of the finished Feb–Jun 2015 chain, restart triad from `f20150629` on ft2) |
| Staging check before submit | Staged `roms.in` shows `Hout(idWpbt) == T`; staged `namelist.input` contains `reset_simulation_start`; staged `coawstM` md5 `e9a23c3f…` = new binary |
| Job | 621536 on HDCAST (88 nodes), 34m16s; model log ends `ROMS/TOMS: DONE` (job then cancelled by the driver's DONE watchdog, as in previous chains) |
| Outputs | 24 history files + ROMS restart + 25 `wrfhtr` + 25 `wrfplev` written for `f20150630` |
| Baseline preserved | Pre-rerun history files `…_00002.nc` / `…_00025.nc` copied to `$CAWO_HINDCAST_BASE/tm01_test_backup_f20150630/`; stats in `logs/hindcast/tm01_test_20150630_{old,new}_stats.json` (`inacawo-iht`) |

## 3. Results against the plan criteria

1. **History contains the new field.** All new history files contain
   `Pwave_bot`; model log reports `SWANtoROMS Min/Max TMBOT (s): 0 .. ~12.0`
   at successive coupling steps — the range expected for a mean wave period.
2. **Postprocessed product contains the variable.** `run_postprocess.bash
   --stage roms2d` for 2015-06-30 produced 8 `ocean2d` files (the ft2
   product's 3-hourly `HIS_LIST` definition), each containing
   `sea_surface_wave_mean_period` with `standard_name`, `long_name="Mean wave
   period"`, `units="s"`, `var_desc="from Pwave_bot (SWAN TM01 via TMBOT
   coupling)"`; `NVARS`/`VAR-LIST` consistent. Note: CLS delivers 24 hourly
   files because their wrapper processes every history file; the 8-vs-24
   cadence difference is a pre-existing ft2 product definition, unchanged by
   this fix and recorded in the inventory report.
3. **Physical plausibility (same-day ERA5 comparison, descriptive).**
   In the native history at 13:00 UTC, `Pwave_bot` (TM01) has domain mean
   5.93 s (p50 5.31, p95 10.09); it is ≤ `Pwave_top` (peak) at 99.6% of wet
   points with mean ratio TM01/peak = 0.77. The regridded `ocean2d` value at
   15:00 UTC has mean 5.90 s. ERA5 `mean_wave_period` (`mwp`) over the same
   domain at 15:00 UTC has mean 6.92 s (p50 6.67, p95 11.12). Same order and
   distribution shape; the model sits ~15% below ERA5 on domain mean. No
   owner threshold exists, so this is reported as descriptive agreement,
   not a pass/fail validation.
4. **No regression in other variables (A/B vs the pre-rerun run of the same
   day).** Pointwise, first hour (13:00 UTC): bias ≈ 1e-7 or smaller,
   RMSE 2e-5 .. 3e-4, correlation 1.000000 for `zeta`, `Hwave`, `Pwave_top`,
   `temp`, `salt`. By the last hour the differences have grown chaotically
   (e.g. `temp` RMSE 0.021, `Hwave` RMSE 0.035) while bias stays at the
   1e-4 level and correlation ≥ 0.995 — the same floating-point divergence
   pattern the CLS team described for ft2-vs-CLS, not a systematic shift.
   The repurposed wave channel does not materially feed back into the other
   fields (first-hour identity to ~1e-6 in domain means).
5. **WRF unaffected observably.** The staged namelist contains
   `reset_simulation_start = .true.`; the run completed with correct daily
   timing (history spans 2015-06-30 13:00 .. 2015-07-01 12:00 UTC) and the
   full `wrfhtr`/`wrfplev` sets were written.

**Day1 (ramp) path:** not live-tested. The ramp binary is built from the
same patched source, passes the build's `RAMP_TIDES` check, and the `day1`
ROMS template received the same one-line change; the current ft2 workflow
continues warm-start chains and does not cold-start with `--day1`. A live
day1 test is deferred until a chain actually starts that way.

## 4. Decision gate (open)

Validation above supports proceeding, but the rerun of the already-completed
ft2 period (Jan–Jun 2015 chain) for this one variable is an **operator/owner
decision, not taken in this report**: (a) rerun Feb–Jun 2015 with the patched
binary, (b) accept the existing run without `sea_surface_wave_mean_period`
and apply the fix forward only, or (c) rerun a subset. Until decided, all
previously produced ft2 history/`ocean2d` for Jan–Jun 2015 remain without
the wave mean period, and cannot be backfilled from the existing files.

## References

- Inventory: `docs/reports/cls_vs_ft2_output_comparison.md`
- Jan identity check: `docs/reports/ft2_cls_20150101_identity.md`
- Manual/template attachments: `docs/resources/`
- Run/build evidence: `inacawo-iht` `logs/hindcast/hindcast_20150630_20150630_*.log`,
  `logs/hindcast/tm01_test_*.json`, `logs/hindcast/tm01_test_stats.py`;
  `inacawo-src` `logs/compile_cawo_*_62148{7,8}.out`, `binaries/*/build_info.txt`
