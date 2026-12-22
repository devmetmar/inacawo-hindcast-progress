# CLS ocean2d missing partition wavelengths — `W1PT` vs `WlPT` remap typo

**Date:** 2026-12-08 (resolved 2026-12-10)  
**Audience:** `cawohdcst_ft2` operators; CLS/BMKG reviewers  
**Claim level:** reported (NetCDF headers + postprocess source inspection + CLS confirmation)  
**Status:** **Resolved (2026-12-10).** Francisco Dos Santos (CLS) confirmed that omitting `wind_sea_wlen` and `prim_swell_wlen` from `ocean2d_with_tm01` was intentional per the BMKG SWAN surface technical specification (13 SWAN surface variables + 5 ocean surface variables + 3 coordinate/grid = `NVARS=21`). FT2 `inacawo-iht` (`postprocess/post_roms2d/post_roms2d_xesmf.py`, commit `9d3f66f`) has been aligned to CLS by removing `WlPT01`/`WlPT02` from `WAVE_REMAP`.

---

## 1. Observation

Header comparison of postprocessed ocean2d:

| Side | Sample | `wind_sea_wlen` / `prim_swell_wlen` |
|------|--------|--------------------------------------|
| CLS `ocean2d_with_tm01` | 2013-01-15, 2014-01-15, 2015-01-13 | **absent** |
| ft2 `cawo_post/ocean2d` | 2015-02-15 (TM01 production) | **present** |

All other CLS ocean2d variables (including partition Hs/period/dir and
`sea_surface_wave_mean_period`) are present on both sides for those samples.
Raw ROMS history on **both** CLS and ft2 contains `WlPT01` and `WlPT02`
(Average wave length of partitions 01/02).

## 2. Root cause

Postprocess `WAVE_REMAP` in CLS vs ft2:

| Source | Keys for wavelengths |
|--------|----------------------|
| CLS `$SCRATCH_HISTORICAL/data/home_cawohdcst/postprocess/post_roms2d_xesmf.py` | `"W1PT01"` / `"W1PT02"` (**digit 1**) |
| ft2 `inacawo-iht/postprocess/post_roms2d/post_roms2d_xesmf.py` | `"WlPT01"` / `"WlPT02"` (**letter l**) |

ROMS history variable names use letter **l** (`WlPT*`). The CLS remap keys
never match, so those fields are silently skipped even though the script
still declares output attribute metadata for `wind_sea_wlen` /
`prim_swell_wlen`. ft2 maps the real names and writes the fields.

This is a **postprocess delivery gap**, not a model-output gap. Raw
`WlPT01`/`WlPT02` remain available for re-postprocessing if CLS or BMKG
want those wavelengths backfilled.

## 3. Scope (what we can say)

- Affects CLS **postprocessed ocean2d** produced with that remapper.
- Spot-checked 2013–2015 `ocean2d_with_tm01` on the mounted scratch: no
  wavelength vars; other partition fields and TM01 present.
- Earlier CLS `ocean2d_with_tm01` years were not all visible under the
  roots checked on 2026-12-03/08 (see inventory report); do not invent
  coverage for unmounted years.
- ocean3d / wrf2d / wrf3d variable inventories match between CLS and ft2
  production samples (no analogous extras).

## 4. Operator implications

- Keep ft2 `WlPT*` → wavelength mapping unless BMKG asks to drop them.
- Optionally notify CLS that fixing `W1PT` → `WlPT` in their remapper
  would allow regenerating ocean2d wavelengths from existing raw history
  without a model rerun.
- Do not change catalog `integrity_status` / `validation_status` from this
  report alone.

## References

- `docs/reports/cls_vs_ft2_output_comparison.md`
- `docs/reports/francisco_reply_wave_mean_period_draft.md`
- ft2: `inacawo-iht/postprocess/post_roms2d/post_roms2d_xesmf.py`
- CLS: `$SCRATCH_HISTORICAL/data/home_cawohdcst/postprocess/post_roms2d_xesmf.py`
