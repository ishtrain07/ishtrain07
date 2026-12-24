"""Fair test of the quality-dip idea, using only company financials known on each test date (research only).

The live quality-dip part (growth.value_plan) scores stocks on today's Yahoo figures (revenue growth,
forward P/E), which cannot be tested back in time. Here every figure comes from SEC filings
(data.sec.gov "companyfacts"), and a figure is used only after the date its annual report was filed.

Variants, fixed before the run (monthly decision at the month's last close, filled at the next open,
up to 5 names at 20% each, unused slots stay in cash):

  Q0 Quality dip (close to the live rules): at least 20% below the 52-week high, revenue growth >= 10%,
     profitable, return on assets >= 5%, trailing P/E / growth <= 1.5. Sell if revenue shrinks more than
     5% or the company turns a loss, or at -35% from cost (disaster stop); sell half at +40%.
  Q1 Q0 + "the fall has stopped": also needs the price back above its 50-day average when bought.
  Q2 Quality only (control): the 5 best by return on assets among names passing the quality rules,
     no dip needed. Tells us whether the dip adds anything.
  Q3 Dip only (control): the 5 furthest below their 52-week high among liquid large caps, no quality
     rules. Tells us whether the quality filter adds anything.

Stock list: the same rule-based pool as fair_test.py (150 most-traded large caps on each date).
Prices used for P/E are put back to how they were quoted at the time (later stock splits undone), since
filings report the share count of their own date. Limits: annual reports only (figures can be up to ~15 months old); P/E is trailing, not forward;
the pool is today's companies (survivorship); banks and insurers often lack comparable revenue tags.

  python -m habibi.quality_test        # writes habibi/output/quality_test.json
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from . import data
from .fair_test import MIN_DOLLAR_VOL, MIN_HISTORY, MIN_PRICE, POOL, TOP_LIQUID, YEARS, cagr, yearly
from .growth_research import stats
from .indicators import add_features

OUT = Path(__file__).parent / "output"
# Generic client name: SEC asks automated clients to identify themselves; no personal details are sent.
UA = {"User-Agent": "habibi-research-script/1.0 research@example.org", "Accept-Encoding": "gzip"}
REV_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
            "RevenueFromContractWithCustomerIncludingAssessedTax"]
COSTS = {"0.1%": 0.001, "0.5% (stress)": 0.005}
SLOTS = 5


# ------------------------------------------------------------------ SEC data, point in time
def cik_map():
    r = requests.get("https://www.sec.gov/files/company_tickers.json", headers=UA, timeout=30)
    r.raise_for_status()
    return {v["ticker"].replace(".", "-"): int(v["cik_str"]) for v in r.json().values()}


def _annual(facts, tags, unit="USD"):
    """[(filed, fiscal_year_end, value)] from 10-K full-year figures, first tag with data wins per year."""
    rows = {}
    for tag in tags:
        f = facts.get("us-gaap", {}).get(tag, {}).get("units", {}).get(unit, [])
        for x in f:
            if x.get("form") not in ("10-K", "10-K/A", "20-F", "40-F") or x.get("fp") != "FY":
                continue
            if "start" in x:
                days = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                if not 340 <= days <= 380:
                    continue
            end = pd.Timestamp(x["end"])
            key = end
            if key not in rows or pd.Timestamp(x["filed"]) < rows[key][0]:
                rows[key] = (pd.Timestamp(x["filed"]), end, float(x["val"]))
        if rows:
            break
    return sorted(rows.values())


def _shares(facts):
    f = facts.get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
    return sorted((pd.Timestamp(x["filed"]), pd.Timestamp(x["end"]), float(x["val"])) for x in f)


def fundamentals(tickers):
    """{ticker: {"rev": [...], "ni": [...], "assets": [...], "shares": [...]}} from SEC companyfacts."""
    ciks = cik_map()
    out, missing = {}, []
    for t in tickers:
        c = ciks.get(t)
        if c is None:
            missing.append(t)
            continue
        try:
            r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json", headers=UA, timeout=30)
            r.raise_for_status()
            facts = r.json().get("facts", {})
        except Exception as e:
            print("SEC fetch failed", t, e)
            missing.append(t)
            continue
        out[t] = {"rev": _annual(facts, REV_TAGS), "ni": _annual(facts, ["NetIncomeLoss", "ProfitLoss"]),
                  "assets": _annual(facts, ["Assets"]), "shares": _shares(facts)}
        time.sleep(0.15)  # stay well under SEC's 10 requests/second
    return out, missing


def known_on(series, d):
    """Values whose report was filed on or before d, newest fiscal year last."""
    return [(end, v) for filed, end, v in series if filed <= d]


def metrics_on(f, d, price):
    """Point-in-time metrics for one company on date d, or None if not enough filed data.

    price must be the price as quoted on d (NOT adjusted for later stock splits), because the share
    count comes from filings made at the time. Mixing a split-adjusted price with a pre-split share
    count makes every company that later split look far cheaper than it was (a look-ahead bias).
    """
    rev, ni, assets = known_on(f["rev"], d), known_on(f["ni"], d), known_on(f["assets"], d)
    sh = [v for filed, _, v in f["shares"] if filed <= d]
    if len(rev) < 2 or not ni or not assets or not sh:
        return None
    rev = sorted(rev)
    (e0, r0), (e1, r1) = rev[-2], rev[-1]
    if r0 <= 0 or (e1 - e0).days > 400:
        return None
    g = r1 / r0 - 1
    n = sorted(ni)[-1][1]
    a = sorted(assets)[-1][1]
    mcap = price * sh[-1]
    pe = mcap / n if n > 0 else None
    peg = pe / (g * 100) if (pe and g > 0) else None
    return {"growth": g, "ni": n, "roa": n / a if a > 0 else None, "pe": pe, "peg": peg}


def passes_quality(m):
    return (m is not None and m["growth"] >= 0.10 and m["ni"] > 0 and (m["roa"] or 0) >= 0.05
            and m["peg"] is not None and m["peg"] <= 1.5)


def quality_broken(m):
    return m is not None and (m["growth"] < -0.05 or m["ni"] <= 0)


# ------------------------------------------------------------------ prices as quoted at the time
def split_factors(tickers):
    """{ticker: Series of cumulative split ratio AFTER each date}: quoted price = adjusted price x factor."""
    import yfinance as yf
    out = {}
    for t in tickers:
        try:
            sp = yf.Ticker(t).splits
        except Exception as e:
            print("splits failed", t, e)
            sp = None
        if sp is None or not len(sp):
            out[t] = pd.Series(dtype=float)
            continue
        sp.index = pd.to_datetime(sp.index).tz_localize(None).normalize()
        out[t] = sp[sp > 0].astype(float)
    return out


def quoted_price(adj_close, splits, d):
    """Price as quoted on d: undo the splits that happened after d (dividend adjustment is left in)."""
    later = splits[splits.index > d] if len(splits) else splits
    return float(adj_close) * (float(np.prod(later.values)) if len(later) else 1.0)


# ------------------------------------------------------------------ simulation
def simulate(feats, funds, eligible, dates, variant, cost, splits, trim=None, max_months=None, slots=SLOTS):
    """trim: at each monthly review, cut any holding above this share of the account back to 1/slots.
    max_months: sell a holding after this many monthly reviews, and don't rebuy it for 12 months."""
    held_months, pnl, cooldown = {}, {}, {}
    cash, hold, curve, trades, pending = 1.0, {}, [], [], None
    month_ends = {d for d, nxt in zip(dates[:-1], dates[1:]) if d.month != nxt.month}

    def px(t, d, field="Close"):
        f = feats[t]
        return float(f.loc[d, field]) if d in f.index else float(f.Close.loc[:d].iloc[-1])

    def sell(t, price, why, frac=1.0):
        nonlocal cash
        h = hold[t]
        sh = h["sh"] * frac
        cash += sh * price * (1 - cost)
        h["realized"] += sh * price * (1 - cost) - sh * h["entry"]
        pnl[t] = pnl.get(t, 0.0) + sh * price * (1 - cost) - sh * h["entry"]
        h["sh"] -= sh
        if frac >= 1:
            trades.append({"t": t, "ret": h["realized"] / (h["sh0"] * h["entry"]), "why": why})
            del hold[t]

    for d in dates:
        if pending:
            for t, why in pending["sell"].items():
                if t in hold:
                    sell(t, px(t, d, "Open"), why)
            for t, frac in pending.get("trim", {}).items():
                if t in hold:
                    sell(t, px(t, d, "Open"), "trim", frac)
            eq = cash + sum(h["sh"] * px(t, d, "Open") for t, h in hold.items())
            for t in pending["buy"]:
                if t in hold or len(hold) >= slots:
                    continue
                amt = min(eq / slots, cash)
                if amt < 0.02 * eq:
                    continue
                o = px(t, d, "Open")
                cash -= amt
                hold[t] = {"sh": amt * (1 - cost) / o, "sh0": amt * (1 - cost) / o, "entry": o,
                           "half": False, "realized": 0.0, "d0": d, "m": 0}
            pending = None
        for t in list(hold):            # daily: disaster stop and half profit-take on the close
            h, c = hold[t], px(t, d)
            if variant in ("Q0", "Q1") and c <= h["entry"] * 0.65:
                sell(t, c, "stop")
            elif variant in ("Q0", "Q1") and not h["half"] and c >= h["entry"] * 1.40:
                sell(t, c, "profit", 0.5)
                h["half"] = True
        curve.append((d, cash + sum(h["sh"] * px(t, d) for t, h in hold.items())))
        if d not in month_ends:
            continue
        el = eligible.loc[d]
        cand, sells = [], {}
        for t in [t for t in el.index if el[t] and cooldown.get(t, d) <= d]:
            f = feats[t]
            c = float(f.Close.loc[d])
            hi = float(f.Close.loc[:d].tail(252).max())
            off = c / hi - 1
            m = metrics_on(funds[t], d, quoted_price(c, splits.get(t, pd.Series(dtype=float)), d)) if t in funds else None
            if variant == "Q3":
                if off <= -0.20:
                    cand.append((off, t))
                continue
            if not passes_quality(m):
                continue
            if variant == "Q2":
                cand.append((-m["roa"], t))
            elif off <= -0.20 and (variant == "Q0" or c > float(f.sma50.loc[d])):
                cand.append((off, t))
        for t in hold:                   # monthly: exits
            held_months[t] = held_months.get(t, 0) + 1
            hold[t]["m"] += 1
            if max_months and hold[t]["m"] >= max_months:
                sells[t] = "time limit"
                cooldown[t] = d + pd.Timedelta(days=365)
                continue
            c = px(t, d)
            m = metrics_on(funds[t], d, quoted_price(c, splits.get(t, pd.Series(dtype=float)), d)) if t in funds else None
            if variant in ("Q0", "Q1") and quality_broken(m):
                sells[t] = "quality broke"
            elif variant == "Q2" and not passes_quality(m):
                sells[t] = "no longer passes"
            elif variant == "Q3":
                hi = float(feats[t].Close.loc[:d].tail(252).max())
                if c / hi - 1 > -0.05 or d - hold[t]["d0"] > pd.Timedelta(days=365):
                    sells[t] = "recovered"
        ranked = [t for _, t in sorted(cand)]
        if variant == "Q2":              # quality-only: hold the current top 5
            top = set(ranked[:slots])
            sells.update({t: "rotate" for t in hold if t not in top and t not in sells})
        free = slots - (len(hold) - len(sells))
        trims = {}
        if trim:
            eq_now = cash + sum(h["sh"] * px(t, d) for t, h in hold.items())
            for t, h in hold.items():
                w = h["sh"] * px(t, d) / eq_now
                if t not in sells and w > trim:
                    trims[t] = 1 - (1 / slots) / w
        pending = {"sell": sells, "trim": trims, "buy": [t for t in ranked if t not in hold][:max(free, 0)]}
    eq = pd.Series([e for _, e in curve], index=[d for d, _ in curve])
    eq.attrs["held_months"] = dict(sorted(held_months.items(), key=lambda kv: -kv[1])[:15])
    last = dates[-1]
    for t, h in hold.items():           # open positions: count their gain so far
        pnl[t] = pnl.get(t, 0.0) + h["sh"] * (px(t, last) - h["entry"])
    eq.attrs["pnl"] = pnl
    return eq, trades


