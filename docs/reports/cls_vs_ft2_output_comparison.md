# CLS vs ft2 output comparison — what exists on `cawohdcst`, what is missing on `cawohdcst_ft2`

**Date:** 2026-12-03
**Audience:** `cawohdcst_ft2` operators; CLS/BMKG hindcast reviewers
**Claim level:** reported
**Status:** Read-only inventory on 2026-12-03: directory names, file counts, and
NetCDF header (`ncdump -h`) variable lists only. Nothing here is integrity
VERIFIED or scientifically ACCEPTED. Directory presence ≠ created-with-provenance
≠ verified ≠ accepted (see `docs/progress_metrics.md`). This report compares
*output inventories*; the numeric ft2-vs-CLS identity check for 2015-01-01..07
is in `ft2_cls_20150101_identity.md`, and the fix plan for the one model-level
gap found here is tracked separately (wave mean period, manual rev01 §2.2).

---

## 1. Purpose and method

Answer one question before any fix is applied: **which outputs that exist on
the CLS account (`cawohdcst`) are missing on the ft2 account
(`cawohdcst_ft2`), and which can be recovered without rerunning the model?**

Roots checked (portable placeholders; CLS roots read-only):

| Side | Roots checked |
|------|---------------|
| CLS | `$SCRATCH_HISTORICAL/data/postprocessed/{ocean2d,ocean2d_with_tm01,ocean3d,wrf2d,wrf3d,tm01,tm01_vs_era5,roms_rst}`, `$SCRATCH_HISTORICAL/data/cawo_hindcast_outputs`, `$SCRATCH_HISTORICAL/data/cawo_hindcast_run`, `$SCRATCH_HISTORICAL/data/hindcast_comparison` |
| ft2 | `$CAWO_HINDCAST_BASE/cawo_output`, `$CAWO_HINDCAST_BASE/cawo_post/{ocean2d,ocean3d,wrf2d,wrf3d}`, `$CAWO_HINDCAST_BASE/cawo_hindcast_run`, `$CAWO_HINDCAST_BASE/validation` |

Method: count `fYYYYMMDD` day directories and files per day; compare variable
inventories from `ncdump -h` on sample files for the same calendar day
(2015-01-13 postprocessed; raw history 2015-01-15 CLS vs 2015-02-15 ft2 —
variable inventory only, not values). Counts below are as found on
2026-12-03, which in two places differs from the 2026-11-23 catalog manifest
(`data/manifests/inventory_scan_20261123.json`); both numbers are reported
and the difference is flagged, not resolved.

---

## 2. Coverage summary

### 2.1 CLS (`cawohdcst`), as found 2026-12-03

| Product | Day dirs | Span found | Files/day (sample) | Note |
|---------|----------|------------|--------------------|------|
| `postprocessed/ocean3d` | 7336 | 1995-01-01 .. 2015-01-31 | 8–9 | matches catalog |
| `postprocessed/wrf2d` | 7336 | 1995-01-01 .. 2015-01-31 | 8 | matches catalog |
| `postprocessed/wrf3d` | 7336 | 1995-01-01 .. 2015-01-31 | 8 | matches catalog |
| `postprocessed/roms_rst` | 7336 | 1995-01-01 .. 2015-01-31 | 1 | archived ROMS restarts, ~14 GiB/day per catalog |
| `postprocessed/ocean2d_with_tm01` | **761** | **2013-01-01 .. 2015-01-31** | 24 | catalog (2026-11-23) recorded **4779** days, 2002-01-01 .. 2015-01-31 — earlier years **not found** under the roots checked today; status UNKNOWN (moved/archived/not mounted — unresolved) |
| `postprocessed/ocean2d` (legacy) | **0** | — | — | only `ls_ocean2d_YYYY.txt` inventory listings remain; catalog recorded 2557 days, 1995-01-01 .. 2001-12-31 — same unresolved discrepancy |
| `postprocessed/tm01` (standalone) | 2239 | 2002-01-01 .. 2008-02-17 | 24 | single variable `tm01` (old native-SWAN method) |
| `postprocessed/tm01_vs_era5` | — | yearly files 2002 .. 2007 | 30 files | points/stats/timeseries/scatter CSV+PNG vs ERA5 |
| `hindcast_comparison/` | — | — | 8 suites | AVISO, GDP, GLOSS, INSTANT, OISST, TAC, WOD, WRF_ERA5 |
| `cawo_hindcast_outputs` (raw, retained) | 47 | sparse (year-ends + Jan 2015) | 74 in Jan 2015 sample | 24 history + 25 `wrfhtr` + 25 `wrfplev`; ROMS restart archived separately under `roms_rst` |
| `cawo_hindcast_run` (remaining staged) | 731 | 2023-01-01 .. 2024-12-31 | 4 | stripped input folders only; not hindcast production days |

