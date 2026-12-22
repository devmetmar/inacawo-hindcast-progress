# FT2 vs CLS parity, 2015-01-01 through 2015-01-07, after CLS alignment

**Date:** 2026-12-10
**Audience:** `cawohdcst_ft2` operators; CLS/BMKG reviewers
**Claim level:** reported (computed from NetCDF outputs by Slurm jobs `633297` and `633382`)
**Status:** Supersedes the 2026-11-25 chain-divergence finding in [`ft2_cls_20150101_identity.md`](ft2_cls_20150101_identity.md). Not catalog VERIFIED and not scientifically ACCEPTED.

---

## Run

| Item | Evidence |
|------|----------|
| Rerun job | `633132` (`jan2015_w1_cls`, DEV1). Log: `logs/hindcast/jan2015_w1_cls_align_latest.log`. Final marker `JAN2015_W1_CLS_ALIGN_OK` |
| Warm start | `f20141231` triad on ft2 (5952 `wrfrst`, 672 `swan_rst`, 14 GiB ROMS restart). Binary `no_ramp_tides/coawstM` md5 `e9a23c3f…` |
| Postprocess | `inacawo-iht` commit `9d3f66f` (CLS-aligned `ocean2d`, `ocean3d`, `wrf2d`, `wrf3d`) |
| Raw TM01 check | `Pwave_bot` present in first and last history record of each day 2015-01-01 to 2015-01-07 |
| Comparison job | `633297` (`compare_ft2_cls_jan2015_w1.py`). Summary: `logs/compare/jan2015_w1_cls_parity_summary.json` |
| Plot job | `633382` (`plot_jan2015_w1.py`). Stats: `logs/compare/jan2015_w1_plot_stats.json` |

## File counts and schema parity

| Product | Matched files | Expected | Schema and metadata diffs |
|---------|--------------:|---------:|---------------------------|
| `ocean2d` (`ocean2d_with_tm01` on CLS) | 168 | 168 | 0 |
| `ocean3d` | 56 | 56 | 0 |
| `wrf2d` | 56 | 56 | 0 |
| `wrf3d` | 56 | 56 | 0 |

Schema covers filenames, dimensions, variable set, dtype, dimensions per variable, `standard_name`, `long_name`, `units`, `var_desc`, and global attributes (`NVARS`, `VAR-LIST`, `NCOLS`, `NROWS`, `NLAYS`). The first and last matched file of each product were compared. One ocean2d file was also checked header-by-header with `ncdump -h`: 0 differing lines.

## Numeric parity

Every matched file for every variable in the four products was compared pointwise on finite points valid in both files (**17,202,481,976** valid `float32` values across 336 postprocessed files, plus raw model outputs in `notebooks/compare_ft2_cls_20150101.ipynb`).

| Product | Files | Variables | Valid `float32` points | Bias (all) | RMSE (all) | Max abs diff (all) | Pearson corr |
|---------|------:|----------:|-----------------------:|-----------:|-----------:|-------------------:|-------------:|
| `ocean2d` | 168 | 18 | 6,445,135,872 | 0 | 0 | 0 | 1.000000 |
| `ocean3d` | 56 | 5 | 4,392,036,496 | 0 | 0 | 0 | 1.000000 |
| `wrf2d` | 56 | 13 | 1,924,395,928 | 0 | 0 | 0 | 1.000000 |
| `wrf3d` | 56 | 5 | 4,440,913,680 | 0 | 0 | 0 | 1.000000 |
| **Total** | **336** | **41** | **17,202,481,976** | **0** | **0** | **0** | **1.000000** |

Includes `sea_surface_wave_mean_period` and `ACCUM_PCP_TOT`, both of which carry the CLS-aligned definitions.

