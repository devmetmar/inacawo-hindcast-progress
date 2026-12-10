# Postprocessed Hindcast Product Specification (CLS Reference Standard)

**Date:** 2026-12-10  
**Audience:** `cawohdcst_ft2` operators; BMKG / CLS hindcast reviewers  
**Claim level:** reported (derived from NetCDF headers of CLS `cawohdcst` reference deliveries `f20150101` / `f20150113`, CLS postprocess scripts under `$SCRATCH_HISTORICAL/data/home_cawohdcst/postprocess/`, BMKG SWAN surface technical specification, and F. Dos Santos email confirmation on 2026-12-10).

---

## 1. Overview & Pipeline

Each hindcast day (`fYYYYMMDD`) integrates coupled **WRF–ROMS–SWAN (COAWST)** from `YYYY-MM-DD 12:00 UTC` to `YYYY-MM-DD+1 12:00 UTC` (24 hours), producing raw history files that are regridded onto the common **CAWO LL0.025** grid (`ROW=1201`, `COL=2201`, `0.025°`, `lon: 90°E..145°E`, `lat: -15°S..15°N`) in IOAPI/CF NetCDF format across four postprocessed products.

```mermaid
flowchart LR
  subgraph raw [Raw Daily Output fYYYYMMDD]
    romsHis["ROMS+SWAN history<br/>cawo_g2.8.0_his_*_00002..00025<br/>24 hourly files"]
    wrfHtr["WRF surface/2D<br/>wrfhtr_d01_*<br/>25 hourly files"]
    wrfPlev["WRF pressure levels<br/>wrfplev_d01_*<br/>25 hourly files"]
  end

  subgraph post [Postprocessed Products - CAWO LL0.025 1201x2201]
    o2d["ocean2d<br/>24 files/day - Hourly<br/>18 data vars, NVARS=21"]
    o3d["ocean3d<br/>8 files/day - 3-hourly<br/>5 data vars, 9 z-levels"]
    w2d["wrf2d<br/>8 files/day - 3-hourly<br/>13 data vars, 3h precip"]
    w3d["wrf3d<br/>8 files/day - 3-hourly<br/>5 data vars, 6 p-levels"]
  end

  romsHis -->|"seq 1 25"| o2d
  romsHis -->|"HIS 1,4,7,...,25"| o3d
  wrfHtr -->|"3-hourly + diff t-3h"| w2d
  wrfPlev -->|"3-hourly"| w3d
```

---

## 2. Product Summary

| Product | Cadence | Files / day | Timestamps (UTC) | Filename convention | Grid dims (`TSTEP, LAY, ROW, COL`) | `NVARS` (`VAR`) | Total NC vars |
|---------|---------|-------------|------------------|---------------------|------------------------------------|-----------------|---------------|
| **`ocean2d`** | **Hourly** | **24** | `13:00` .. `12:00` (+1d) | `inacawo_hindcast_ocean2d_YYYY-MM-DD_HH:00:00.nc` | `(1, 1, 1201, 2201)` | `21` | `27` |
| **`ocean3d`** | **3-hourly** | **8** | `15, 18, 21, 00, 03, 06, 09, 12` | `inacawo_hindcast_ocean3d_YYYY-MM-DD_HH:00:00.nc` | `(1, 9, 1201, 2201)` | `5` | `14` |
| **`wrf2d`** | **3-hourly** | **8** | `15, 18, 21, 00, 03, 06, 09, 12` | `inacawo_hindcast_wrf2d_YYYY-MM-DD_HH:00:00.nc` | `(1, 1, 1201, 2201)` | `13` | `22` |
| **`wrf3d`** | **3-hourly** | **8** | `15, 18, 21, 00, 03, 06, 09, 12` | `inacawo_hindcast_wrf3d_YYYY-MM-DD_HH:00:00.nc` | `(1, 6, 1201, 2201)` | `5` | `14` |

> **Note on `ocean2d`:** Only `ocean2d` is hourly (24 files/day). The other three products (`ocean3d`, `wrf2d`, `wrf3d`) are 3-hourly (8 files/day).

---

## 3. Detailed Variable Inventory

All data variables use `float` (`float32`), shape `(TSTEP, LAY, ROW, COL)`, `_FillValue = -9.999e+36f`.

### 3.1 `ocean2d` (18 data variables; `NVARS = 21` including `lon`, `lat`, `geographic`)

**Ocean surface (5 variables, from ROMS):**

| # | Variable | Units | `standard_name` | `long_name` | `var_desc` |
|---|----------|-------|-----------------|-------------|------------|
| 1 | `temp_sur` | `degC` | `sea_surface_temperature` | Sea surface potential temperature | surface temperature from ROMS |
| 2 | `salt_sur` | `1` | `sea_surface_salinity` | Sea surface salinity | surface salinity from ROMS |
| 3 | `u_sur_eastward` | `m s-1` | `eastward_sea_water_velocity` | Surface eastward sea water velocity | surface eastward velocity from ROMS |
| 4 | `v_sur_northward` | `m s-1` | `northward_sea_water_velocity` | Surface northward sea water velocity | surface northward velocity from ROMS |
| 5 | `zeta` | `m` | `sea_surface_height_above_mean_sea_level` | Sea surface height | sea surface height from ROMS |

