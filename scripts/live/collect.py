#!/usr/bin/env python3
"""Count input and output days on scratch and write them into data/.

Read-only on scratch. Needs CAWO_INPUT and CAWO_POST. Writes data/live/status.json
and data/manifests/day_presence_YYYY.json (2016 onward). The day rules mirror
logs/hindcast/year_input_lib.bash in inacawo-iht; keep them in step.
Prints "changed" when the published numbers differ, "unchanged" otherwise.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import runtime

ROOT = Path(__file__).resolve().parents[2]
INPUT = os.environ.get("CAWO_INPUT", "")
POST = os.environ.get("CAWO_POST", "")
YEARS = range(2016, 2027)
PRODUCTS = {"ocean2d": 24, "ocean3d": 8, "wrf2d": 8, "wrf3d": 8}
HEARTBEAT_S = 3600
LOG_DIR = os.environ.get("IHT_LOG_DIR", os.path.expanduser("~/inacawo-iht/logs/hindcast"))
LOGS = {
    "Hindcast 2016": "y2016_orch_latest.log",
    "Forcing 2016": "y2016_pre_ahead_latest.log",
    "Input campaign 2017-2026": "y2017_2025_campaign_latest.log",
}
LOG_LINES = 15
# The page is public: only timestamped progress lines are taken, then cleaned.
LOG_LINE = re.compile(r"^(?:(ERROR|WARN(?:ING)?): )?\[\d{4}-(\d\d-\d\d)T(\d\d:\d\d):\d\dZ\] (.*)$")
NOISE = re.compile(r"cap \d+; skip|orchestrator live")
SECRET = re.compile(r"(?i)password|passwd|token|secret|api[_-]?key|authorization")
HIDE = [
    (re.compile(r"(?:\$\{?\w+\}?|~|(?<![\w.]))/[\w.$:{}@+-]+(?:/[\w.$:{}@+-]*)*"), "<path>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "<ip>"),
    (re.compile(r"\bmdc\w*(?:\[[\d,-]+\])?"), "<node>"),
    (re.compile(r"\bcawohdcst\w*"), "<user>"),
    (re.compile(r"\S+@\S+"), "<address>"),
]


def size(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def count_files(path: str, suffix: str = "") -> int:
    try:
        return sum(1 for n in os.listdir(path) if n.endswith(suffix))
    except OSError:
        return 0


def gribs(folder: str, stem: str) -> bool:
    return all(size(f"{folder}/{stem}_part{i}.grib") > 1000 for i in (1, 2))


def regular(path: str) -> bool:
    return os.path.isfile(path) and not os.path.islink(path)


INPUTS = {
    "ERA5 surface": lambda d, iso: gribs(f"{INPUT}/era5/era5_{d}", "era5_surface"),
    "ERA5 pressure": lambda d, iso: gribs(f"{INPUT}/era5/era5_{d}", "era5_pl"),
    "ERA5 waves": lambda d, iso: gribs(f"{INPUT}/era5_waves/era5_{d}", "era5_waves"),
    "GLORYS": lambda d, iso: size(f"{INPUT}/mercator/GLORYS_Reanalysis_LO_{iso}T00:00:00.nc") > 1_000_000,
    "WPS real": lambda d, iso: all(
        regular(f"{INPUT}/wps_run/era5_{d}/real/{n}")
        for n in ("wrfinput_d01", "wrfbdy_d01", "wrflowinp_d01")
    ),
    "SWAN boundary": lambda d, iso: count_files(f"{INPUT}/swan_bcs/era5_{d}") == 340,
    "ROMS forcing": lambda d, iso: all(
        os.path.isfile(f"{INPUT}/roms_forcing/f{d}/ocnG/{n}") for n in ("ocean_clm.nc", "ocean_bry.nc")
    ),
}


def days_of(year: int):
    day = date(year, 1, 1)
    while day.year == year:
        yield day.strftime("%Y%m%d"), day.isoformat()
        day += timedelta(days=1)


def complete_output() -> tuple[dict, int]:
    """Days with a full file set per product, and ocean2d days finished in 24 h."""
    found = {name: [] for name in PRODUCTS}
    recent = 0
    for name, expected in PRODUCTS.items():
        for year in YEARS:
            for day, _ in days_of(year):
                folder = f"{POST}/{name}/f{day}"
                if count_files(folder, ".nc") >= expected:
                    found[name].append(day)
                    if name == "ocean2d" and time.time() - os.path.getmtime(folder) < 86400:
                        recent += 1
    return found, recent


DOWNLOAD = ("ERA5 surface", "ERA5 pressure", "ERA5 waves", "GLORYS")
PREP = ("WPS real", "SWAN boundary", "ROMS forcing")


def day_state(flags: list) -> str:
    """P when every check holds, A when only some do, N when none does."""
    return "P" if all(flags) else "A" if any(flags) else "N"


def stages(ready: dict) -> dict:
    """One letter per day for each pipeline stage, from the input checks and the output files."""
    output = os.environ.get("CAWO_OUTPUT") or str(Path(POST).parent / "cawo_output")
    out = {}
    for year in YEARS:
        manifest = read(ROOT / "data" / "manifests" / f"day_presence_{year}.json")
        post = {p: set(manifest.get("streams", {}).get("internal", {}).get(p, [])) for p in PRODUCTS}
        lanes = {"download": "", "prep": "", "model": "", "post": ""}
        for day, _ in days_of(year):
            done = [day in post[p] for p in PRODUCTS]
            lanes["download"] += day_state([ready[day][n] for n in DOWNLOAD])
            lanes["prep"] += day_state([ready[day][n] for n in PREP])
            # Raw model output may be cleared later, so finished post-processing also counts.
            restart = f"{output}/f{day}/cawo_g2.8.0_rst_{day}_12.nc"
            lanes["model"] += "P" if all(done) or size(restart) >= 10_000_000_000 else "N"
            lanes["post"] += day_state(done)
        out[str(year)] = lanes
    return out


def clean_line(line: str) -> str | None:
    """A progress line made safe to publish, or None to leave it out."""
    match = LOG_LINE.match(line.strip())
    if not match or NOISE.search(line) or SECRET.search(line):
        return None
    level, day, clock, text = match.groups()
    for pattern, stand_in in HIDE:
        text = pattern.sub(stand_in, text)
    return f"{day} {clock} {level + ' ' if level else ''}{text[:160]}"


def recent_logs() -> dict:
    logs = {}
    for label, name in LOGS.items():
        try:
            with open(f"{LOG_DIR}/{name}", "rb") as handle:
                handle.seek(max(0, os.path.getsize(handle.name) - 20_000_000))
                text = handle.read().decode("utf-8", "replace")
        except OSError:
            continue
        # Keep only the latest copy of a repeated message.
        latest: dict = {}
        for c in filter(None, map(clean_line, text.splitlines())):
            latest.pop(c[12:], None)
            latest[c[12:]] = c
        lines = list(latest.values())
        if lines:
            logs[label] = lines[-LOG_LINES:]
    return logs


def current_day(jobs: dict) -> dict:
    """The 2016 model day last started by the orchestrator, and whether it still runs."""
    try:
        with open(f"{LOG_DIR}/{LOGS['Hindcast 2016']}", encoding="utf-8", errors="replace") as handle:
            days = re.findall(r"\] HINDCAST day (\d{8})\b", handle.read())
    except OSError:
        return {}
    if not days:
        return {}
    active = [name for name, states in jobs.items() if states.get("running")]
    if any(name.startswith("HDCST") for name in active):
        state = "model running"
    elif any(name.split("-")[0] == "y2016" for name in active):
        state = "between model runs"
    else:
        state = "not running"
    day = days[-1]
    return {"2016": {"day": f"{day[:4]}-{day[4:6]}-{day[6:]}", "state": state}}


def queue() -> dict:
    try:
        out = subprocess.run(
            ["squeue", "-h", "-u", os.environ.get("USER", ""), "-r", "-o", "%j|%T"],
            capture_output=True, text=True, check=True, timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    jobs: dict = {}
    for line, n in Counter(out.split()).items():
        name, state = line.rsplit("|", 1)
        if state in {"RUNNING", "PENDING"}:
            jobs.setdefault(name, {})[state.lower()] = n
    return dict(sorted(jobs.items()))


# Only the numbers and dates found here are published, never the log text.
POST_PRODUCT = {"postR2d_days": "ocean2d", "postR3d_days": "ocean3d", "post2d_days": "wrf2d", "post3d_days": "wrf3d"}
DAY_MARKS = (
    r"^\++ current_date=(\d{8})$",           # WPS metgrid and real
    r"^TASK_ID \d+ processing \D*(\d{8})",    # WPS ungrib and SWAN boundary
    r"result=success.*|day=(\d{4}\.\d\d\.\d\d), result=success",  # ROMS forcing
)


def run(*command: str) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def read_end(path: str, limit: int = 2_000_000) -> str:
    try:
        with open(path, "rb") as handle:
            handle.seek(max(0, os.path.getsize(path) - limit))
            return handle.read().decode("utf-8", "replace")
    except OSError:
        return ""


def read_start(path: str, limit: int = 1_000_000) -> str:
    try:
        with open(path, "rb") as handle:
            return handle.read(limit).decode("utf-8", "replace")
    except OSError:
        return ""


def seconds(clock: str) -> int:
    """Slurm durations: [days-]hours:minutes:seconds, or minutes:seconds."""
    days, _, rest = clock.rpartition("-")
    total = 0
    for part in rest.split(":"):
        if not part.isdigit():
            return 0
        total = total * 60 + int(part)
    return total + 86400 * int(days or 0)


def iso_day(text: str) -> str:
    text = text.replace(".", "").replace("-", "")
    return f"{text[:4]}-{text[4:6]}-{text[6:8]}"


def model_progress(folder: str, log: str) -> dict:
    """Hours simulated of the 24 in one run, which starts at 12:00 on the folder's day."""
    found = re.search(r"f(\d{8})$", folder)
    if not found:
        return {}
    start = datetime.strptime(found[1], "%Y%m%d") + timedelta(hours=12)
    steps = re.findall(r"^ +\d+ +(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", log, re.M)
    hours = (datetime.fromisoformat(steps[-1]) - start).total_seconds() / 3600 if steps else 0
    return {"day": iso_day(found[1]), "done": max(0, min(24, round(hours, 1))), "total": 24}