### 2.2 ft2 (`cawohdcst_ft2`), as found 2026-12-03

| Product | Day dirs | Span found | Files/day (sample) | Note |
|---------|----------|------------|--------------------|------|
| `cawo_output` (raw model output) | 160 | 2014-12-31, 9 days in Jan 2015, then **2015-02-01 .. 2015-06-30 complete by month (28/31/30/31/30)** | 75 | 24 history + 1 ROMS restart + 25 `wrfhtr` + 25 `wrfplev`; samples checked 2015-02-01, 03-15, 04-15, 05-15, 06-30 all 24 history files |
| `cawo_post/ocean2d` | 1 | 2015-01-13 only | 8 | sample/staging day only (catalogued as `dataset_internal_post_sample_20150113`); timestamps 3-hourly, see §4 |
| `cawo_post/ocean3d` | 1 | 2015-01-13 only | 8 | idem |
| `cawo_post/wrf2d` | 1 | 2015-01-13 only | 8 | idem |
| `cawo_post/wrf3d` | 1 | 2015-01-13 only | 8 | idem |
| `cawo_hindcast_run` (staged) | 159 | 2014-12-31 .. 2015-06-30 | varies | many mid-chain folders pruned to 0 files by the chain driver |
| `validation/` (scratch) | — | partial | — | `argo_data`, `wod_comparison`, `wrf_era5_comparison`, `comparison_plots` (1995-12..1996-01 sample); not the CLS 8-suite set |

---

## 3. Variable-level comparison (NetCDF headers)

Same-day postprocessed samples (2015-01-13) and raw history samples:

| File pair | CLS-only variables | ft2-only variables | Verdict |
|-----------|--------------------|--------------------|---------|
| Raw ROMS history (CLS 2015-01-15 vs ft2 2015-02-15) | **`Pwave_bot`** | — | **Exactly one variable missing in ft2 raw output.** All other history variables (incl. `Hwave`, `Pwave_top`, partition `HsPT/TpPT/WlPT/DrPT`) present on both sides. |
| `ocean2d` (2015-01-13) | **`sea_surface_wave_mean_period`** | `wind_sea_wlen`, `prim_swell_wlen` | The missing raw `Pwave_bot` propagates here. ft2 additionally carries two partition wavelengths the CLS delivery does not (see §5). |
| `ocean3d` (2015-01-13) | — | — | Identical variable inventory and `VAR-LIST` (`TEMP, SALT, Uearth_RHO, Vearth_RHO, W_RHO`). |
| `wrf2d` (2015-01-13) | — | — | Identical variable names. `VAR-LIST` ordering differs; the `ACCUM_PCP_TOT` description differs at script level (ft2: accumulated total; CLS: 3-hour difference) — semantics to confirm before any bulk postprocessing, not a missing variable. |
| `wrf3d` (2015-01-13) | — | — | Identical variable inventory. **File naming differs:** ft2 sample is `post3d_2015-01-13_15:00:00.nc`, CLS convention is `inacawo_hindcast_wrf3d_2015-01-13_15:00:00.nc`. |

Metadata difference in `ocean2d` (same sample day): CLS wave variables carry
CF attributes (`standard_name`, `long_name`, `units`, `var_desc = "from …"`,
e.g. `sea_surface_wave_mean_period` with `var_desc = "from Pwave_bot"`); ft2
wave variables carry only `_FillValue`. The ft2 `ocean2d` sample day also has
**8 files at 3-hourly timestamps** (15, 18, 21, … UTC, from the staged
`HIS_LIST` subset) versus **24 hourly files** in the CLS delivery — whether
full ft2 delivery must be hourly is an operator confirmation item, so this is
recorded as a sample-level gap, not a product redefinition.

---

## 4. What is missing on ft2, by recoverability

### A. Missing at model level — requires rerun (cannot be backfilled)

1. `Pwave_bot` in every ft2 ROMS history file produced so far (verified absent
   in samples 2015-02-01, 03-01, 04-01, 05-01, 06-01, 06-30; template
   `Hout(idWpbt) == F` plus the unpatched SWAN coupling are the cause).
