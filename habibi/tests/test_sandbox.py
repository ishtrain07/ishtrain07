import datetime as dt

import numpy as np
import pandas as pd

from habibi import sandbox
from habibi.dashboard import _sandbox_tab

CFG = {"sandbox": {"stake_usd": 100, "cost_pct_each_way": 0.5}}


def _px(vals, start="2026-12-21"):
    idx = pd.bdate_range(start, periods=len(vals))
    return pd.DataFrame({"Close": vals}, index=idx)


def _pick(**kw):
    base = {"id": "C01", "book": "claude", "added": "2026-12-22", "ticker": "AAA", "name": "A", "sector": "x",
            "why": "w", "catch": "c", "source": "s", "review_by": "2027-03-22", "dropped_on": "", "drop_reason": ""}
    return {**base, **kw}


def test_entry_is_close_on_add_day_and_costs_apply():
    prices = {"AAA": _px([90, 100, 110, 120]), "SPY": _px([100, 100, 105, 110])}
    row = sandbox.score_picks([_pick()], prices, dt.date(2026, 12, 24), CFG)[0]
    assert row["entry"] == 100 and row["entry_date"] == "2026-12-22"
    assert row["gross_pct"] == 20.0
    assert abs(row["net_pct"] - ((120 * 0.995) / (100 * 1.005) - 1) * 100) < 0.01
    assert row["bench_pct"] == 10.0 and row["vs_bench_pts"] < 10


def test_dropped_pick_is_frozen_and_kept():
    prices = {"AAA": _px([100, 100, 80, 200]), "SPY": _px([100] * 4)}
    p = _pick(dropped_on="2026-12-23", drop_reason="thesis broke")
    row = sandbox.score_picks([p], prices, dt.date(2026, 12, 24), CFG)[0]
    assert row["status"] == "dropped" and row["last"] == 80


def test_future_pick_waits():
    prices = {"AAA": _px([100, 101]), "SPY": _px([100, 101])}
    row = sandbox.score_picks([_pick(added="2027-01-05")], prices, dt.date(2026, 12, 22), CFG)[0]
    assert row["status"] == "waiting" and "entry" not in row


def test_curve_matches_pick_scores():
    prices = {"AAA": _px([100, 100, 110, 120]), "BBB": _px([50, 50, 45, 40]), "SPY": _px([100, 100, 102, 104])}
    picks = [_pick(), _pick(id="C02", ticker="BBB")]
    rows = sandbox.score_picks(picks, prices, dt.date(2026, 12, 24), CFG)
    cv = sandbox.curve(rows, prices, CFG)
    avg = sum(r["net_pct"] for r in rows) / 2
    assert abs(cv["pct"] - avg) < 0.01 and cv["worst_drop_pct"] <= 0


def test_verdict_needs_time_edge_and_allowance():
    cv = {"start": "2027-01-04", "pct": 20, "bench_pct": 10, "worst_drop_pct": -10, "bench_worst_drop_pct": -8}
    assert sandbox.verdict(cv, {"n": 0}, 3, dt.date(2027, 3, 1), {})[0] == "too early"
    assert sandbox.verdict(cv, {"n": 0}, 3, dt.date(2027, 8, 1), {})[0] == "winner"
    assert sandbox.verdict({**cv, "pct": 14}, {"n": 0}, 3, dt.date(2027, 8, 1), {})[0] == "not yet"   # needs +5 with 3 books
    assert sandbox.verdict(cv, {"n": 2, "avg_vs_bench_pts": 12}, 3, dt.date(2027, 8, 1), {})[0] == "not yet"


def test_real_buys_scored_against_spy():
    trades = pd.DataFrame([{"date": dt.date(2026, 12, 22), "ticker": "AAA", "side": "BUY", "shares": 2.0,
                            "price": 100.0, "fees": 0.0, "note": ""}])
    prices = {"AAA": _px([100, 100, 110, 120]), "SPY": _px([100, 100, 105, 110])}
    row = sandbox.score_real(trades, prices, dt.date(2026, 12, 24), CFG)[0]
    assert row["net_pct"] == 20.0 and row["bench_pct"] == 10.0 and row["pnl_usd"] == 40.0


def test_pick_log_is_valid():
    picks = sandbox.load_picks()
    assert picks, "sandbox_picks.csv should not be empty"
    assert sandbox.validate(picks) == []
    assert {p["book"] for p in picks} <= set(sandbox.BOOKS)


def test_validate_catches_problems():
    bad = [_pick(), _pick(), _pick(id="C03", added="2099-01-01"), _pick(id="C04", catch=""),
           _pick(id="C05", dropped_on="2027-01-01")]
    probs = " | ".join(sandbox.validate(bad, today=dt.date(2026, 12, 24)))
    for needle in ("duplicate id", "future", "missing catch", "go together"):
        assert needle in probs


def test_tab_renders():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2026-12-01", "2027-02-26")
    prices = {t: pd.DataFrame({"Close": 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx))))}, index=idx)
              for t in ("AAA", "BBB", "SPY")}
    import habibi.sandbox as sb
    orig = sb.load_picks
    sb.load_picks = lambda path=None: [_pick(), _pick(id="Q01", book="quality-dip-rule", ticker="BBB")]
    try:
        out = sb.build(prices, None, CFG, dt.date(2027, 2, 26))
    finally:
        sb.load_picks = orig
    html = _sandbox_tab(out)
    assert "Scoreboard" in html and "rule for a winner" in html and "<svg" in html
    assert _sandbox_tab(None).startswith('<div class="card mute"')


def test_plan_live_refreshes_shortlist():
    from habibi.run import _plan_live, _plan_tickers
    idx = pd.bdate_range("2026-01-01", periods=60)
    feats = {t: pd.DataFrame({"Close": [100.0] * 59 + [90.0], "High": [100.0] * 60}, index=idx) for t in _plan_tickers()}
    live = _plan_live(feats)
    assert live and all(v["off_high_pct"] == -10.0 and v["price"] == 90.0 for v in live.values())
