# User Guide

## Who this is for

Scientists and HPC operators tracking INACAWO hindcast progress.

## Daily loop

```bash
export PATH="$HOME/inacawo-deps/miniforge3/envs/hindcast/bin:$PATH"
cd "$HOME/inacawo-hindcast-progress"

# 1) Optional read-only job snapshot
python scripts/collect_slurm_readonly.py

# 2) Register or update YAML entities (prefer helpers)
python scripts/new_run.py --id run_2015_a01 --period-id period_2015 \
  --start 2015-01-01 --end 2015-01-31 --owner member_02

# 3) Validate + metrics + dashboard
python scripts/validate_data.py
python scripts/compute_progress.py
python dashboard/generate.py
```

Open `dashboard/public/index.html` in a browser. The Progress page is for all readers; the Status page has the pipeline, running jobs, inputs, queue, logs, output per product and reports.

## Updating status safely

1. Change only the relevant YAML entity file.
2. Add evidence references for `verified` / `accepted` claims.
3. Log significant transitions:

```bash
python scripts/log_activity.py \
  --actor member_02 \
  --entity-type run \
  --entity-id run_2015_a01 \
  --action status_change \
  --previous-state RUNNING \
  --new-state COMPLETED \
  --evidence "slurm job 12345"
```

4. Run validators before committing.

## Interpreting the dashboard

- **NEAR REALTIME** in the header shows while the collected data is under 90 minutes old. Data is collected about every 5 minutes, and open pages reload when newer data is published.
- **Days prepared ahead**: days after the model's current position whose WPS, SWAN and ROMS inputs are all in place.
- **Waiting for post**: model days not yet post-processed.
- **Pipeline rings**: share of days in 2016 to 2026 through each step (download, prep, model run, post-processing). These totals differ from the Progress headline, which also counts 2015.
- **What is running**: one block per Slurm step, plus the input download. Model progress is counted in simulated hours, post-processing in files written. "About N min left" is a rough guess from the speed so far.
- **Year status on the Progress page**: "all 365 days" means all output files exist. "ready to run" means every input day is ready. "input 52% ready" appears once at least 5% of input days are ready; below that the year reads "not started".
- **Day counts**: days that have all four products. Historical years count CLS output. From 2015 a day counts if the internal hindcast or the CLS (cawohdcst) output has it.
- Day counts come from `day_presence_YYYY.json` when present, otherwise from the latest `inventory_scan_*.json`. From 2016 the publisher recounts them about every 5 minutes.
- **Year status**: Running, Blocked and Failed follow the period's `execution_status`. "Files present" and "Partial" follow the day counts. "Verified" and "Accepted" appear only when the period records them.
- **Troubleshooting record** comes from `data/troubleshooting.yaml`. Add an entry (date, area, problem, fix, status) for each new problem.
- **Automatic updates** come from `scripts/live/publish.sh`, run by cron from a dedicated clone. It counts input and output days (`scripts/live/collect.py`), rebuilds the page and pushes with its own deploy key. It also records how far each year is through the four steps and what each running job is working on (dates, counts, elapsed time and node count only), and publishes the last progress lines of three pipeline logs, with paths and machine names hidden. Log: `$WORK_BASE/logs/live_dashboard.log`. Remove the cron line to stop it.
- **QC** of post-processed files: `scripts/qc/qc_postprocessed.py` (read-only). Run it as a Slurm array, not on the login node.
- **Runtime history** (Status page, open by default): run time per model day for download, prep, model run and post-processing, from `scripts/live/runtime.py`. Model, prep and post times come from Slurm accounting; download time is read from the input files. Kept in `data/live/runtime.json`.
- **Forecast**: the days left divided by the days finished in the last 24 hours, compared with `metadata.target` in `data/project.yaml`. `metadata.pace` there is used only when no live count exists.
- **Tasks in progress** and **To do and issues** follow task and issue `status`; the model day comes from the orchestrator log.
- Dataset records, workflow stages, metrics and saved HPC snapshots are not on the pages; the Status page shows the live jobs instead. Read them in `data/` or run `python scripts/compute_progress.py`.


## Registering a dataset

1. Add `data/datasets/dataset_<name>.yaml` conforming to `schemas/dataset.schema.json`.
2. Set `origin` (`cls_brazil` | `internal` | …) and `product` (`ocean2d` / `ocean3d` / `wrf2d` / `wrf3d` / …).
3. Record `catalogued_at` as the catalog registration date (when the YAML was added).
4. Leave `created_at` null unless you have **scientific creation evidence** and document it in `created_at_provenance`. Do **not** use filesystem mtime, git commit time, or HPC start time as creation.
5. Optionally set `lifecycle_status`; otherwise the dashboard derives a conservative status from integrity/validation fields.
6. Link work with `related_task_ids` and/or task `related_dataset_ids`.
7. Store paths as placeholders; keep manifests/checksums as references only — never copy NetCDF into this repo.
8. Validate: `python scripts/validate_data.py` then regenerate the dashboard.

## Recording lifecycle dates and evidence

| Field | Meaning |
|-------|---------|
| `created_at` | When outputs were actually created (evidenced only) |
| `catalogued_at` | When the tracking record was registered |
| `last_inventory_scan` | Last directory/manifest inventory |
| `verified_at` | When integrity verification finished |
| `accepted_at` | When human acceptance was recorded |
| `integrity_status` / `validation_status` | Inventory integrity vs scientific validation |

Log significant changes with `scripts/log_activity.py` so the dataset timeline stays auditable.

## Creating TODOs linked to datasets

1. Add `data/tasks/task_<name>.yaml`.
2. Set `related_dataset_ids`, optional `related_period_ids` / `related_product`.
3. Use real `owner` member IDs from `data/team.yaml` — do not invent names or due dates.
4. Mirror links on the dataset with `related_task_ids` when useful.
5. Status grouping on the dashboard uses task `status` and explicit `due_date` only (no invented overdue).

## What not to do

- Do not edit model/HPC working directories from this workflow.
- Do not mark years complete without evidence.
- Do not invent validation thresholds, creation dates, or team identities.
