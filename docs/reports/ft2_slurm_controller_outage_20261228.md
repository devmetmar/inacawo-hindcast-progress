# Slurm controller outage during 2017–2025 input campaign

**Date:** 2026-12-28
**Audience:** `cawohdcst_ft2` operators
**Claim level:** reported. Grafana alert screenshot plus login-node Slurm checks. Not a cluster-admin root-cause record.
**Status:** `slurmctld` primary at `slurmvip` was DOWN at 2026-12-28T08:14:59Z. The 2017–2025 input campaign is stopped. This is a cluster management-plane failure, not a hindcast science result.

---

## What failed

The Slurm controller became unreachable from `mdclogin1`. `scontrol ping` reported `Slurmctld(primary) at slurmvip is DOWN`. `squeue` / `sinfo` returned `Unable to contact slurm controller`. Host `10.32.200.8` did not answer ping; ports 6817 and 6819 were closed.

The Grafana Alerts Dashboard (Last 6 hours) showed 39 warning alerts, 78 critical alerts, and 1 host down. The firing critical alert was `HAClusterResourceFailed` on `mdcmngt09100`, created 2026-12-28 15:08:58 local time (UTC+7).

## Timeline

Grafana table times below match the UTC incident window. The sidebar created time is local UTC+7.

| Time | Source | Event |
|------|--------|-------|
| 07:57:52Z | Grafana | Multiple `systemd` service crashes on `mdcmngt1:9100` |
| 07:56–07:57Z | Campaign logs | 2017 real `667337` and ocnG `666373` still `RUNNING`; orchestrator exited after treating the jobs as finished |
| 07:59:52Z | Grafana | `drsrv@mdc.service` not active on `mdcmngt1:9100` |
| 08:00:21Z | Grafana | `slurm_exporter` `almost-9341` down more than 1 minute |
| 08:00:58Z | Grafana | `HAClusterResourceFailcountHigherThreshold` |
| 08:03:52Z | Grafana | `systemd` crash on `mdcmngt09100` |
| 08:08:58Z | Grafana | `HAClusterResourceFailed`: resource failed on node `mdcmngt09100` |
| 08:10:58Z | Grafana | BMC sensor alert on `mdcl156-bmc` |
| 08:14:59Z | Login node | `slurmvip` still DOWN; campaign process absent |

Until about 07:57–07:59Z, 2017 jobs were still finishing: real through `20170109`, ocnG through `2017-03-13`. After the controller outage, reported counts stayed at real 10/366 and ROMS 72/366.

## What this was not

This outage was not caused by the 2017–2025 hindcast input campaign. The failed component is the HA cluster resource on the management node, and `slurmctld` itself is down. The campaign only monitored the queue. Its waiter then mishandled the outage: a failed `squeue` looked like job completion, and `sacct` `RUNNING` was treated as failure.

The BMC sensor alert on `mdcl156` is concurrent evidence of wider hardware/management noise. It is not shown here as the cause of the Slurm outage.

## Impact on 2017–2025 inputs

- Campaign orchestrator stopped at 2026-12-28T07:57:13Z.
- 2017 downloads and SWAN were already complete.
- 2017 ungrib and metgrid had completed before real started.
- 2017 real and ocnG were incomplete when monitoring died.
- 2019–2025 downloads had not started.
- `/scratch` Use% was 92, below the 95 stop.

These are reported operational counts, not integrity VERIFIED or scientifically ACCEPTED.

## Mitigation

1. Do not relaunch the campaign while `scontrol ping` reports `slurmvip` DOWN.
2. Ask cluster admins to restore the HA resource on `mdcmngt09100` / `mdcmngt1` and confirm `slurmctld` plus `slurmdbd`.
3. After Slurm returns, inspect leftover 2017 real `667337` and ocnG `666373` before any new submit.
4. Resume with the hardened orchestrator: controller outages stay in wait, active ledger jobs are attached, complete days are skipped.
5. Keep the exclusive-campaign lock so only one 2017–2025 orchestrator runs.
6. Recheck `/scratch` Use% before resume; stop at 95.
7. Record recovery time and leftover job states in a later reported note. Do not mark products VERIFIED or ACCEPTED from job completion alone.

## Evidence

- Grafana Alerts Dashboard screenshot, Last 6 hours, captured 2026-12-28 afternoon UTC+7.
- Login-node checks: `scontrol ping`, `squeue`, `sinfo`, ping/ports to `10.32.200.8`.
- Campaign log `y2017_2025_campaign_latest.log` and 2017 real/ocnG job logs.