2. Consequently `sea_surface_wave_mean_period` in `ocean2d`/`cawo2d` for all
   ft2 days — the variable requested by BMKG, present in CLS
   `ocean2d_with_tm01` from 2002 onward. Existing ft2 history files do not
   contain the source field, so no postprocessing can invent it.

### B. Missing because postprocessing has not been run — recoverable from existing ft2 raw output

3. `ocean2d`, `ocean3d`, `wrf2d`, `wrf3d` for all ft2 raw days except the
   2015-01-13 sample (raw Feb–Jun 2015 is complete: 150 days × 24 history
   files + `wrfhtr`/`wrfplev`). All variables except
   `sea_surface_wave_mean_period` can be generated from the history files
   already on disk once the postprocessing is run.

### C. Missing products / metadata on ft2

4. CF wave attributes (`standard_name`/`long_name`/`units`/`var_desc`) in
   ft2 `ocean2d` — present on CLS, absent on ft2 (only `_FillValue`).
5. `inacawo_hindcast_wrf3d_*` file naming (ft2 sample uses `post3d_*`).
6. Standalone `tm01` product and `tm01_vs_era5` validation files — CLS
   artefacts of the old native-SWAN method (2002..2008 / 2002..2007). The
   streamlined CLS method (TM01 via `Pwave_bot`, manual rev01 §2.2) makes
   these unnecessary going forward; recorded here as inventory difference,
   **not** as items ft2 must recreate.
7. The 8 CLS `hindcast_comparison` suites (AVISO/GDP/GLOSS/INSTANT/OISST/
   TAC/WOD/WRF_ERA5). ft2 has a partial `validation/` scratch set (Argo, WOD,
   WRF–ERA5, 1995-12..1996-01 plots). Completing evaluation suites is
   separate from the output fix.

### D. Coverage difference that is *not* an ft2 obligation

8. CLS postprocessed baseline 1995..2015-01-31 (`ocean3d`/`wrf2d`/`wrf3d`/
   `roms_rst` 7336 days each). ft2's role is continuation **after**
   2015-01-31, not recreation of the CLS baseline; these are listed so the
   boundary is explicit. Note the unresolved found-today discrepancy in
   §2.1 for `ocean2d`/`ocean2d_with_tm01` earlier years — if the 2002..2012
   `ocean2d_with_tm01` folders are needed as validation reference, their
   current location must be confirmed with the CLS account owners first.
   Samples for 2013..2015-01 are present and usable.

### E. Present on ft2, absent on CLS

9. Complete raw output for **2015-02-01 .. 2015-06-30** (150 days, with the
   ROMS restart retained per day in `cawo_output` — CLS retains no output at
   all for Feb–Jun 2015, and archives restarts separately under
   `postprocessed/roms_rst`). There is therefore no CLS numeric counterpart
   for Feb–Jun 2015; the only ft2-vs-CLS numeric comparison remains
   2015-01-01..07 (`ft2_cls_20150101_identity.md`).
10. `wind_sea_wlen` / `prim_swell_wlen` in the ft2 `ocean2d` sample (from
    `WlPT01`/`WlPT02` in history). CLS delivery omits them. Whether the
    BMKG delivery specification wants them kept is an open confirmation
    item — do not silently drop or silently ship.

---

## 5. Implications

- The **only model-level omission** in ft2 output is the wave mean period
  chain (`Pwave_bot` → `sea_surface_wave_mean_period`). Everything else
  missing on ft2 is either un-run postprocessing (§4B), metadata/naming
  (§4C), or out-of-scope baseline/evaluation material (§4C–D).
- Fix order therefore stays: (1) patch source + templates and rebuild,
  (2) test-run and validate, (3) run the pending postprocessing for
  Feb–Jun 2015 raw days, (4) decide separately on rerunning Feb–Jun 2015
  for the wave variable — no other variable requires that rerun.
- No claim in this report upgrades any dataset's `integrity_status` or
  `validation_status`; catalog YAML updates, if wanted, are a separate
  change through `scripts/validate_data.py`.

## References

- `data/manifests/inventory_scan_20261123.json` (2026-11-23 catalog inventory)
- `data/datasets/dataset_cls_post_*.yaml`, `data/datasets/dataset_internal_post_sample_20150113.yaml`
- `docs/reports/cls_baseline_warm_start_findings.md`, `docs/reports/ft2_cls_20150101_identity.md`
- Manual rev01 §2.2 (wave mean period workaround) and §8 (postprocessing), in `docs/resources/`
- CLS postprocessing reference: `$SCRATCH_HISTORICAL/data/home_cawohdcst/postprocess/` (read-only)
