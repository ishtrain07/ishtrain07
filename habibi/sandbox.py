"""Paper-trade sandbox: Claude's own stock ideas, tracked with pretend money next to the real buys.

Rules that keep the scoreboard honest (tests check the first three):
  * habibi/sandbox_picks.csv is append-only. A pick is never edited after it is added, except to
    fill in dropped_on / drop_reason. Losers and dropped picks stay in the record.
  * The entry price is not typed in. It is the close on the day the pick was added (picks are added
    before the market opens), read from the same price data as everything else. No backdating:
    `added` must be the date the row was committed.
  * Every pick carries a dated reason and a review date. A pick past its review date is flagged
    until it is either kept with a fresh, dated reason (a new row) or dropped.
  * Costs: each paper pick pays cost_pct_each_way on the way in and out. The S&P 500 comparison
    (SPY over the exact same dates) pays nothing, so a pick has to beat the index after costs.
  * The real buys in trades.csv are scored the same way (fill price vs SPY from the fill date), so
    "Claude's picks vs your actual buys" compares like with like.

Nothing here places orders or touches trades.csv.
"""
import csv
import datetime as dt
from pathlib import Path

import pandas as pd

PATH = Path(__file__).with_name("sandbox_picks.csv")
FIELDS = ["id", "book", "added", "ticker", "name", "sector", "why", "catch", "source", "review_by",
          "dropped_on", "drop_reason"]
DEFAULT = {"stake_usd": 250, "cost_pct_each_way": 0.5, "bench": "SPY", "max_open": 10,
           # The rule for calling a book a winner, fixed before any result is in.
           "win": {"min_months": 6, "min_edge_pts": 3, "per_extra_book_pts": 1, "max_extra_drop_pts": 5}}
BOOKS = {
    "claude": "Claude's picks: judgment calls, checked by hand (price, 52-week high, earnings, news, overlap)",
    "quality-dip-rule": "Quality-dip rule: profitable, growing companies at least 20% below their high, picked mechanically",
    "engine-top10": "Engine top 10: the Habibi engine's own momentum ranking, frozen on the add date",
    "small-growth-rule": "Under-the-radar growth rule: smaller companies ($1-15B) with sales growing 20%+ a year, picked mechanically",
    "earnings-surprise-rule": "Earnings-surprise rule: companies that just beat estimates by 10%+ and kept rising, picked mechanically",
}


def settings(cfg):
    return {**DEFAULT, **(cfg.get("sandbox") or {})}


def load_picks(path=PATH):
    if not Path(path).exists():
        return []
    with open(path, newline="") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def tickers(path=PATH, cfg=None):
    b = settings(cfg or {})["bench"]
    return sorted({p["ticker"] for p in load_picks(path)} | {b})


def _close_on_or_after(series, day):
    s = series[series.index.date >= day]
    return (s.index[0].date(), float(s.iloc[0])) if len(s) else (None, None)


def _close_on_or_before(series, day):
    s = series[series.index.date <= day]
    return (s.index[-1].date(), float(s.iloc[-1])) if len(s) else (None, None)


def _vs_bench(bench, start, end):
    _, b0 = _close_on_or_after(bench, start)
    _, b1 = _close_on_or_before(bench, end)
    return None if b0 is None or b1 is None else (b1 / b0 - 1) * 100


def _closes(prices, t):
    df = prices.get(t)
    return None if df is None or df.empty else df["Close"].dropna()


def score_picks(picks, prices, today, cfg):
    s = settings(cfg)
    bench = _closes(prices, s["bench"])
    cost = s["cost_pct_each_way"] / 100
    rows = []
    for p in picks:
        added = dt.date.fromisoformat(p["added"])
        row = {**p, "status": "dropped" if p.get("dropped_on") else "open"}
        c = _closes(prices, p["ticker"])
        if c is None or bench is None:
            rows.append({**row, "status": "no data"})
            continue
        entry_day, entry = _close_on_or_after(c, added)
        if entry is None:
            rows.append({**row, "status": "waiting", "note": "entry is the close on the day it was added"})
            continue
        end = dt.date.fromisoformat(p["dropped_on"]) if p.get("dropped_on") else today
        last_day, last = _close_on_or_before(c, end)
        gross = (last / entry - 1) * 100
        net = ((last * (1 - cost)) / (entry * (1 + cost)) - 1) * 100
        b = _vs_bench(bench, entry_day, last_day)
        review = dt.date.fromisoformat(p["review_by"]) if p.get("review_by") else None
        rows.append({**row, "entry_date": entry_day.isoformat(), "entry": round(entry, 2), "last_date": last_day.isoformat(),
                     "last": round(last, 2), "gross_pct": round(gross, 2), "net_pct": round(net, 2),
                     "bench_pct": None if b is None else round(b, 2),
                     "vs_bench_pts": None if b is None else round(net - b, 2),
                     "pnl_usd": round(s["stake_usd"] * net / 100, 2),
                     "review_due": bool(review and row["status"] == "open" and today >= review)})
    return rows