def model_log(folder: str, output: str) -> str:
    """The file holding the ocean time steps of a coupled run.

    Newer job scripts write one log per node in model_logs_<job>_<restart>/, and
    the ocean's first rank is on the first host of hostfile.<job>. Older runs
    keep everything in the Slurm output file.
    """
    job = re.search(r"log_run_(\d+)\.out$", output)
    if job:
        logs = Path(folder).glob(f"model_logs_{job[1]}_*")
        newest = max(logs, key=lambda p: int(p.name.rsplit("_", 1)[1]), default=None)
        host = read_start(f"{folder}/hostfile.{job[1]}", 200).split()
        if newest and host:
            return str(newest / f"{host[0]}.out")
    return output


def job_progress(name: str, folder: str, output: str) -> dict:
    """The day a job works on and, where it can be counted, how far it is."""
    if name.startswith("HDCST"):
        return model_progress(folder, read_end(model_log(folder, output)))
    if name in POST_PRODUCT:
        product = POST_PRODUCT[name]
        written = re.findall(rf"/{product}/f(\d{{8}})/", read_end(output, 200_000))
        if not written:
            return {}
        total = PRODUCTS[product]
        done = min(total, count_files(f"{POST}/{product}/f{written[-1]}", ".nc"))
        return {"day": iso_day(written[-1]), "done": done, "total": total}
    text = read_start(output) + read_end(output, 200_000)
    for mark in DAY_MARKS:
        days = [d for d in re.findall(mark, text, re.M) if d]
        if days:
            record = {"day": iso_day(days[-1])}
            if name.startswith("forcing"):
                day = date.fromisoformat(record["day"])
                record.update(done=day.timetuple().tm_yday, total=date(day.year, 12, 31).timetuple().tm_yday)
            return record
    return {}


