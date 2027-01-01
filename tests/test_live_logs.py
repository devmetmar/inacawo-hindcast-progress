import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "live"))
import collect  # noqa: E402
from collect import clean_line  # noqa: E402


def test_log_line_hides_paths_nodes_users_and_addresses() -> None:
    line = clean_line(
        "ERROR: [2026-12-29T07:57:13Z] failed /scratch/cawohdcst_ft2/a/b on mdc[372-557] "
        "10.1.2.3 cawohdcst_ft2 a@b.id $CAWO_INPUT/era5 ~/x/y.sh log=/home/u/z"
    )
    assert line.startswith("12-29 07:57 ERROR failed <path>")
    for secret in ("/scratch", "/home", "mdc", "10.1.2.3", "cawohdcst", "a@b.id", "era5", "y.sh"):
        assert secret not in line


def test_log_line_drops_untimed_noisy_and_secret_lines() -> None:
    assert clean_line("Submitted batch job 1") is None
    assert clean_line("[2026-12-29T13:32:57Z] gcawo kick cap 3; skip 20160521") is None
    assert clean_line("[2026-12-29T13:32:57Z] token=abc") is None


def test_current_day_is_the_last_one_started(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(collect, "LOG_DIR", str(tmp_path))
    (tmp_path / collect.LOGS["Hindcast 2016"]).write_text(
        "[2026-12-29T01:00:00Z] HINDCAST day 20160603\n[2026-12-29T02:00:00Z] HINDCAST day 20160604\n"
    )
    jobs = {"HDCST-FT": {"running": 1}}
    assert collect.current_day(jobs) == {"2016": {"day": "2016-06-04", "state": "model running"}}
    assert collect.current_day({})["2016"]["state"] == "not running"


def test_model_progress_counts_hours_from_noon_of_the_run_day():
    log = "   7200 2016-07-19 08:00:00.00  7.6E-03  2.0E+04\n"
    got = collect.model_progress("/scratch/x/f20160718", log)
    assert got == {"day": "2016-07-18", "done": 20.0, "total": 24}


def test_model_log_is_the_first_host_of_the_latest_attempt(tmp_path):
    output = str(tmp_path / "log_run_42.out")
    assert collect.model_log(str(tmp_path), output) == output  # older job script
    (tmp_path / "hostfile.42").write_text("node7\nnode8\n")
    for attempt in (0, 1):
        (tmp_path / f"model_logs_42_{attempt}").mkdir()
    assert collect.model_log(str(tmp_path), output) == str(tmp_path / "model_logs_42_1" / "node7.out")


def test_slurm_durations_are_read_in_seconds():
    assert collect.seconds("26:43") == 1603
    assert collect.seconds("2-01:31:08") == 178268