**SWAN surface wave (13 variables, matching BMKG technical specification):**

| # | Variable | Units | `standard_name` | `long_name` | `var_desc` (raw source) |
|---|----------|-------|-----------------|-------------|-------------------------|
| 6 | `sig_wave_height` | `m` | `sea_surface_wave_significant_height` | Significant wave height | from `Hwave` |
| 7 | `mean_wave_dir` | `degrees` | `sea_surface_wave_from_direction` | Mean wave direction | from `Dwave` |
| 8 | `peak_wave_dir` | `degrees` | `sea_surface_wave_from_direction` | Peak wave direction | from `Dwavep` |
| 9 | `mean_wave_len` | `m` | — | Mean wave length | from `Lwave` |
| 10 | `peak_wave_len` | `m` | — | Peak wave length | from `Lwavep` |
| 11 | `peak_wave_period` | `s` | `sea_surface_wave_period_at_variance_spectral_density_maximum` | Peak wave period | from `Pwave_top` |
| 12 | `sea_surface_wave_mean_period` | `s` | `sea_surface_wave_mean_period` | Mean wave period | from `Pwave_bot` (SWAN TM01 via TMBOT) |
| 13 | `wind_sea_swht` | `m` | — | Wind sea significant wave height | from `HsPT01` |
| 14 | `wind_sea_perd` | `s` | — | Wind sea peak period | from `TpPT01` |
| 15 | `wind_sea_dir` | `degrees` | — | Wind sea direction | from `DrPT01` |
| 16 | `prim_swell_swht` | `m` | — | Primary swell significant wave height | from `HsPT02` |
| 17 | `prim_swell_perd` | `s` | — | Primary swell peak period | from `TpPT02` |
| 18 | `prim_swell_dir` | `degrees` | — | Primary swell direction | from `DrPT02` |

> **Partition wavelengths (`wind_sea_wlen`, `prim_swell_wlen`):** Confirmed on 2026-12-10 against both the BMKG technical specification (13 SWAN surface variables) and F. Dos Santos (CLS) that these two variables were **not** requested by BMKG and were intentionally excluded from CLS `ocean2d_with_tm01` delivery. They remain in raw ROMS history (`WlPT01`, `WlPT02`).

---

### 3.2 `ocean3d` (5 data variables; `LAY = 9` z-levels; `NVARS = 5`)

| # | Variable | Units | `standard_name` | `long_name` | `var_desc` |
|---|----------|-------|-----------------|-------------|------------|
| 1 | `TEMP` | `Celsius` | `sea_water_potential_temperature` | `TEMP` | Ocean potential temperature on z-levels, scalar, series |
| 2 | `SALT` | `1` | `sea_water_salinity` | `SALT` | Ocean salinity on z-levels, scalar, series |
| 3 | `Uearth_RHO` | `m s-1` | `eastward_sea_water_velocity` | `Uearth_RHO` | Ocean U current eastward on z-levels, scalar, series |
| 4 | `Vearth_RHO` | `m s-1` | `northward_sea_water_velocity` | `Vearth_RHO` | Ocean V current northward on z-levels, scalar, series |
| 5 | `W_RHO` | `m s-1` | `upward_sea_water_velocity` | `W_RHO` | w-velocity on z-levels, scalar, series |

---

### 3.3 `wrf2d` (13 data variables; `LAY = 1`; `NVARS = 13`)

| # | Variable | Units | `standard_name` | `long_name` | `var_desc` |
|---|----------|-------|-----------------|-------------|------------|
| 1 | `SEA_SFC_TEMP` | `K` | `sea_surface_temperature` | `SEA_SFC_TEMP` | SEA SURFACE TEMPERATURE |
| 2 | `RELHUM_2M` | `%` | `relative_humidity` | `RELHUM_2M` | 2 meter relative humidity |
| 3 | `U_EASTWARD_10M` | `m s-1` | `eastward_wind` | `U_EASTWARD_10M` | Earth-relative UWIND at 10-meters |
| 4 | `V_NORTHWARD_10M` | `m s-1` | `northward_wind` | `V_NORTHWARD_10M` | Earth-relative VWIND at 10-meters |
| 5 | `GUST_SPEED_10M` | `m s-1` | `GUST_SPEED_10M` | `GUST_SPEED_10M` | Estimated max gust speed 10-meters above ground |
| 6 | `MLCAPE` | `J kg-1` | `atmosphere_convective_available_potential_energy` | `MLCAPE` | Mixed-layer CAPE |
| 7 | `MEAN_SEALEV_PRS` | `hPa` | `air_pressure_at_mean_sea_level` | `MEAN_SEALEV_PRS` | WRF Mean-sea-level pressure |
| 8 | `VISIBILITY_IN_AIR` | `m` | `visibility_in_air` | `VISIBILITY` | Near-surface horizontal visibility |
| 9 | `TOTFLSHRT_PHR` | `Flshs/hr` | `total_lightning_flash_rate_per_hour` | `TOTLSHRT_PHR` | Total lightning flash rate per hour |
| 10 | `LOW_CLOUD_FRACTION` | `none` | `low_cloud_fraction` | `LOW_CLOUD_FRACTION` | Low cloud fraction |
| 11 | `MID_CLOUD_FRACTION` | `none` | `mid_cloud_fraction` | `MID_CLOUD_FRACTION` | Mid cloud fraction |
| 12 | `HIGH_CLOUD_FRACTION` | `none` | `high_cloud_fraction` | `HIGH_CLOUD_FRACTION` | High cloud fraction |
| 13 | `ACCUM_PCP_TOT` | `mm` | `precipitation_amount` | `ACCUM_PCP_TOT` | total precipitation accumulated over the previous 3 hours (`PCPTOTAL_CUM[t]-PCPTOTAL_CUM[t-3h]`) |