Raw output comparison (`notebooks/compare_ft2_cls_20150101.ipynb`, job `633458`, exact Nov 25 panel layout) also shows 0 bias, 0 RMSE, and correlation 1.0 across all 168 hours for surface ocean fields (1,874,969 wet points/hour × 168 hours × 5 fields ≈ 1.57 billion points) and 10 m WRF wind. Spot check on `cawo_g2.8.0_his_20150103_12_00002.nc` confirms 3D `temp` and `salt` (`70 × 1128 × 2038` = 160,920,480 points each) plus `Hwave`, `zeta`, and `Pwave_bot` are bitwise identical (`np.array_equal == True`, `maxabs = 0.0`).

## Time series and spatial plots

Regenerated from the same 2015-01-01 to 2015-01-07 data:

- `dashboard/public/reports/ft2_cls_20150101_timeseries.png`: hourly ocean2d domain means for 168 hours (SWH, mean wave period, surface current speed, surface temperature, zeta). FT2 and CLS overlap in every panel.
- `dashboard/public/reports/ft2_cls_20150101_wind_timeseries.png`: 3-hourly 10 m wind speed (56 samples). FT2 and CLS overlap.
- `dashboard/public/reports/ft2_cls_2015010[1-7]_spatial.png`: day-mean SWH maps for FT2 and CLS, with an absolute-difference panel. The difference is 0 for all seven days.

Maximum hourly domain-mean absolute difference: 0.0 for SWH, mean period, speed, SST, and zeta. Maximum 10 m wind speed difference: 0.0 m/s.

## Interpretation

- The CLS-aligned FT2 postprocess and the rerun reproduce the CLS `ocean2d_with_tm01`, `ocean3d`, `wrf2d`, and `wrf3d` values exactly for 2015-01-01 to 2015-01-07, with zero diff on every checked metric.
- This replaces the 2026-11-25 finding that the FT2 chain was not identical to CLS. That finding predates the TM01 binary fix, the warm-start restaging, and the postprocess alignment in `9d3f66f`.
- Claim scope: this is a reported numeric and metadata comparison of the 7-day outputs. It is not an integrity verification and not a scientific acceptance.

## Why the result is identical (provenance check, 2026-12-10)

The identical result is real. The rerun wrote new files today, and the comparison read those files. It is not a copy of CLS output and not a comparison of the same path. Three checks support this:

- **The model ran.** `log_run_633159.out` (f20150103) shows `WRF: SUCCESS COMPLETE`, and history files were written at roughly one-minute intervals from 05:00 UTC. The FT2 raw history paths and md5 differ from CLS.
- **Raw ROMS history matches CLS.** For `cawo_g2.8.0_his_20150103_12_00002.nc`, the values of `Hwave`, `temp`, `salt`, `zeta`, and `Pwave_bot` are identical (max abs diff 0). The file header differs only in path strings (`file`, `rst_file`, `ini_file`, `bry_file_01`). The byte difference is in those paths.
- **Same binary, same start state, same forcing.** The run uses the same patched `coawstM` (md5 `e9a23c3f…`) and the `f20141231` restart. The FT2 forcing files in `cawo_input/roms_forcing/` are dated 2026-07-13, before this run, so they were staged earlier rather than regenerated. The 2026-11-25 identity report records that the 20141231 triad and the Jan 1 atmospheric inputs were copied from the CLS run.

Interpretation: the model is deterministic, so the same binary, restart, and forcing reproduce CLS bit for bit. This shows the FT2 pipeline reproduces the CLS delivery. It does not independently validate the model against observations, because the starting state and forcing are CLS-derived. The earlier 2026-11-25 divergence came from the pre-fix setup (no `Pwave_bot`, older binary, and warm start before restaging). It is gone after the rerun.

Limitation: I could not confirm byte equality of the FT2 forcing files with the CLS-side source, because the expected CLS `roms_forcing/f20150103` path does not exist on `$SCRATCH_HISTORICAL`.

## Open items

- The previous report (`ft2_cls_20150101_identity.md`) still describes the pre-fix chain and is kept for history.
- Scientific acceptance of the 2015 remaining stream is not yet recorded in the catalog.