def score_real(trades, prices, today, cfg):
    """Each real BUY in trades.csv: fill price to the latest close (or to the sell), vs SPY over the same dates.
    Fees in the log are counted; no extra cost is added because the fills are real."""
    s = settings(cfg)
    bench = _closes(prices, s["bench"])
    if trades is None or len(trades) == 0 or bench is None:
        return []
    sells = trades[trades.side == "SELL"].groupby("ticker").agg(shares=("shares", "sum"), date=("date", "max"),
                                                                 price=("price", "last"))
    rows = []
    for _, t in trades[trades.side == "BUY"].iterrows():
        c = _closes(prices, t.ticker)
        if c is None:   # keep it visible rather than silently leaving it out of the comparison
            rows.append({"date": t.date.isoformat(), "ticker": t.ticker, "status": "no price data", "entry": round(float(t.price), 2),
                         "last": None, "invested_usd": round(float(t.shares) * float(t.price), 2), "net_pct": None,
                         "bench_pct": None, "vs_bench_pts": None, "pnl_usd": None})
            continue
        sold = t.ticker in sells.index and sells.loc[t.ticker, "shares"] >= trades[(trades.side == "BUY") & (trades.ticker == t.ticker)].shares.sum() - 1e-9
        if sold:
            end, last = sells.loc[t.ticker, "date"], float(sells.loc[t.ticker, "price"])
        else:
            end, last = _close_on_or_before(c, today)
            if last is None:
                continue
        cost_in = float(t.shares) * float(t.price) + float(t.fees or 0)
        net = (float(t.shares) * last / cost_in - 1) * 100
        b = _vs_bench(bench, t.date, end)
        rows.append({"date": t.date.isoformat(), "ticker": t.ticker, "status": "sold" if sold else "held",
                     "entry": round(float(t.price), 2), "last": round(last, 2), "invested_usd": round(cost_in, 2),
                     "net_pct": round(net, 2), "bench_pct": None if b is None else round(b, 2),
                     "vs_bench_pts": None if b is None else round(net - b, 2),
                     "pnl_usd": round(float(t.shares) * last - cost_in, 2)})
    return rows


def _summary(rows, stake_key=None):
    live = [r for r in rows if r.get("net_pct") is not None and r.get("vs_bench_pts") is not None]
    if not live:
        return {"n": 0}
    invested = sum(r["invested_usd"] if stake_key else 1 for r in live)
    w = [(r["invested_usd"] if stake_key else 1) / invested for r in live]
    return {"n": len(live),
            "avg_pct": round(sum(x * r["net_pct"] for x, r in zip(w, live)), 2),
            "avg_bench_pct": round(sum(x * r["bench_pct"] for x, r in zip(w, live)), 2),
            "avg_vs_bench_pts": round(sum(x * r["vs_bench_pts"] for x, r in zip(w, live)), 2),
            "beat_bench": sum(r["vs_bench_pts"] > 0 for r in live),
            "pnl_usd": round(sum(r["pnl_usd"] for r in live), 2)}


def curve(rows, prices, cfg):
    """Daily value of a book as % gain on the money put in so far: each pick gets the same stake from its
    entry close, is valued after the cost in and out, and is frozen at its drop. Also SPY on the same money."""
    s = settings(cfg)
    cost = s["cost_pct_each_way"] / 100
    bench = _closes(prices, s["bench"])
    live = [r for r in rows if r.get("entry_date")]
    if not live or bench is None:
        return None
    start = min(dt.date.fromisoformat(r["entry_date"]) for r in live)
    idx = bench.index[bench.index.date >= start]
    val = pd.Series(0.0, index=idx)
    ben = pd.Series(0.0, index=idx)
    put = pd.Series(0.0, index=idx)
    for r in live:
        c = _closes(prices, r["ticker"]).reindex(idx).ffill()
        e0 = pd.Timestamp(r["entry_date"])
        e1 = pd.Timestamp(r["last_date"])
        on = (idx >= e0)
        frozen = c.where(idx <= e1).ffill()
        v = s["stake_usd"] * frozen * (1 - cost) / (r["entry"] * (1 + cost))   # valued as if sold, like score_picks
        val += v.where(on, 0.0)
        b = bench.reindex(idx).ffill()
        bv = s["stake_usd"] * b.where(idx <= e1).ffill() / float(b.loc[e0])
        ben += bv.where(on, 0.0)
        put += pd.Series(s["stake_usd"], index=idx).where(on, 0.0)
    pct = (val / put - 1) * 100
    bpct = (ben / put - 1) * 100

    def worst(x):
        w = (1 + x / 100)
        return round(float((w / w.cummax() - 1).min() * 100), 2)
    weekly = pct.resample("W-FRI").last().dropna()
    bweekly = bpct.resample("W-FRI").last()
    return {"start": str(start), "pct": round(float(pct.iloc[-1]), 2), "bench_pct": round(float(bpct.iloc[-1]), 2),
            "worst_drop_pct": worst(pct), "bench_worst_drop_pct": worst(bpct),
            "series": [{"date": str(d.date()), "book": round(float(v), 2), "bench": round(float(bweekly.loc[d]), 2)}
                       for d, v in weekly.items()]}