def running_jobs() -> list:
    user = os.environ.get("USER", "")
    jobs = []
    out = run("squeue", "-h", "-u", user, "-r", "-t", "RUNNING", "-o", "%i|%j|%M|%l|%D")
    for line in out.splitlines()[:60]:
        number, name, elapsed, limit, nodes = line.split("|")
        detail = dict(re.findall(r"^ *(StdOut|WorkDir)=(.*)$", run("scontrol", "show", "job", number), re.M))
        jobs.append({
            "name": name, "elapsed": seconds(elapsed), "limit": seconds(limit), "nodes": int(nodes),
            **job_progress(name, detail.get("WorkDir", ""), detail.get("StdOut", "")),
        })
    return sorted(jobs, key=lambda j: (j["name"], j.get("day", "")))


def downloading() -> int | None:
    """The year being downloaded. Downloads run beside the queue, on the login node."""
    found = re.search(r"run_year_download\.sh (\d{4})", run("pgrep", "-u", os.environ.get("USER", ""), "-af", "run_year_download"))
    return int(found[1]) if found else None


def read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    # An unmounted or unset root would look like "no data"; refuse instead.
    if not (os.path.isdir(f"{INPUT}/era5") and os.path.isdir(f"{POST}/ocean2d")):
        sys.exit("CAWO_INPUT or CAWO_POST is not readable; nothing written")
    now = datetime.now(timezone.utc)
    changed = False
    found, recent = complete_output()
    for year in YEARS:
        path = ROOT / "data" / "manifests" / f"day_presence_{year}.json"
        old = read(path).get("streams", {}).get("internal", {})
        # Union with the earlier list: a day stays counted after it is moved off scratch.
        internal = {
            p: sorted(set(old.get(p, [])) | {d for d in found[p] if d.startswith(str(year))})
            for p in PRODUCTS
        }
        if not any(internal.values()) or internal == {p: old.get(p, []) for p in PRODUCTS}:
            continue
        changed = True
        write(path, {
            "scan_date": now.date().isoformat(),
            "basis": "file_counts",
            "source_inventory": "$CAWO_POST",
            "year": year,
            "notes": "Days with full file counts, collected automatically. Not integrity VERIFIED.",
            "streams": {"cls_brazil": {p: [] for p in PRODUCTS}, "internal": internal},
        })
    ready = {d: {name: ok(d, iso) for name, ok in INPUTS.items()} for year in YEARS for d, iso in days_of(year)}
    inputs = {
        str(year): {
            "days": sum(1 for _ in days_of(year)),
            **{name: sum(1 for d, _ in days_of(year) if ready[d][name]) for name in INPUTS},
        }
        for year in YEARS
    }
    disk = shutil.disk_usage(INPUT)
    jobs = queue()
    status = {
        "inputs": inputs,
        "stages": stages(ready),
        "queue": jobs,
        "jobs": running_jobs(),
        "downloading": downloading(),
        "current": current_day(jobs),
        "scratch_use_percent": round(100 * disk.used / (disk.used + disk.free)),
        "days_last_24h": recent,
        "logs": recent_logs(),
    }
    changed = runtime.update(INPUT, POST, YEARS) or changed
    path = ROOT / "data" / "live" / "status.json"
    old = read(path)
    stamp = old.pop("checked_at", None)
    age = (now - datetime.fromisoformat(stamp)).total_seconds() if stamp else HEARTBEAT_S
    if changed or status != old or age >= HEARTBEAT_S:
        changed = True
        write(path, {"checked_at": now.isoformat(timespec="seconds"), **status})
    print("changed" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