def eligibility(feats, stocks, idx):
    close = pd.DataFrame({t: feats[t].Close for t in stocks}).reindex(idx)
    sma200 = pd.DataFrame({t: feats[t].sma200 for t in stocks}).reindex(idx)
    dvol = pd.DataFrame({t: feats[t].dollar_vol for t in stocks}).reindex(idx)
    vol = pd.DataFrame({t: feats[t].Volume for t in stocks}).reindex(idx)
    fresh = pd.DataFrame({t: idx.isin(feats[t].index) for t in stocks}, index=idx)
    n_hist = close.notna().cumsum()
    dv_year = (close * vol).rolling(252, min_periods=MIN_HISTORY).mean()
    top = dv_year.rank(axis=1, ascending=False) <= TOP_LIQUID
    # No "above the 200-day" rule here: dips are the point. sma200 is only kept for the record.
    del sma200
    return (close >= MIN_PRICE) & (dvol >= MIN_DOLLAR_VOL) & (n_hist >= MIN_HISTORY) & fresh & top


def summarize(eq, trades=None):
    out = stats(eq, trades)
    out["cagr_pct"] = cagr(eq)
    out["by_year"] = yearly(eq)
    return out


def _contrib(eq):
    """Gain or loss per stock, in % of the starting account, biggest first."""
    p = eq.attrs["pnl"]
    return {t: round(v * 100, 1) for t, v in sorted(p.items(), key=lambda kv: -abs(kv[1]))[:20]}


