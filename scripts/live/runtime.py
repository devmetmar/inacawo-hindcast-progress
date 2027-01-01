#!/usr/bin/env python3
"""Keep the run time of every step for every hindcast day in data/live/runtime.json.

Read-only on scratch and Slurm. Needs CAWO_INPUT and CAWO_POST. Days already in
the file are kept, so the history outlives Slurm accounting and scratch clean-up.
Only dates and seconds are written.
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "data" / "live" / "runtime.json"
FIRST_RECORD = "2026-11-01"  # before the first job in Slurm accounting
ARRAY_JOBS = {
    "run_ungrib": "ungrib",
    "run_metgrid": "metgrid",
    "run_real": "real",
    "swan_bc": "swan",
    "forcing_days": "forcing",
    "postR2d_days": "ocean2d",
    "postR3d_days": "ocean3d",
    "post2d_days": "wrf2d",
    "post3d_days": "wrf3d",
}
# A task that only finds its product already there ends in seconds. ungrib and
# SWAN boundary are that short when they do work, so they are not filtered.
MIN_SECONDS = {step: 30 for step in ("metgrid", "real", "forcing", "ocean2d", "ocean3d", "wrf2d", "wrf3d")}
FINALIZE_S = 300  # a job may be cancelled a little after it wrote the restart


def _epoch(stamp: str) -> float | None:
    try:
        return datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def parse_jobs(text: str, restart_time) -> dict:
    """Rows of "JobID|JobName|State|ElapsedRaw|Start|End|WorkDir|SubmitLine" to {day: {step: seconds}}.

    restart_time(day as YYYYMMDD) gives when that day's restart file was written.
    """
    found: dict = {}
    for line in text.splitlines():
        parts = line.split("|", 7)
        if len(parts) != 8 or not parts[3].isdigit():
            continue
        number, name, state, elapsed, start, end, folder, submit = parts
        elapsed = int(elapsed)
        if name == "HDCST-FT":
            # A finished run is cancelled by its submitter, so the state says little.
            # The run that wrote the day's restart is the one that produced the day.
            day = re.search(r"/f(\d{8})$", folder)
            began, ended = _epoch(start), _epoch(end)
            wrote = restart_time(day[1]) if day else None
            if wrote and began and ended and began <= wrote <= ended + FINALIZE_S:
                found.setdefault(_iso(day[1]), {})["model"] = elapsed
        elif name in ARRAY_JOBS and state == "COMPLETED":
            step = ARRAY_JOBS[name]
            first = re.search(r"IHT_START_DATE=(\d{8})\b", submit)
            index = re.search(r"_(\d+)$", number)
            if not first or not index or elapsed < MIN_SECONDS.get(step, 0):
                continue
            day = datetime.strptime(first[1], "%Y%m%d") + timedelta(days=int(index[1]))
            record = found.setdefault(day.date().isoformat(), {})
            record[step] = max(elapsed, record.get(step, 0))
    return found


def _iso(day: str) -> str:
    return f"{day[:4]}-{day[4:6]}-{day[6:]}"


def sacct() -> str:
    try:
        return subprocess.run(
            ["sacct", "-u", os.environ.get("USER", ""), "-X", "-n", "-P", "-S", FIRST_RECORD,
             "--format=JobID,JobName,State,ElapsedRaw,Start,End,WorkDir,SubmitLine"],
            capture_output=True, text=True, check=True, timeout=120, env={**os.environ, "TZ": "UTC"},
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def input_files(root: str, day: str) -> list[str]:
    return [
        f"{root}/{folder}/era5_{day}/{stem}_part{i}.grib"
        for folder, stem in (("era5", "era5_surface"), ("era5", "era5_pl"), ("era5_waves", "era5_waves"))
        for i in (1, 2)
    ] + [f"{root}/mercator/GLORYS_Reanalysis_LO_{_iso(day)}T00:00:00.nc"]


def download_seconds(root: str, days: list[str]) -> dict:
    """Seconds from creation to last write, added over a day's input files.

    Downloads run outside Slurm, so the files are the only record. Waiting in the
    provider's queue is not included. Days with a file missing or still being
    written are left for a later run.
    """
    wanted = {path: day for day in days for path in input_files(root, day) if os.path.isfile(path)}
    paths = list(wanted)
    times: dict = {}
    for i in range(0, len(paths), 1000):
        out = subprocess.run(
            ["stat", "-c", "%W %Y %s %n", *paths[i : i + 1000]], capture_output=True, text=True, timeout=300
        ).stdout
        for line in out.splitlines():
            born, changed, size, path = line.split(" ", 3)
            if int(born) > 0 and int(size) > 1000 and time.time() - int(changed) > 900:
                times.setdefault(wanted[path], []).append(max(0, int(changed) - int(born)))
    return {_iso(day): sum(v) for day, v in times.items() if len(v) == len(input_files(root, day))}


def load(path: Path = HISTORY) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))["days"]
    except (OSError, ValueError, KeyError):
        return {}


def dump(days: dict) -> str:
    """One line per day, so that each update is a small diff."""
    rows = ",\n".join(f' "{d}": {json.dumps(days[d], sort_keys=True, separators=(",", ":"))}' for d in sorted(days))
    return f'{{"days": {{\n{rows}\n}}}}\n'


def update(input_root: str, post_root: str, years=range(2016, 2027)) -> bool:
    """Merge what can be read now into the history. True when it changed."""
    output = os.environ.get("CAWO_OUTPUT") or str(Path(post_root).parent / "cawo_output")

    def restart_time(day: str) -> float | None:
        try:
            return os.path.getmtime(f"{output}/f{day}/cawo_g2.8.0_rst_{day}_12.nc")
        except OSError:
            return None

    old = load()
    days = {d: dict(v) for d, v in old.items()}
    for day, steps in parse_jobs(sacct(), restart_time).items():
        days.setdefault(day, {}).update(steps)
    missing = []
    for year in years:
        day = date(year, 1, 1)
        while day.year == year:
            if "download" not in days.get(day.isoformat(), {}):
                missing.append(day.strftime("%Y%m%d"))
            day += timedelta(days=1)
    for day, seconds in download_seconds(input_root, missing).items():
        days.setdefault(day, {})["download"] = seconds
    if days == old:
        return False
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(dump(days), encoding="utf-8")
    return True


def main() -> int:
    source, post = os.environ.get("CAWO_INPUT", ""), os.environ.get("CAWO_POST", "")
    if not (os.path.isdir(f"{source}/era5") and os.path.isdir(f"{post}/ocean2d")):
        sys.exit("CAWO_INPUT or CAWO_POST is not readable; nothing written")
    print("changed" if update(source, post) else "unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