def verdict(book_curve, real_summary, n_books, today, cfg):
    """Apply the win rule that was fixed in advance. Returns (status, plain-English line)."""
    w = settings(cfg)["win"]
    if not book_curve:
        return "waiting", "No prices yet."
    start = dt.date.fromisoformat(book_curve["start"])
    ready = (pd.Timestamp(start) + pd.DateOffset(months=w["min_months"])).date()
    need = w["min_edge_pts"] + w["per_extra_book_pts"] * max(0, n_books - 1)
    edge = book_curve["pct"] - book_curve["bench_pct"]
    real_edge = real_summary.get("avg_vs_bench_pts") if real_summary.get("n") else None
    drop_ok = book_curve["worst_drop_pct"] >= book_curve["bench_worst_drop_pct"] - w["max_extra_drop_pts"]
    if today < ready:
        return "too early", (f"Too early to judge: the rule is checked from {ready.isoformat()}. "
                             f"So far {edge:+.1f} points vs the S&P 500 after costs.")
    beats_real = real_edge is None or edge > real_edge
    if edge >= need and drop_ok and beats_real:
        return "winner", (f"Passes the rule: {edge:+.1f} points vs the S&P 500 after costs (needed {need:+.0f}), "
                          f"a worst drop within {w['max_extra_drop_pts']} points of the index's, and ahead of the real buys. "
                          "Worth suggesting as a real idea, with normal position sizes.")
    why = [] if edge >= need else [f"edge {edge:+.1f} points, needs {need:+.0f}"]
    if not drop_ok:
        why.append("drops were too deep")
    if not beats_real:
        why.append("behind the real buys")
    return "not yet", "Does not pass: " + "; ".join(why) + "."


def build(prices, trades, cfg, today, path=PATH):
    """Dict for the dashboard: one scored book per strategy, plus the real buys scored the same way."""
    s = settings(cfg)
    picks = score_picks(load_picks(path), prices, today, cfg)
    real = score_real(trades, prices, today, cfg)
    real_summary = _summary(real, stake_key=True)
    names = sorted({p["book"] for p in picks}, key=lambda b: (b != "claude", b))
    books = []
    for b in names:
        rows = [p for p in picks if p["book"] == b]
        cv = curve(rows, prices, cfg)
        status, line = verdict(cv, real_summary, len(names), today, cfg)
        books.append({"book": b, "about": BOOKS.get(b, b), "rows": rows, "summary": _summary(rows), "curve": cv,
                      "verdict": status, "verdict_line": line,
                      "open": sum(r["status"] != "dropped" for r in rows),
                      "review_due": [r["ticker"] for r in rows if r.get("review_due")]})
    as_of = max((p["last_date"] for p in picks if p.get("last_date")), default=None)
    return {"settings": s, "as_of": as_of, "books": books, "real": real, "real_summary": real_summary,
            "started": min((p["added"] for p in picks), default=None)}


def validate(picks, today=None):
    """Problems with the pick log (empty list = fine). Used by the tests."""
    problems, seen, open_now = [], set(), 0
    today = today or dt.date.today()
    for p in picks:
        if p["id"] in seen:
            problems.append(f"duplicate id {p['id']}")
        seen.add(p["id"])
        try:
            added = dt.date.fromisoformat(p["added"])
        except ValueError:
            problems.append(f"{p['id']}: bad added date")
            continue
        if added > today:
            problems.append(f"{p['id']}: added in the future")
        for k in ("book", "ticker", "why", "catch", "source", "review_by"):
            if not p.get(k):
                problems.append(f"{p['id']}: missing {k}")
        if p.get("review_by") and dt.date.fromisoformat(p["review_by"]) <= added:
            problems.append(f"{p['id']}: review date must be after the add date")
        if bool(p.get("dropped_on")) != bool(p.get("drop_reason")):
            problems.append(f"{p['id']}: dropped_on and drop_reason go together")
        if not p.get("dropped_on"):
            open_now += 1
    if open_now > DEFAULT["max_open"] * max(1, len({p.get("book") for p in picks})):
        problems.append(f"{open_now} open picks; the sandbox holds at most {DEFAULT['max_open']}")
    return problems
