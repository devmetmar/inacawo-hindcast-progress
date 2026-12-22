# Dataset inventory manifests

Lightweight inventory summaries only (day-directory counts, sizes, samples).

- Do **not** store NetCDF payloads or full sensitive logs here.
- `created_at` is never inferred from filesystem mtime.
- `internal_cawo_post_2015_20261222.json` is a 2015-only internal postprocess inventory (directory names / file counts). It does not replace the CLS `inventory_scan_20261123.json`.
- Checksums are recorded only when an explicit checksum campaign exists (`checksum_ref`).