def q2_stress(feats, funds, elig, dates, splits, winners, ew, spy_s):
    """Follow-up checks on Q2 (quality only), all at 0.5% cost, decided before the run."""
    from .fair_test import equal_weight_curve
    c = 0.005

    def without(names):
        return elig.drop(columns=[n for n in names if n in elig.columns]).reindex(columns=elig.columns, fill_value=False)

    def run(el=elig, ds=dates, **kw):
        eq, tr = simulate(feats, funds, el, ds, "Q2", c, splits, **kw)
        out = summarize(eq, tr)
        out["contribution_pct_of_start"] = _contrib(eq)
        out["most_held_months"] = eq.attrs["held_months"]
        return out

    base = run()
    held_winners = {t: base["contribution_pct_of_start"].get(t) for t in winners
                    if t in base["most_held_months"] or t in base["contribution_pct_of_start"]}
    mid = dates[len(dates) // 2]
    halves = {}
    for name, ds in (("first half", [d for d in dates if d <= mid]), ("second half", [d for d in dates if d > mid])):
        halves[name] = {"period": [str(ds[0].date()), str(ds[-1].date())], "Q2": run(ds=ds),
                        "SPY": summarize(feats["SPY"].Close.reindex(ds).ffill()),
                        "equal-weight stock list": summarize(equal_weight_curve(feats, elig, ds))}
    out = {"note": "Every row at 0.5% cost per trade (the headline 'without winners' check used 0.1%).",
           "biggest_winners_in_pool": winners,
           "Q2 base": base,
           "which of the 15 biggest winners Q2 held, and their gain/loss (% of start)": held_winners,
           "Q2 without the 15 biggest winners": run(el=without(winners)),
           "Q2 without LRCX": run(el=without(["LRCX"])),
           "Q2 without LRCX and the 15 biggest winners": run(el=without(winners + ["LRCX"])),
           "halves (each starts fresh)": halves,
           "Q2 + trim any holding above 30% back to 20%": run(trim=0.30),
           "Q2 + trim, without the 15 biggest winners": run(el=without(winners), trim=0.30),
           "Q2 + hold any stock at most 24 months (then 12 months off)": run(max_months=24),
           "Q2 + 24-month limit, without the 15 biggest winners": run(el=without(winners), max_months=24),
           "SPY": spy_s, "equal-weight stock list": ew}
    for k, v in out.items():
        if isinstance(v, dict) and "cagr_pct" in v:
            print(k, v["cagr_pct"], v["max_dd_pct"], flush=True)
    return out


def main():
    stocks = sorted(POOL)
    prices = data.download_prices(stocks + ["SPY", "QQQ"], period=YEARS)
    feats = {t: add_features(df) for t, df in prices.items()}
    stocks = [t for t in stocks if t in feats]
    funds, missing_sec = fundamentals(stocks)
    splits = split_factors(stocks)
    n_split = sum(1 for x in splits.values() if len(x))
    if n_split < 10:  # AAPL, NVDA, TSLA, AMZN, GOOGL, AVGO, WMT, CMG... all split in this window
        raise SystemExit(f"only {n_split} companies with split history: split data missing, P/E would be biased")
    idx = feats["SPY"].index
    elig = eligibility(feats, stocks, idx)
    dates = list(idx[MIN_HISTORY:])
    from .fair_test import equal_weight_curve, verdict
    ew = summarize(equal_weight_curve(feats, elig, dates))
    spy_s = summarize(feats["SPY"].Close.reindex(dates).ffill())
    qqq_s = summarize(feats["QQQ"].Close.reindex(dates).ffill())
    d0, d1 = dates[0], dates[-1]
    total = {t: float(feats[t].Close.loc[:d1].iloc[-1] / feats[t].Close.loc[:d0].iloc[-1] - 1)
             for t in stocks if len(feats[t].Close.loc[:d0])}
    winners = sorted(total, key=total.get, reverse=True)[:15]
    res = {"generated_from": "habibi/quality_test.py", "notes": __doc__.split("  python")[0].strip(),
           "period": [str(d0.date()), str(d1.date())], "companies_with_sec_data": len(funds),
           "missing_sec": missing_sec,
           "companies_with_splits": sorted(t for t, x in splits.items() if len(x)), "baselines": {"SPY": spy_s, "QQQ": qqq_s, "equal-weight stock list": ew},
           "variants": {}}
    for v in ("Q0", "Q1", "Q2", "Q3"):
        row = {}
        for cname, c in COSTS.items():
            eq, tr = simulate(feats, funds, elig, dates, v, c, splits)
            row[f"cost {cname}"] = summarize(eq, tr)
            row[f"cost {cname}"]["most_held_months"] = eq.attrs["held_months"]
        eq_x, tr_x = simulate(feats, funds, elig.drop(columns=winners).reindex(columns=elig.columns, fill_value=False),
                              dates, v, 0.001, splits)
        row["without the 15 biggest winners, cost 0.1%"] = summarize(eq_x, tr_x)
        row["verdict"] = verdict(row["cost 0.1%"], ew, spy_s, row["without the 15 biggest winners, cost 0.1%"],
                                 spy_s, row["cost 0.5% (stress)"])
        res["variants"][v] = row
        print(v, "CAGR", row["cost 0.1%"]["cagr_pct"], "at 0.5%", row["cost 0.5% (stress)"]["cagr_pct"],
              "| SPY", spy_s["cagr_pct"], "EW", ew["cagr_pct"], "| pass", row["verdict"]["passes"], flush=True)
    res["q2_stress"] = q2_stress(feats, funds, elig, dates, splits, winners, ew, spy_s)
    OUT.mkdir(exist_ok=True)
    (OUT / "quality_test.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