---

### 3.4 `wrf3d` (5 data variables; `LAY = 6` pressure levels; `NVARS = 5`)

| # | Variable | Units | `standard_name` | `long_name` | `var_desc` |
|---|----------|-------|-----------------|-------------|------------|
| 1 | `DEWPT_TMP` | `K` | `dew_point_temperature` | `DEWPT_TMP` | Pressure level data, Dew point temperature |
| 2 | `RELHUM` | `%` | `relative_humidity` | `RELHUM` | Pressure level data, Relative humidity |
| 3 | `U_WIND` | `m s-1` | `eastward_wind` | `U_WIND` | Pressure level data, U wind |
| 4 | `V_WIND` | `m s-1` | `northward_wind` | `V_WIND` | Pressure level data, V wind |
| 5 | `TEMP_AIR` | `K` | `air_temperature` | `TEMP_AIR` | Pressure level data, Temperature |

---

### 3.5 Shared Coordinate & IOAPI Metadata Variables (all 4 products)

| Variable | Dtype | Shape | Units | `standard_name` |
|----------|-------|-------|-------|-----------------|
| `TSTEP` | `double` | `(TSTEP)` | `seconds since 1970-1-1 0:0:0` | `time` |
| `ROW` | `double` | `(ROW)` | `degrees_north` | `projection_y_coordinate` |
| `COL` | `double` | `(COL)` | `degrees_east` | `projection_x_coordinate` |
| `LAY` | `double` (2D) / `float` (3D) | `(LAY)` | `m` (ocean) / `1` (wrf2d) / `Pa` (wrf3d) | `depth_below_geoid` / — / `air_pressure` |
| `lat` | `float` | `(ROW)` | `degrees_north` | `latitude` |
| `lon` | `float` | `(COL)` | `degrees_east` | `longitude` |
| `geographic` | `char` | `(string1)` | — | — |
| `TFLAG` | `int` | `(TSTEP, VAR, DATE-TIME)` | `<YYYYDDD,HHMMSS>` | — |
| `RUNTIME` | `double` | `(TSTEP)` | `seconds since 1970-1-1 0:0:0` | `forecast_reference_time` |

---

## 4. FT2 vs CLS Alignment Status (updated 2026-12-10, `inacawo-iht` commit `9d3f66f`)

| Product | Status before alignment | Applied change in `inacawo-iht/postprocess/` | Status |
|---------|-------------------------|----------------------------------------------|--------|
| **`ocean3d`** | **Identical** (dims, vars, attrs, filename, cadence) | None | Aligned |
| **`wrf3d`** | Content identical; filename used `post3d_*.nc` | Renamed output to `inacawo_hindcast_wrf3d_${TIMEPART}.nc` in `post_wrf3d/slurm_run_post_wrf3d.bash` | Aligned (`9d3f66f`) |
| **`wrf2d`** | `ACCUM_PCP_TOT` was cumulative (`kg m-2`) instead of 3h diff (`mm`); `VAR-LIST` order differed | Synced `post_wrf2d/post_wrf2d_xesmf.py` & `slurm_run_post_wrf2d.bash` to CLS 3-hour difference (`PCPTOTAL_CUM[t] - PCPTOTAL_CUM[t-3h]`, `units="mm"`, CLS `VAR-LIST`) | Aligned (`9d3f66f`) |
| **`ocean2d`** | 8 files/day (3-hourly); 17 vars lacked CF attrs; included extra `wind_sea_wlen` & `prim_swell_wlen` | Synced `post_roms2d/slurm_run_post_roms2d.bash` to `HIS_LIST=$(seq 1 25)` (24 hourly files/day); synced `post_roms2d/post_roms2d_xesmf.py` to CLS CF attributes and removed `WlPT01`/`WlPT02` (`NVARS=21`) | Aligned (`9d3f66f`) |

---

## References

- `docs/reports/cls_vs_ft2_output_comparison.md`
- `docs/reports/tm01_test_validation_20150630.md`
- `docs/reports/ft2_cls_20150101_identity.md`
- CLS postprocess reference: `$SCRATCH_HISTORICAL/data/home_cawohdcst/postprocess/`
- FT2 postprocess scripts: `inacawo-iht/postprocess/`
