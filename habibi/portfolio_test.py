"""Can a simple mix beat VOO? Index core + a momentum fund, with or without a small quality basket (research only).

Mixes, fixed before the run (rebalanced back to target every quarter, 0.1% cost on the amount traded):
  M0 VOO 100%                                  (the bar)
  M1 VOO 70% + SPMO 30%                        SPMO = Invesco S&P 500 Momentum ETF
  M2 VOO 50% + SPMO 50%
  M3 VOO 70% + MTUM 30%                        MTUM = iShares MSCI USA Momentum Factor ETF
  M4 VOO 50% + MTUM 50%
  M5 VOO 60% + SPMO 25% + quality basket 15%
  M6 VOO 80% + quality basket 20%
Quality basket: the quality-only rule from quality_test.py (point-in-time SEC data), but 25 names at 4%
each, any name above 6% trimmed back to 4% at the monthly review, 0.5% cost per trade. Also run without
LRCX, the stock the 5-name version depended on.

Fund returns include dividends (Yahoo adjusted prices). Expense ratios are already inside fund prices.
Reported for each mix: yearly return (CAGR), worst fall, yearly results, and over every rolling 3-year
window how often it beat VOO and by how much at worst.

Not modelled: Wealthsimple's ~1.5% CAD->USD fee on new money (it hits every mix that holds US-listed
funds the same way, VOO included), and taxes (a TFSA has none on gains).

  python -m habibi.portfolio_test        # writes habibi/output/portfolio_test.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .fair_test import MIN_HISTORY, POOL, YEARS, cagr, yearly
from .indicators import add_features
from . import quality_test as qt

OUT = Path(__file__).parent / "output"
FUNDS = ["VOO", "SPMO", "MTUM"]
MIXES = {
    "M0 VOO 100%": {"VOO": 1.0},
    "M1 VOO 70% + SPMO 30%": {"VOO": 0.7, "SPMO": 0.3},
    "M2 VOO 50% + SPMO 50%": {"VOO": 0.5, "SPMO": 0.5},
    "M3 VOO 70% + MTUM 30%": {"VOO": 0.7, "MTUM": 0.3},
    "M4 VOO 50% + MTUM 50%": {"VOO": 0.5, "MTUM": 0.5},
    "M5 VOO 60% + SPMO 25% + quality basket 15%": {"VOO": 0.6, "SPMO": 0.25, "QB": 0.15},
    "M6 VOO 80% + quality basket 20%": {"VOO": 0.8, "QB": 0.2},
}
REBAL_COST = 0.001


def mix_curve(curves, weights, dates):
    """Daily value of a mix rebalanced to its weights at each quarter's first trading day."""
    px = pd.DataFrame({k: curves[k].reindex(dates).ffill() for k in weights}).dropna()
    rets = px.pct_change().fillna(0)
    w = pd.Series(weights, dtype=float)
    hold = w.copy()
    val, out, last_q = 1.0, [], None
    for d, r in rets.iterrows():
        hold = hold * (1 + r[hold.index])
        val = float(hold.sum())
        q = (d.year, (d.month - 1) // 3)
        if last_q is not None and q != last_q:
            target = w * val
            val -= float((target - hold).abs().sum()) * REBAL_COST
            hold = w * val
        last_q = q
        out.append(val)
    return pd.Series(out, index=px.index)


def rolling_vs(eq, bench, years=3):
    """Over every rolling window: share of windows beating the bench, and worst / median yearly gap."""
    n = int(252 * years)
    a, b = eq.reindex(bench.index).ffill(), bench
    ra = (a / a.shift(n)) ** (1 / years) - 1
    rb = (b / b.shift(n)) ** (1 / years) - 1
    gap = (ra - rb).dropna()
    if not len(gap):
        return None
    return {"windows": int(len(gap)), "beat_voo_pct": round(float((gap > 1e-6).mean() * 100), 1),
            "median_gap_pct_per_year": round(float(gap.median() * 100), 1),
            "worst_gap_pct_per_year": round(float(gap.min() * 100), 1),
            "best_gap_pct_per_year": round(float(gap.max() * 100), 1)}


def summarize(eq, bench=None):
    dd = float((eq / eq.cummax() - 1).min())
    out = {"cagr_pct": cagr(eq), "total_pct": round(float(eq.iloc[-1] / eq.iloc[0] - 1) * 100, 1),
           "max_dd_pct": round(dd * 100, 1), "by_year": yearly(eq)}
    vol = float(eq.pct_change().std() * np.sqrt(252))
    out["volatility_pct"] = round(vol * 100, 1)
    if bench is not None:
        out["rolling_3y_vs_voo"] = rolling_vs(eq, bench)
    return out


def quality_basket(feats, funds, elig, dates, splits, exclude=()):
    el = elig.drop(columns=[t for t in exclude if t in elig.columns]).reindex(columns=elig.columns, fill_value=False)
    eq, tr = qt.simulate(feats, funds, el, dates, "Q2", 0.005, splits, trim=0.06, slots=25)
    return eq, tr


def main():
    stocks = sorted(POOL)
    prices = data.download_prices(stocks + ["SPY"], period=YEARS)
    prices.update(data.download_prices(FUNDS, period="max"))   # funds: full history for the longer check
    feats = {t: add_features(df) for t, df in prices.items()}
    missing = [t for t in FUNDS if t not in feats]
    if missing:
        raise SystemExit(f"missing fund prices: {missing}")
    stocks = [t for t in stocks if t in feats]
    funds, _ = qt.fundamentals(stocks)
    splits = qt.split_factors(stocks)
    if sum(1 for x in splits.values() if len(x)) < 10:
        raise SystemExit("split data missing, P/E would be biased")
    idx = feats["SPY"].index
    elig = qt.eligibility(feats, stocks, idx)
    dates = list(idx[MIN_HISTORY:])                        # same test window as the other fair tests
    curves = {t: feats[t].Close for t in FUNDS}
    qb, qb_tr = quality_basket(feats, funds, elig, dates, splits)
    qb_x, _ = quality_basket(feats, funds, elig, dates, splits, exclude=["LRCX"])
    voo = curves["VOO"].reindex(dates).ffill()
    res = {"generated_from": "habibi/portfolio_test.py", "notes": __doc__.split("  python")[0].strip(),
           "period": [str(dates[0].date()), str(dates[-1].date())],
           "quality_basket": {"alone, 0.5% cost": {**summarize(qb, voo), "trades": len(qb_tr),
                                                  "contribution_pct_of_start": qt._contrib(qb),
                                                  "most_held_months": qb.attrs["held_months"]},
                              "alone, without LRCX": summarize(qb_x, voo)},
           "funds_alone": {t: summarize(curves[t].reindex(dates).ffill(), voo) for t in FUNDS},
           "mixes": {}, "mixes_without_LRCX_in_basket": {}}
    for name, w in MIXES.items():
        res["mixes"][name] = summarize(mix_curve({**curves, "QB": qb}, w, dates), voo)
        if "QB" in w:
            res["mixes_without_LRCX_in_basket"][name] = summarize(mix_curve({**curves, "QB": qb_x}, w, dates), voo)
        m = res["mixes"][name]
        print(name, "CAGR", m["cagr_pct"], "DD", m["max_dd_pct"], "3y beat VOO",
              (m["rolling_3y_vs_voo"] or {}).get("beat_voo_pct"), flush=True)
    # Longer check for the fund-only mixes: from the first date all three funds trade (SPMO: late 2015)
    start = max(curves[t].dropna().index[0] for t in FUNDS)
    long_dates = [d for d in curves["VOO"].index if d >= start]
    voo_l = curves["VOO"].reindex(long_dates).ffill()
    res["fund_mixes_longest_history"] = {
        "period": [str(long_dates[0].date()), str(long_dates[-1].date())],
        **{n: summarize(mix_curve(curves, w, long_dates), voo_l) for n, w in MIXES.items() if "QB" not in w}}
    OUT.mkdir(exist_ok=True)
    (OUT / "portfolio_test.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
