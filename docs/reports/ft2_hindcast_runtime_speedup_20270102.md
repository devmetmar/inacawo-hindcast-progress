# Faster 88-node hindcast day: launch settings only

**Date:** 2027-01-02
**Audience:** hindcast team and managers
**Claim level:** reported. Slurm job records and job logs for successful runs on the production partition, read on 2027-01-02 at 07:17Z, and one full-day test compared file by file with production.
**Status:** In production since 2027-01-01, from model day 20160901. Not VERIFIED, not ACCEPTED.

---

## Summary

A coupled hindcast day now takes **27.8 minutes** on average, against **34.5 minutes** for the last 20 days of the old job script. That is 6.7 minutes, or 19%, less on the same 88 nodes. Model source, numerics, binaries and input templates did not change.

| Job time per model day | Model days | Average (min) | Median (min) | Range (min) |
|---|---|---|---|---|
| Old script, last 20 (12 to 31 Aug 2016) | 20 | 34.5 | 31.9 | 29.9 to 52.8 |
| Old script, 8 May to 31 Aug 2016 | 116 | 35.7 | 32.8 | 28.9 to 71.0 |
| New script (1 Sep to 15 Oct 2016) | 45 | 27.8 | 27.8 | 26.7 to 29.6 |

Times run from job start to job end and include successful runs only. All 45 model days on the new script finished on the first attempt.

Comparing medians, a typical day is 4.1 minutes shorter. The average gain is larger because the old script also had days of 50 minutes or more. No day on the new script has taken more than 29.6 minutes so far.

## What changed

One file in the model repository, the job script template (commit 2d98b63).

- **Rank placement.** Each node now carries a share of ROMS, SWAN and WRF ranks. Rank counts, order and tiling are the same, so existing restart files still work.
- **Model messages.** Each node writes its own log. Before, about 1.7 million lines a day went into one file, and the completion message could arrive many minutes late.
- **Completion check.** A day is marked done only after the final history and restart files are checked.

## Effect on the schedule

The 45 new days ran back to back at about 50 model days per 24 hours, with a median gap of 0.6 minutes between jobs.

The dashboard showed 3,730 days left and 43 days per 24 hours needed to finish by 31 Mar 2027, which leaves 88 days. At 27.8 minutes a day plus the gap, the remaining days take about 74 days of running. At 34.5 minutes they would take about 91 days.

These are projections. They assume no failures, no queue waits and inputs prepared in time.

## Output check

One full day (model day 20160818) was run with the new script in a separate test folder, then compared with the production run of the same day. The test took 26 minutes 33 seconds; production took 38 minutes 25 seconds.

| Output | Result |
|---|---|
| WRF restart files (5,952) | Byte-identical |
| SWAN restart files (672) | Byte-identical |
| WRF history (3) and pressure-level files (25) | Byte-identical |
| ROMS NetCDF files (25) | All values identical |
| WRF hourly diagnostic files (25) | 24 differ, only in the seven TURBDX layers |

TURBDX differed in up to about 7.6% of grid points. A six-hour rerun with the old placement showed differences in the same variables, so they are not specific to the new placement. The cause was not investigated.

## Limitations

- Output was compared for the test day only. Production days since then passed the job's own file checks, not a value comparison.
- The old and new days cover different model dates, so part of the difference may come from the weather simulated or from cluster load.
- The test ran on the development partition. The production figures above come from the production partition.
- To go back, restore the previous job script template and replace the copy in any day folder already prepared.
