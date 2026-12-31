from dashboard.generate import _handover_alert


def _live(left: int, queue: dict) -> dict:
    return {"stages": {"2016": {"model": "P" * (366 - left) + "N" * left}}, "days_last_24h": 40, "queue": queue}


def test_warns_only_in_the_last_24_hours_without_a_successor():
    assert _handover_alert(_live(41, {"y2016": {}})) == ""
    assert "about 24 hours" in _handover_alert(_live(40, {"y2016": {}, "y2016pre-year": {}}))
    assert "fully simulated" in _handover_alert(_live(0, {}))
    assert _handover_alert(_live(10, {"y2017_2026": {"pending": 1}})) == ""
    assert "hours" in _handover_alert(_live(10, {"y2017pre": {}}))
    assert _handover_alert({}) == ""
