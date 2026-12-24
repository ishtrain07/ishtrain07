"""Does a rule-based (dynamic) VOO/SPMO mix beat the fixed 70/30? And what if outside money sits in the Nasdaq 100?

Research only. Rules, fixed before the run (decided at each month's last close, traded next day,
0.1% cost on the amount traded):
  FIXED  VOO 70% / SPMO 30%, rebalanced each quarter (the mix already being paper-tracked)
  R1     Relative trend: VOO 70 / SPMO 30 while SPMO's 12-month return beats VOO's, else VOO 100%.
  R2     Market trend: VOO 70 / SPMO 30 while VOO is above its 200-day average, else VOO 100%
         (momentum funds tend to fall hardest in sharp rebounds after a bear market).
Benchmark: VOO 100%.

Outside money: a separate monthly investment in a Nasdaq 100 fund is modelled as QQQ (in USD; the
rupee/dollar effect is not modelled), held beside this account at 0%, 50% and 100% of the account's
size. For each, the combined result and an estimate of how much of the combined money is in Nasdaq 100
companies, using look-through overlaps with the Nasdaq 100 of about 54% for VOO and 43% for SPMO
(public overlap tools, late 2026; they move as the funds rebalance).

  python -m habibi.dynamic_test        # writes habibi/output/dynamic_test.json
"""
import json
from pathlib import Path

import pandas as pd

from . import data
from .fair_test import cagr, yearly
from .portfolio_test import mix_curve, rolling_vs

OUT = Path(__file__).parent / "output"
COST = 0.001
OVERLAP_NDX = {"VOO": 0.54, "SPMO": 0.43, "QQQ": 1.0}
OUTSIDE = {"none": 0.0, "half the account's size": 0.5, "same size as the account": 1.0}
TILT = {"VOO": 0.7, "SPMO": 0.3}
CORE = {"VOO": 1.0}


def rule_curve(px, rule):
    """Daily value of a mix whose target is re-decided at each month end (rule(d) -> weights)."""
    rets = px.pct_change().fillna(0)
    month_end = {d for d, n in zip(px.index[:-1], px.index[1:]) if d.month != n.month}
    target = pd.Series(rule(px.index[0]), dtype=float).reindex(px.columns, fill_value=0.0)
    hold = target.copy()
    pending, out, switches = None, [], 0
    for d, r in rets.iterrows():
        hold = hold * (1 + r)
        val = float(hold.sum())
        if pending is not None:            # trade at this day's close (decided yesterday)
            new = pending * val
            val -= float((new - hold).abs().sum()) * COST
            hold = pending * val
            pending = None
        if d in month_end:
            w = pd.Series(rule(d), dtype=float).reindex(px.columns, fill_value=0.0)
            if not w.equals(target):
                switches += 1
            target = w
            pending = w                     # monthly rebalance back to target as well
        out.append(float(hold.sum()))
    s = pd.Series(out, index=px.index)
    s.attrs["switches"] = switches
    return s


def summarize(eq, bench):
    dd = float((eq / eq.cummax() - 1).min())
    return {"cagr_pct": cagr(eq), "max_dd_pct": round(dd * 100, 1), "by_year": yearly(eq),
            "rolling_3y_vs_voo": rolling_vs(eq, bench)}


def main():
    prices = data.download_prices(["VOO", "SPMO", "QQQ"], period="max")
    px = pd.DataFrame({t: prices[t].Close for t in ("VOO", "SPMO", "QQQ")}).dropna()
    px = px.iloc[200:]                     # leave room for the 200-day average and 12-month returns
    full = pd.DataFrame({t: prices[t].Close for t in ("VOO", "SPMO", "QQQ")}).dropna()
    sma200 = full.VOO.rolling(200).mean()
    r12 = full / full.shift(252) - 1

    def r1(d):
        return TILT if (pd.notna(r12.SPMO.get(d)) and r12.SPMO[d] > r12.VOO[d]) else CORE

    def r2(d):
        return TILT if full.VOO[d] > sma200[d] else CORE

    voo = px.VOO / px.VOO.iloc[0]
    curves = {"VOO 100%": voo,
              "FIXED VOO 70 / SPMO 30": mix_curve({t: px[t] for t in px}, TILT, list(px.index)),
              "R1 relative trend": rule_curve(px[["VOO", "SPMO"]], r1),
              "R2 market trend": rule_curve(px[["VOO", "SPMO"]], r2)}
    res = {"generated_from": "habibi/dynamic_test.py", "notes": __doc__.split("  python")[0].strip(),
           "period": [str(px.index[0].date()), str(px.index[-1].date())], "account_only": {}, "with_outside_nasdaq100": {}}
    weights_used = {"VOO 100%": CORE, "FIXED VOO 70 / SPMO 30": TILT, "R1 relative trend": TILT, "R2 market trend": TILT}
    for name, eq in curves.items():
        row = summarize(eq, voo)
        if "switches" in eq.attrs:
            row["switches"] = eq.attrs["switches"]
        res["account_only"][name] = row
        print(name, row["cagr_pct"], row["max_dd_pct"], (row["rolling_3y_vs_voo"] or {}).get("beat_voo_pct"), flush=True)
    qqq = px.QQQ / px.QQQ.iloc[0]
    for label, k in OUTSIDE.items():
        block = {}
        for name, eq in curves.items():
            comb = mix_curve({"acct": eq, "QQQ": qqq}, {"acct": 1 / (1 + k), "QQQ": k / (1 + k)}, list(px.index))
            w = weights_used[name]
            look = (sum(OVERLAP_NDX[t] * v for t, v in w.items()) + k * OVERLAP_NDX["QQQ"]) / (1 + k)
            base = mix_curve({"acct": voo, "QQQ": qqq}, {"acct": 1 / (1 + k), "QQQ": k / (1 + k)}, list(px.index))
            row = summarize(comb, base)
            row["nasdaq100_share_pct_when_tilted"] = round(look * 100)
            row["note"] = "rolling_3y_vs_voo here compares with VOO-only in this account plus the same outside money"
            block[name] = row
        res["with_outside_nasdaq100"][label] = block
    OUT.mkdir(exist_ok=True)
    (OUT / "dynamic_test.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
