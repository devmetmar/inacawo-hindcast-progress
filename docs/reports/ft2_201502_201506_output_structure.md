# FT2 output and structure check, 2015-02-01 through 2015-06-30

**Date:** 2026-12-16
**Audience:** `cawohdcst_ft2` operators
**Claim level:** reported (directory inventory and NetCDF headers). Not a CLS value comparison.
**Status:** Structure and inventory match the CLS-aligned January 2015 reference schema. CLS postprocessed coverage for 2015 ends on 2015-01-31, so this check does not compare February–June values with CLS. Not catalog VERIFIED and not scientifically ACCEPTED.

---

## Scope

| Item | Evidence |
|------|----------|
| Production | Job `635614` (`feb_mar_apr_15`) COMPLETED, elapsed `1-13:07:34`, marker `FEB_MAR_APR_2015_CLS_ALIGN_OK`. Job `635615` (`may_jun_2015`) COMPLETED, elapsed `1-12:19:48`, marker `MAY_JUN_2015_CLS_ALIGN_OK`. |
| Wall clock | 2026-12-11 10:03:43 UTC to 2026-12-14 11:31:06 UTC, 73 h 27 min 23 s. |
| Hindcast days | February raw output was already TM01-complete and was re-postprocessed only. March–June were rerun: 122 `HDCST-FT` jobs, mean elapsed 35.0 min, range 28.9–53.8 min. |
| CLS limit | CLS `ocean2d_with_tm01`, `ocean3d`, `wrf2d`, and `wrf3d` for 2015 stop at `f20150131`. No February–June CLS directories were found. |
| Reference schema | FT2 January 2015 files that previously matched CLS: `f20150103` first `ocean2d` file and first 3-hourly file of the other three products. |
| Audit | 150 days. First and last file of each product on each day: 1200 headers. Filename lists compared with the expected hourly and 3-hourly stamps. |

## Inventory

| Month | Days | Raw restart and TM01 history | `ocean2d` (24 files/day) | `ocean3d` (8) | `wrf2d` (8) | `wrf3d` (8) |
|-------|-----:|-----------------------------:|-------------------------:|--------------:|------------:|------------:|
| 2015-02 | 28 | 28 | 28 | 28 | 28 | 28 |
| 2015-03 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-04 | 30 | 30 | 30 | 30 | 30 | 30 |
| 2015-05 | 31 | 31 | 31 | 31 | 31 | 31 |
| 2015-06 | 30 | 30 | 30 | 30 | 30 | 30 |
| **Total** | **150** | **150** | **150** | **150** | **150** | **150** |

File totals for 2015-02-01 through 2015-06-30: `ocean2d` 3600, `ocean3d` 1200, `wrf2d` 1200, `wrf3d` 1200.

Raw gate: each day has at least 24 `cawo_g2.8.0_his_*_12_*.nc` files, a ROMS restart of at least 10 GB, and `Pwave_bot` in the first and last history record.

## Structure versus the January reference

Every checked header matched the January reference for dimensions, variable order, dtype, variable dimensions, `standard_name`, `long_name`, `units`, `var_desc`, and global attributes `NVARS`, `VAR-LIST`, `NCOLS`, `NROWS`, `NLAYS`. Issue count: 0.

| Product | Filename pattern | Grid | `NVARS` | NetCDF variables | Data variables |
|---------|------------------|------|--------:|-----------------:|----------------|
| `ocean2d` | `inacawo_hindcast_ocean2d_YYYY-MM-DD_HH:00:00.nc` | `TSTEP=1, LAY=1, ROW=1201, COL=2201` | 21 | 27 | 18, including `sea_surface_wave_mean_period` |
| `ocean3d` | `inacawo_hindcast_ocean3d_YYYY-MM-DD_HH:00:00.nc` | `LAY=9` | 5 | 14 | `TEMP`, `SALT`, `Uearth_RHO`, `Vearth_RHO`, `W_RHO` |
| `wrf2d` | `inacawo_hindcast_wrf2d_YYYY-MM-DD_HH:00:00.nc` | `LAY=1` | 13 | 22 | 13, including `ACCUM_PCP_TOT` with `units="mm"` |
| `wrf3d` | `inacawo_hindcast_wrf3d_YYYY-MM-DD_HH:00:00.nc` | `LAY=6` | 5 | 14 | `DEWPT_TMP`, `RELHUM`, `U_WIND`, `V_WIND`, `TEMP_AIR` |

Timestamps, checked against the filename list of every day:

- `ocean2d`: 24 hourly files, 13:00 UTC through 12:00 UTC the next day.
- `ocean3d`, `wrf2d`, `wrf3d`: 8 files at 15:00, 18:00, 21:00, then 00:00, 03:00, 06:00, 09:00, and 12:00 UTC the next day.

`ocean2d` headers do not contain `wind_sea_wlen` or `prim_swell_wlen`.

## What this check does not show

- It does not show that February–June values equal CLS. CLS has no 2015 delivery after January.
- Matching structure with the January files that matched CLS is a schema and inventory result. It is not integrity verification and not scientific acceptance.
- No observation comparison was performed.

## Open items

- Catalog `integrity_status` and scientific acceptance for this range are unchanged.
- A value comparison for February–June would need a reference other than CLS 2015, or an observation dataset.
