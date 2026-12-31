"""Catalog-centric dashboard and lifecycle tests."""

from __future__ import annotations

import copy
import importlib.util
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.catalog import (  # noqa: E402
    build_catalog_view,
    derive_lifecycle,
    group_todos,
    tasks_for_dataset,
)
from lib.coverage import build_year_day_coverage  # noqa: E402
from lib.tracking import TrackingStore, compute_progress, validate_store  # noqa: E402


def _load_generate():
    path = ROOT / "dashboard" / "generate.py"
    spec = importlib.util.spec_from_file_location("dash_generate_catalog", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_dataset_counts_by_origin_and_product() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    s = catalog["summary"]
    # Primary catalog = ocean2d/3d + wrf2d/3d (CLS + internal 2015)
    assert s["catalogued_datasets"] == 8
    assert len(catalog["datasets"]) == 8
    assert set(s["by_product"]) == {"ocean2d", "ocean3d", "wrf2d", "wrf3d"}
    assert s["by_product"]["ocean2d"] == 2
    assert s["by_product"]["ocean3d"] == 2
    assert s["by_product"]["wrf2d"] == 2
    assert s["by_product"]["wrf3d"] == 2
    assert s["by_origin"]["cls_brazil"] == 4
    assert s["by_origin"]["internal"] == 4
    assert s["other_dataset_count"] == 4  # run_dirs, roms_rst, forcing, sample
    assert "dataset_cls_post_ocean2d_with_tm01" not in {d["id"] for d in store.datasets}


def test_missing_metadata_and_unknown_creation_dates() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    assert catalog["summary"]["created_evidenced"] == 0
    for row in catalog["datasets"]:
        assert row["created_at"] == "UNKNOWN"
        assert row["owner"] == "UNKNOWN"
        # Catalog registration date recorded for current records
        assert row["catalogued_at"] != "UNKNOWN" or row["id"].startswith("dataset_")


def test_lifecycle_derivation_incomplete_and_catalogued() -> None:
    # Free-text notes must not flip lifecycle; use explicit field.
    noted = {
        "integrity_status": "NOT_VERIFIED",
        "validation_status": "UNKNOWN",
        "notes": "incomplete relative to claimed span",
        "created_at": None,
    }
    assert derive_lifecycle(noted) == "CATALOGUED"
    noted["lifecycle_status"] = "INCOMPLETE"
    assert derive_lifecycle(noted) == "INCOMPLETE"

    plain = {
        "integrity_status": "NOT_VERIFIED",
        "validation_status": "UNKNOWN",
        "notes": "ok",
        "created_at": None,
    }
    assert derive_lifecycle(plain) == "CATALOGUED"

    verified = {
        "integrity_status": "VERIFIED",
        "validation_status": "UNKNOWN",
        "notes": "",
        "created_at": "2020-01-01",
        "created_at_provenance": "manifest",
    }
    assert derive_lifecycle(verified) == "VERIFIED"

    accepted = {
        "integrity_status": "VERIFIED",
        "validation_status": "ACCEPTED",
        "notes": "",
        "created_at": "2020-01-01",
    }
    assert derive_lifecycle(accepted) == "ACCEPTED"

    explicit = copy.deepcopy(plain)
    explicit["lifecycle_status"] = "BLOCKED"
    assert derive_lifecycle(explicit) == "BLOCKED"


def test_lifecycle_not_auto_advanced_without_evidence() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    assert catalog["summary"]["verified_datasets"] == 0
    assert catalog["summary"]["accepted_datasets"] == 4
    # Directory presence alone must not mark VERIFIED/ACCEPTED
    # Only the approved historical datasets are ACCEPTED; nothing internal is.
    assert all(
        r["lifecycle"] not in {"VERIFIED", "ACCEPTED"}
        for r in catalog["datasets"]
        if r["origin"] == "internal"
    )


def test_timeline_ordering_known_before_unknown() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    row = next(r for r in catalog["datasets"] if r["id"] == "dataset_cls_post_ocean2d")
    timeline = row["timeline"]
    assert timeline
    known = [e for e in timeline if e["when"] != "UNKNOWN"]
    unknown = [e for e in timeline if e["when"] == "UNKNOWN"]
    # Known timestamps are sorted ascending
    known_keys = [e["when"] for e in known]
    assert known_keys == sorted(known_keys)
    # Unknowns appear after knowns in our builder
    if known and unknown:
        first_unknown_idx = timeline.index(unknown[0])
        last_known_idx = timeline.index(known[-1])
        assert first_unknown_idx > last_known_idx


def test_todo_counts_grouping_and_dataset_links() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    assert catalog["summary"]["outstanding_todos"] == 1
    groups = catalog["todo_groups"]
    assert groups["not_started"] == []  # roster task cancelled
    assert len(groups["completed_recently"]) == 2

    linked = tasks_for_dataset(store, "dataset_cls_post_ocean2d")
    assert any(t["id"] == "task_historical_inventory_acceptance" for t in linked)
    ocean2d = next(r for r in catalog["datasets"] if r["id"] == "dataset_cls_post_ocean2d")
    assert ocean2d["todo_count"] == 0  # linked task is completed


def test_historical_internal_separation_in_matrix() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    hist_years = {r["year"] for r in catalog["historical_matrix"]}
    rem_years = {r["year"] for r in catalog["remaining_matrix"]}
    assert hist_years & rem_years == set()
    assert 1995 in hist_years
    assert 2015 in rem_years
    # 2015 internal products are catalogued but year coverage is incomplete
    row_2015 = next(r for r in catalog["remaining_matrix"] if r["year"] == 2015)
    for product in catalog["summary"]["matrix_products"]:
        assert row_2015["cells"][product] in {
            "EXPECTED",
            "MISSING",
            "UNKNOWN",
            "INCOMPLETE",
            "CATALOGUED",
        }
        assert row_2015["cells"][product] not in {"VERIFIED", "ACCEPTED"}
    row_2016 = next(r for r in catalog["remaining_matrix"] if r["year"] == 2016)
    for product in catalog["summary"]["matrix_products"]:
        assert row_2016["cells"][product] in {"EXPECTED", "MISSING", "UNKNOWN"}


def test_year_product_matrix_ocean2d_split_folders() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    row_1996 = next(r for r in catalog["historical_matrix"] if r["year"] == 1996)
    row_2005 = next(r for r in catalog["historical_matrix"] if r["year"] == 2005)
    # Unified ocean2d covers legacy + tm01 trees through 2015-01-31
    assert row_1996["cells"]["ocean2d"] == "ACCEPTED"
    assert row_2005["cells"]["ocean2d"] == "ACCEPTED"
    assert row_2005["cells"]["ocean3d"] in {"ACCEPTED", "CATALOGUED", "INCOMPLETE", "NOT_VERIFIED"}
    ids = {d["id"] for d in store.datasets}
    assert "dataset_cls_post_ocean2d" in ids
    assert "dataset_cls_post_ocean2d_with_tm01" not in ids


def test_dashboard_header_omits_scope_and_acceptance_banner() -> None:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    assert progress["scope_confirmed"]
    mod = _load_generate()
    catalog = build_catalog_view(store)
    html = "".join(mod.render(store, progress, catalog).values())
    assert "Hindcast scope:" not in html
    assert "Overall acceptance:" not in html
    assert "overall % suppressed" not in html
    # Must not show a fabricated overall completion percentage in the header
    assert "Overall acceptance: <strong>" not in html


def test_dashboard_empty_records() -> None:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    empty = copy.deepcopy(store)
    empty.periods, empty.tasks = [], []
    html = "".join(_load_generate().render(empty, progress).values())
    assert "Nothing is recorded as running." in html
    assert 'class="year"' not in html


def test_dashboard_generation_determinism_excluding_timestamp(
    tmp_path: Path,
) -> None:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    # Freeze generated_at for comparison
    progress = copy.deepcopy(progress)
    progress["generated_at"] = "2026-11-23T00:00:00+00:00"
    mod = _load_generate()
    catalog = build_catalog_view(store)
    a = mod.render(store, progress, catalog)
    b = mod.render(store, progress, catalog)
    assert a == b


def test_no_false_completion_from_sparse_outputs() -> None:
    store = TrackingStore.load(ROOT)
    catalog = build_catalog_view(store)
    # Sample is tracked as other (not a primary ocean/WRF product)
    sample = next(
        r
        for r in catalog["other_datasets"]
        if r["id"] == "dataset_internal_post_sample_20150113"
    )
    assert sample["lifecycle"] != "ACCEPTED"
    assert sample["lifecycle"] != "VERIFIED"
    assert all(
        r["product"] in {"ocean2d", "ocean3d", "wrf2d", "wrf3d"} for r in catalog["datasets"]
    )
    # Matrix cells for remaining years stay EXPECTED (not verified from sample)
    for row in catalog["remaining_matrix"]:
        for st in row["cells"].values():
            assert st not in {"VERIFIED", "ACCEPTED", "CREATED"}


def test_schema_accepts_new_optional_fields() -> None:
    store = TrackingStore.load(ROOT)
    issues = validate_store(store, ROOT)
    errors = [i.message for i in issues if i.level == "error"]
    assert errors == []


def test_day_coverage_2015_cls_january_and_sparse_internal() -> None:
    cov = build_year_day_coverage(ROOT, 2015)
    assert cov["has_presence_file"] is True
    assert cov["year"] == 2015
    cls_o3 = cov["streams"]["cls_brazil"]["products"]["ocean3d"]
    assert cls_o3["present_count"] == 31
    assert cls_o3["out_count"] == 365 - 31
    jan1 = next(d for d in cls_o3["days"] if d["date"] == "20150101")
    feb1 = next(d for d in cls_o3["days"] if d["date"] == "20150201")
    assert jan1["state"] == "PRESENT"
    assert feb1["state"] == "OUT_OF_SPAN"
    # ocean2d folds on-disk ocean2d_with_tm01 into the single catalog product
    assert set(cov["products"]) == {"ocean2d", "ocean3d", "wrf2d", "wrf3d"}
    assert set(cov["streams"]["cls_brazil"]["products"]) == {
        "ocean2d",
        "ocean3d",
        "wrf2d",
        "wrf3d",
    }
    cls_o2 = cov["streams"]["cls_brazil"]["products"]["ocean2d"]
    assert cls_o2["present_count"] == 31
    internal = cov["streams"]["internal"]["products"]["wrf2d"]
    assert internal["present_count"] == 342
    assert internal["missing_count"] == 23
    sample = next(d for d in internal["days"] if d["date"] == "20150113")
    assert sample["state"] == "PRESENT"
    jan20 = next(d for d in internal["days"] if d["date"] == "20150120")
    assert jan20["state"] == "MISSING"
    dec31 = next(d for d in internal["days"] if d["date"] == "20151231")
    assert dec31["state"] == "PRESENT"
    # Must not treat incomplete January as full-year present
    assert cov["streams"]["internal"]["all_required"]["present_count"] == 342
    assert cov["streams"]["internal"]["all_required"]["present_count"] < 365


def test_dashboard_links_identity_report() -> None:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    mod = _load_generate()
    html = mod.render(store, progress)["technical.html"]
    assert 'href="reports/ft2-cls-20150101-identity.html"' in html

    meta = next(
        r for r in mod._report_records() if r["slug"] == "ft2-cls-20150101-identity"
    )
    report = mod.render_report(meta)
    assert '<base href="../">' in report
    assert "not identical" in report
    assert "7.127007" in report
    assert "ft2_cls_20150101_timeseries.png" in report
    assert "ft2_cls_20150101_spatial.png" in report
    assert 'alt="Hourly domain mean' in report
    assert "/home/" not in report and "/scratch/" not in report


def test_dashboard_year_rows() -> None:
    store = TrackingStore.load(ROOT)
    progress = compute_progress(store)
    html = _load_generate().render(store, progress)["technical.html"]

    def row(year: int) -> str:
        return html.split(f'id="year-{year}"', 1)[1].split('class="year"', 1)[0]

    assert html.count('class="year"') == 32
    assert "Accepted" in row(1995) and "365/365" in row(1995)
    assert "Files present" in row(2015) and "365/365" in row(2015)
    assert "historical (cawohdcst) output" in row(2015)
    assert "Not started" in row(2017)
    for product in ("ocean2d", "ocean3d", "wrf2d", "wrf3d"):
        assert product in row(2015)
    # Files on disk alone must never read as verified or accepted.
    for year in range(2015, 2027):
        assert ">Verified<" not in row(year) and ">Accepted<" not in row(year)


def test_progress_page_is_for_everyone_and_technical_has_the_detail() -> None:
    store = TrackingStore.load(ROOT)
    pages = _load_generate().render(store, compute_progress(store))
    simple, technical = pages["index.html"], pages["technical.html"]
    assert '<section id="map"' in simple
    assert "Open issues" not in simple and "ERA5" not in simple  # issues belong on Status
    # One row per hindcast year, each leading to its own detail on the Status page.
    for year in range(2015, 2027):
        assert f'href="technical.html#year-{year}"' in simple
        assert f'id="year-{year}"' in technical
    assert "\u2014" not in simple
    for word in ("Slurm", "ocean2d", "<pre", "GLORYS"):
        assert word not in simple
    for section in ("running", "years", "open", "troubleshooting", "reports"):
        assert f'<section id="{section}"' in technical
        assert f'href="#{section}"' in technical
    assert 'id="task_2016_hindcast_pipeline"' in technical
    assert 'id="task_confirm_scope"' not in technical  # completed
    for page in pages.values():
        assert 'href="index.html"' in page and 'href="technical.html"' in page
        assert page.count("aria-current=page") == 1
        assert 'id="theme"' in page
        assert '<a class="brand" href="index.html"><img class="logo" alt="BMKG"' in page
        assert page.count("<h1") == 1 and page.count("<main") == 1
        assert len(page.encode("utf-8")) < 120_000  # the job list grows with the queue


def test_day_mark_sits_on_the_running_day() -> None:
    mod = _load_generate()
    mark = mod._day_mark(2016, 366, {"day": "2016-06-04", "state": "model running"})
    assert "left:42.49%" in mark and "simulating 4 Jun" in mark  # day 156 of 366
    assert "stopped at 31 Dec" in mod._day_mark(2016, 366, {"day": "2016-12-31", "state": "not running"})


def test_pages_without_live_data_say_so(monkeypatch) -> None:
    mod = _load_generate()
    monkeypatch.setattr(mod, "_live_status", dict)
    store = TrackingStore.load(ROOT)
    pages = mod.render(store, compute_progress(store))
    assert "No automatic counts yet." in pages["technical.html"]
    assert 'href="#queue"' not in pages["technical.html"]
    assert "not started" in pages["index.html"]


def test_schedule_and_input_share() -> None:
    mod = _load_generate()
    metadata = {"target": {"finish_by": "2027-03-31"}, "pace": {"days_per_day": 42, "measured": "2026-12-30"}}
    plan = mod._schedule(metadata, 3864)
    assert (str(plan["eta"]), plan["late"], plan["need"]) == ("2027-04-01", 1, 43)
    assert "1 day after the target" in mod._forecast(519, 4383, plan)
    assert mod._forecast(4383, 4383, {}) == "<h1>All 4,383 days are simulated</h1>"
    assert mod._input_share({"days": 365, "a": 365, "b": 364}) == 99
    assert mod._input_share({"days": 365, "a": 365, "b": 365}) == 100


def test_multi_year_day_coverage_from_inventory() -> None:
    cov = build_year_day_coverage(ROOT, 2005)
    assert cov["year"] == 2005
    # Synthesized from inventory when no day_presence_2005.json
    assert cov["has_presence_file"] is False
    assert cov["synthesized"] is True
    cls_o3 = cov["streams"]["cls_brazil"]["products"]["ocean3d"]
    assert cls_o3["present_count"] == 365
    assert cls_o3["missing_count"] == 0
    # ocean2d merges with_tm01 inventory folder for 2005
    assert "ocean2d_with_tm01" not in cov["streams"]["cls_brazil"]["products"]
    cls_o2 = cov["streams"]["cls_brazil"]["products"]["ocean2d"]
    assert cls_o2["present_count"] == 365


def test_group_todos_empty_due_does_not_invent_overdue() -> None:
    tasks = [
        {
            "id": "task_x",
            "status": "READY",
            "due_date": None,
            "title": "t",
            "priority": "HIGH",
            "owner": "member_01",
        }
    ]
    groups = group_todos(tasks)
    assert groups["overdue"] == []
    assert groups["due_soon"] == []
    assert len(groups["not_started"]) == 1
