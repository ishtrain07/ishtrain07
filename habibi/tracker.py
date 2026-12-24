"""Paper tracker: a simple index mix (default VOO 70% / SPMO 30%) followed next to VOO alone.

No money and no orders: it only records how the mix would have done since cfg["tracker"]["start"],
rebalanced to its target weights at the first trading day of each quarter, so a decision to move
real money can rest on live results instead of a backtest.

The stop rule is set in advance: after review_after_months, if the mix trails VOO by more than
stop_gap_pct percentage points, the tracker says to drop the idea. Before then it only reports.
"""
import datetime as dt

import pandas as pd

DEFAULT = {"name": "VOO 70% / SPMO 30%", "start": "2027-01-04", "mix": {"VOO": 70, "SPMO": 30},
           "bench": "VOO", "stop_gap_pct": 5, "review_after_months": 12}


def settings(cfg):
    return {**DEFAULT, **(cfg.get("tracker") or {})}


def tickers(cfg):
    t = settings(cfg)
    return sorted(set(t["mix"]) | {t["bench"]})


def _curve(closes, weights):
    """Value of 1.0 invested in the mix on the first date, rebalanced every new quarter."""
    rets = closes.pct_change().fillna(0)
    w = pd.Series(weights, dtype=float)
    w = w / w.sum()
    hold, out, last_q = w.copy(), [], None
    for d, r in rets.iterrows():
        hold = hold * (1 + r[hold.index])
        q = (d.year, (d.month - 1) // 3)
        if last_q is not None and q != last_q:
            hold = w * float(hold.sum())
        last_q = q
        out.append(float(hold.sum()))
    return pd.Series(out, index=closes.index)


def track(feats, cfg, today, live=None):
    """Dict for the dashboard, or None if the tracker is switched off or prices are missing."""
    t = settings(cfg)
    if t.get("off"):
        return None
    start = dt.date.fromisoformat(t["start"])
    base = {"name": t["name"], "start": t["start"], "bench": t["bench"], "mix": t["mix"],
            "stop_gap_pct": t["stop_gap_pct"], "review_after_months": t["review_after_months"]}
    review = (pd.Timestamp(start) + pd.DateOffset(months=t["review_after_months"])).date()
    base["review_date"] = review.isoformat()
    if today < start:
        return {**base, "status": "waiting",
                "message": f"Paper tracking starts {t['start']}. No money is involved."}
    names = tickers(cfg)
    if any(n not in feats for n in names):
        return None
    closes = pd.DataFrame({n: feats[n].Close for n in names}).dropna()
    if live:
        last = closes.index[-1]
        if last.date() < today and all(n in live for n in names):
            closes.loc[pd.Timestamp(today)] = [float(live[n]) for n in names]
        elif last.date() == today:
            for n in names:
                if n in live:
                    closes.loc[last, n] = float(live[n])
    before = closes[closes.index.date < start]
    if before.empty:
        return None                       # not enough history to anchor the start
    closes = closes.loc[before.index[-1]:]
    mix = _curve(closes, t["mix"])
    bench = closes[t["bench"]] / closes[t["bench"]].iloc[0]
    mix_pct = round((float(mix.iloc[-1]) - 1) * 100, 2)
    bench_pct = round((float(bench.iloc[-1]) - 1) * 100, 2)
    gap = round(mix_pct - bench_pct, 2)
    if today >= review:
        if gap < -t["stop_gap_pct"]:
            status, msg = "stop", (f"Stop: after {t['review_after_months']} months the mix trails {t['bench']} by "
                                   f"{-gap:.1f} points (limit {t['stop_gap_pct']}). Drop the idea.")
        else:
            status, msg = "review", (f"{t['review_after_months']}-month review due: the mix is {gap:+.1f} points vs "
                                     f"{t['bench']}. A year is mostly noise, so this checks the setup, not the edge.")
    else:
        status, msg = "tracking", (f"Tracking since {t['start']}. The stop rule is checked on {review.isoformat()}: "
                                   f"drop the idea if the mix trails {t['bench']} by more than {t['stop_gap_pct']} points.")
    weekly = mix.resample("W-FRI").last().dropna()
    return {**base, "status": status, "message": msg, "mix_return_pct": mix_pct, "bench_return_pct": bench_pct,
            "gap_pts": gap, "as_of": str(closes.index[-1].date()),
            "series": [{"date": str(d.date()), "mix": round((float(v) - 1) * 100, 2),
                        "bench": round((float(bench.loc[:d].iloc[-1]) - 1) * 100, 2)} for d, v in weekly.items()]}
