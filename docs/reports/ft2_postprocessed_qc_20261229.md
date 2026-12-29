# QC of ft2 post-processed NetCDF files

**Date:** 2026-12-29
**Audience:** hindcast team and managers
**Claim level:** measured. Every file in the list taken at 2026-12-29T07:20Z was read in full.
**Status:** 1 unreadable file out of 23,030. It was regenerated and now passes. No other errors.

---

## Result

| Product | Files checked | Errors found | Errors left |
|---|---|---|---|
| ocean2d | 11,284 | 0 | 0 |
| ocean3d | 3,913 | 0 | 0 |
| wrf2d | 3,917 | 0 | 0 |
| wrf3d | 3,916 | 1 | 0 |

## The bad file

- `wrf3d` 2016-04-02 06:00 (day folder f20160401) failed to read with an HDF error.
- It was regenerated from the model output for that hour. No simulation was rerun.
- The new file has the same size as the other wrf3d files and passes all checks.
- The bad copy is kept outside the product tree for inspection. The cause is not known.

## What was checked

- Each file opens and every variable reads in full.
- Every level of each gridded variable has valid values, with no infinite or unmasked fill values.
- No gridded variable is constant.
- The time inside the file matches the time in the file name.
- Variables and dimensions were compared across files of the same product.

## Notes

- Some ocean2d files have a different variable set: the old 2015-01-13 sample (no wave mean period) and the `pre_cls_align` backup folders. These are superseded copies, not errors.
- Files that the running 2016 job had just written were checked in a second pass.
- Files written after 07:20Z are not covered.

## Not covered

- The files have no checksums, so a silent value change that still looks plausible cannot be detected.
- This is not a scientific validation.
- Raw model output and the historical CLS archive were not checked.
