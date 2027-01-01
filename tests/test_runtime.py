import importlib.util
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("runtime", ROOT / "scripts" / "live" / "runtime.py")
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)

WROTE = datetime(2026, 12, 31, 0, 30, tzinfo=timezone.utc).timestamp()


def _row(number, name, state, elapsed, start="2026-12-31T00:00:00", end="2026-12-31T00:36:00", folder="/x", submit=""):
    return "|".join((number, name, state, str(elapsed), start, end, folder, submit))


def test_jobs_are_mapped_to_model_days() -> None:
    array = "sbatch --export=ALL,IHT_START_DATE=20160228,IHT_END_DATE=20160302 --array=0-3 x.bash"
    text = "\n".join((
        # Only the run that was going when the restart was written counts.
        _row("1", "HDCST-FT", "CANCELLED by 1", 500, "2026-12-30T00:00:00", "2026-12-30T00:08:00", "/r/f20160815"),
        _row("2", "HDCST-FT", "CANCELLED by 1", 2160, folder="/r/f20160815"),
        _row("3_2", "run_real", "COMPLETED", 320, submit=array),
        _row("4_2", "run_real", "COMPLETED", 4, submit=array),  # skip of a finished product
        _row("5_1", "swan_bc", "COMPLETED", 4, submit=array),
        _row("6_0", "postR2d_days", "FAILED", 900, submit=array),
        _row("7_[3-9%2]", "run_real", "PENDING", 0, submit=array),
    ))
    assert runtime.parse_jobs(text, lambda day: WROTE) == {
        "2016-08-15": {"model": 2160},
        "2016-03-01": {"real": 320},  # 2016 is a leap year
        "2016-02-29": {"swan": 4},
    }


def test_history_file_holds_one_line_per_day(tmp_path) -> None:
    days = {"2016-01-02": {"model": 2}, "2016-01-01": {"model": 1, "download": 3}}
    path = tmp_path / "runtime.json"
    path.write_text(runtime.dump(days), encoding="utf-8")
    assert runtime.load(path) == days
    assert len(path.read_text(encoding="utf-8").splitlines()) == 4
