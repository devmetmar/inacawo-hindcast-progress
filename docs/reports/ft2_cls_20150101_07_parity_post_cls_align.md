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

Every matched file for every variable in the four products was compared pointwise on finite points valid in both files.

| Product | Variables | Bias (all) | RMSE (all) | Max abs diff (all) | Pearson corr |
|---------|----------:|-----------:|-----------:|-------------------:|-------------:|
| `ocean2d` | 18 | 0 | 0 | 0 | 1.000000 |
| `ocean3d` | 5 | 0 | 0 | 0 | 1.000000 |
| `wrf2d` | 13 | 0 | 0 | 0 | 1.000000 |
| `wrf3d` | 5 | 0 | 0 | 0 | 1.000000 |

Includes `sea_surface_wave_mean_period` and `ACCUM_PCP_TOT`, both of which carry the CLS-aligned definitions.

Spot check: `inacawo_hindcast_ocean2d_2015-01-03_13:00:00.nc`. Five variables (`sea_surface_wave_mean_period`, `temp_sur`, `zeta`, `wind_sea_swht`, `mean_wave_dir`) are identical at all 2,131,328 valid points. The file md5 differs but the header is identical, so the byte difference sits outside the stored values.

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

## Open items

- The previous report (`ft2_cls_20150101_identity.md`) still describes the pre-fix chain and is kept for history.
- Scientific acceptance of the 2015 remaining stream is not yet recorded in the catalog.
