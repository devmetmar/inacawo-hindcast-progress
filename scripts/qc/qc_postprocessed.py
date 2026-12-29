#!/usr/bin/env python3
"""Read-only QC of post-processed NetCDF files under $CAWO_POST.

    qc_postprocessed.py OUT_DIR TASK NTASKS [WORKERS]

Each task checks files[TASK::NTASKS] and appends one JSON line per file to
OUT_DIR/results_TASK.jsonl. OUT_DIR/files.txt is the fixed file list.
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import netCDF4
import numpy as np

STAMP = re.compile(r"_(\d{4}-\d{2}-\d{2}_\d{2}:\d{2}:\d{2})\.nc$")
STILL_WRITING_S = 1800


def check(root: str, rel: str) -> dict:
    path = os.path.join(root, rel)
    result = {"file": rel, "product": rel.split("/")[0], "errors": [], "warnings": []}
    try:
        stat = os.stat(path)
        result["size"] = stat.st_size
        if time.time() - stat.st_mtime < STILL_WRITING_S:
            result["skipped"] = "modified in the last 30 minutes"
            return result
        with netCDF4.Dataset(path) as ds:
            ds.set_auto_mask(True)
            result["dims"] = {k: len(v) for k, v in ds.dimensions.items()}
            result["vars"] = sorted(ds.variables)
            for name, var in ds.variables.items():
                if var.dtype.kind not in "fiu":
                    var[:]
                    continue
                if var.ndim != 4:
                    var[:]
                    continue
                valid, low, high, infs = 0, np.inf, -np.inf, 0
                for step in range(var.shape[0]):
                    for level in range(var.shape[1]):
                        data = np.ma.filled(var[step, level].astype("f8"), np.nan)
                        infs += int(np.isinf(data).sum())
                        good = data[np.isfinite(data)]
                        if good.size:
                            valid += good.size
                            low, high = min(low, good.min()), max(high, good.max())
                        else:
                            result["errors"].append(f"{name}: level {level} has no valid value")
                if infs:
                    result["errors"].append(f"{name}: {infs} infinite values")
                if valid and low == high:
                    result["warnings"].append(f"{name}: constant {low:g}")
                if valid and max(abs(low), abs(high)) > 1e20:
                    result["errors"].append(f"{name}: unmasked fill or garbage ({low:g} to {high:g})")
            match = STAMP.search(rel)
            if match and "RUNTIME" in ds.variables:
                want = datetime.strptime(match[1], "%Y-%m-%d_%H:%M:%S").replace(tzinfo=timezone.utc)
                got = float(ds["RUNTIME"][0])
                if abs(got - want.timestamp()) > 1:
                    result["errors"].append(f"RUNTIME {got:.0f} does not match the file name")
    except Exception as exc:  # any read failure is the finding
        result["errors"].append(f"unreadable: {type(exc).__name__}: {str(exc).replace(root, '')}")
    return result


def main() -> None:
    os.environ["HDF5_USE_FILE_LOCKING"] = "FALSE"
    out, task, ntasks = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    root = os.environ["CAWO_POST"]
    files = (out / "files.txt").read_text().split()[task::ntasks]
    with open(out / f"results_{task}.jsonl", "w") as sink, ProcessPoolExecutor(workers) as pool:
        for future in as_completed([pool.submit(check, root, f) for f in files]):
            sink.write(json.dumps(future.result()) + "\n")
            sink.flush()
    print(f"task {task}: {len(files)} files done")


if __name__ == "__main__":
    main()
