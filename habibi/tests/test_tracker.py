"""Paper tracker (VOO/SPMO mix vs VOO) on synthetic prices."""
import datetime as dt

import numpy as np
import pandas as pd

from habibi import tracker
from habibi.dashboard import _tracker_card


def feats_for(drift_voo, drift_spmo, start="2026-06-01", days=400):
    idx = pd.bdate_range(start, periods=days)
    out = {}
    for t, dr in (("VOO", drift_voo), ("SPMO", drift_spmo)):
        out[t] = pd.DataFrame({"Close": 100 * np.exp(np.arange(days) * dr)}, index=idx)
    return out, idx


CFG = {"tracker": {"start": "2026-07-01", "mix": {"VOO": 70, "SPMO": 30}, "bench": "VOO",
                   "stop_gap_pct": 5, "review_after_months": 12}}


def test_waiting_before_start():
    f, _ = feats_for(0.0005, 0.0005)
    t = tracker.track(f, CFG, dt.date(2026, 6, 15))
    assert t["status"] == "waiting" and "starts 2026-07-01" in t["message"]
    assert "Paper test" in _tracker_card(t)


def test_equal_prices_give_zero_gap():
    f, idx = feats_for(0.0005, 0.0005)
    t = tracker.track(f, CFG, idx[150].date())
    assert t["status"] == "tracking"
    assert abs(t["gap_pts"]) < 0.01
    assert t["mix_return_pct"] > 0


def test_stop_rule_after_review_date():
    f, idx = feats_for(0.001, -0.001)        # SPMO falls while VOO rises
    t = tracker.track(f, CFG, idx[-1].date())
    assert idx[-1].date() >= dt.date(2027, 7, 1)
    assert t["gap_pts"] < -5 and t["status"] == "stop"
    assert "sell" in _tracker_card(t)


def test_off_and_missing_data():
    f, idx = feats_for(0.0005, 0.0005)
    assert tracker.track(f, {"tracker": {"off": True}}, idx[-1].date()) is None
    assert tracker.track({"VOO": f["VOO"]}, CFG, idx[-1].date()) is None
