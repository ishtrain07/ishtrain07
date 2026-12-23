"""A longer, fairer test of the weekly-pick rules (research only; changes nothing live).

Why: the 2-year test in growth_research.py used a stock list written in 2026, after many of
its names had already soared, and it covered one AI-led bull market. Taking out its 15 biggest
winners turned +80% into about 0%. This script asks whether today's rules still add value when:

  1. History is ~10 years (covers the 2018 sell-off, the 2020 crash and the 2022 bear market).
  2. The stock list is chosen by a rule at each date, not by hand: from a broad pool of large US
     companies, the 150 most-traded over the prior year (plus the same sector/asset ETFs).
  3. Results are compared with fair baselines: SPY, QQQ and "own every eligible stock equally".
  4. Costs include a stress case and the Wealthsimple currency fee (~1.5% each way on CAD->USD).
  5. A rule only "passes" if it beats the equal-weight baseline in most years, still beats SPY
     without its 15 biggest winners, and survives 0.5% costs.

Same trading mechanics as growth_research.active_sim: signal at the week's last close, fill at the
next open, inverse-volatility sizing, 3xATR stop, trend exit, half off at +25%.

Known limits: the pool is today's companies, so firms that were delisted or acquired since 2016
are missing (survivorship). That still flatters the results, just less than a hand-picked list.

  python -m habibi.fair_test        # writes habibi/output/fair_test.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .growth_research import BASE, active_sim, combine, is_etf, stats
from .indicators import add_features
from .universe import UNIVERSE

OUT = Path(__file__).parent / "output"
YEARS = "10y"
TOP_LIQUID = 150
MIN_HISTORY = 252
MIN_PRICE = 5
MIN_DOLLAR_VOL = 25e6

# Broad pool of large US-listed companies, written from index membership (S&P 100 and other big
# caps), NOT from recent performance. Includes names that later lagged (INTC, WBA, MMM, BA, VZ...).
# Hindsight-era additions in universe.py (e.g. NBIS, CRDO, ALAB, RKLB, CLS) are deliberately left out.
POOL = {
    # Tech / software / hardware
    "AAPL": "Tech", "MSFT": "Tech", "ORCL": "Tech", "CRM": "Tech", "ADBE": "Tech", "IBM": "Tech",
    "CSCO": "Tech", "INTU": "Tech", "NOW": "Tech", "ACN": "Tech", "HPQ": "Tech", "DELL": "Tech",
    "ADP": "Tech", "PAYX": "Tech", "FISV": "Tech", "FIS": "Tech", "CTSH": "Tech", "ANET": "Tech",
    "PANW": "Tech", "FTNT": "Tech", "WDAY": "Tech", "ADSK": "Tech", "SNPS": "Tech", "CDNS": "Tech",
    "UBER": "Tech", "SHOP": "Tech", "PLTR": "Tech", "CRWD": "Tech", "SNOW": "Tech", "DDOG": "Tech",
    "HPE": "Tech", "GLW": "Tech", "APH": "Tech", "TEL": "Tech", "EA": "Tech", "ATVI": "Tech",
    # Semis
    "NVDA": "Semis", "AVGO": "Semis", "AMD": "Semis", "INTC": "Semis", "QCOM": "Semis", "TXN": "Semis",
    "MU": "Semis", "AMAT": "Semis", "LRCX": "Semis", "KLAC": "Semis", "ADI": "Semis", "MCHP": "Semis",
    "NXPI": "Semis", "MRVL": "Semis", "TSM": "Semis", "ASML": "Semis", "ON": "Semis", "WDC": "Semis",
    "STX": "Semis",
    # Communication / internet
    "GOOGL": "Comm", "META": "Comm", "NFLX": "Comm", "DIS": "Comm", "CMCSA": "Comm", "T": "Comm",
    "VZ": "Comm", "TMUS": "Comm", "CHTR": "Comm", "WBD": "Comm", "PINS": "Comm", "SPOT": "Comm",
    # Consumer discretionary
    "AMZN": "ConsDisc", "TSLA": "ConsDisc", "HD": "ConsDisc", "LOW": "ConsDisc", "MCD": "ConsDisc",
    "NKE": "ConsDisc", "SBUX": "ConsDisc", "TJX": "ConsDisc", "BKNG": "ConsDisc", "GM": "ConsDisc",
    "F": "ConsDisc", "ORLY": "ConsDisc", "AZO": "ConsDisc", "CMG": "ConsDisc", "MAR": "ConsDisc",
    "HLT": "ConsDisc", "ROST": "ConsDisc", "EBAY": "ConsDisc", "TGT": "ConsDisc", "LULU": "ConsDisc",
    "ABNB": "ConsDisc", "DASH": "ConsDisc", "CCL": "ConsDisc", "RCL": "ConsDisc", "YUM": "ConsDisc",
    # Consumer staples
    "WMT": "ConsStap", "COST": "ConsStap", "PG": "ConsStap", "KO": "ConsStap", "PEP": "ConsStap",
    "PM": "ConsStap", "MO": "ConsStap", "MDLZ": "ConsStap", "CL": "ConsStap", "KMB": "ConsStap",
    "GIS": "ConsStap", "KHC": "ConsStap", "WBA": "ConsStap", "KR": "ConsStap", "STZ": "ConsStap",
    "EL": "ConsStap", "MNST": "ConsStap",
    # Financials
    "JPM": "Financials", "BAC": "Financials", "WFC": "Financials", "C": "Financials", "GS": "Financials",
    "MS": "Financials", "USB": "Financials", "PNC": "Financials", "COF": "Financials", "AXP": "Financials",
    "BLK": "Financials", "SCHW": "Financials", "BK": "Financials", "MET": "Financials", "PRU": "Financials",
    "AIG": "Financials", "CB": "Financials", "PGR": "Financials", "TRV": "Financials", "MMC": "Financials",
    "SPGI": "Financials", "ICE": "Financials", "CME": "Financials", "MCO": "Financials", "V": "Financials",
    "MA": "Financials", "PYPL": "Financials", "BRK-B": "Financials", "BX": "Financials", "KKR": "Financials",
    "COIN": "Financials", "HOOD": "Financials",
    # Health
    "JNJ": "Health", "UNH": "Health", "PFE": "Health", "MRK": "Health", "ABBV": "Health", "LLY": "Health",
    "BMY": "Health", "AMGN": "Health", "GILD": "Health", "BIIB": "Health", "VRTX": "Health", "REGN": "Health",
    "TMO": "Health", "DHR": "Health", "ABT": "Health", "MDT": "Health", "SYK": "Health", "BSX": "Health",
    "ISRG": "Health", "CVS": "Health", "CI": "Health", "ELV": "Health", "HUM": "Health", "MCK": "Health",
    "ZTS": "Health", "BDX": "Health", "NVO": "Health",
    # Industrials
    "GE": "Industrials", "CAT": "Industrials", "DE": "Industrials", "HON": "Industrials", "MMM": "Industrials",
    "BA": "Industrials", "LMT": "Industrials", "RTX": "Industrials", "GD": "Industrials", "NOC": "Industrials",
    "UPS": "Industrials", "FDX": "Industrials", "UNP": "Industrials", "CSX": "Industrials", "NSC": "Industrials",
    "ETN": "Industrials", "EMR": "Industrials", "ITW": "Industrials", "PH": "Industrials", "WM": "Industrials",
    "URI": "Industrials", "DAL": "Industrials", "UAL": "Industrials", "AAL": "Industrials", "PWR": "Industrials",
    "TT": "Industrials", "AXON": "Industrials",
    # Energy / materials / utilities / real estate
    "XOM": "Energy", "CVX": "Energy", "COP": "Energy", "EOG": "Energy", "SLB": "Energy", "HAL": "Energy",
    "OXY": "Energy", "MPC": "Energy", "PSX": "Energy", "VLO": "Energy", "KMI": "Energy", "WMB": "Energy",
    "LIN": "Materials", "APD": "Materials", "SHW": "Materials", "FCX": "Materials", "NEM": "Materials",
    "DOW": "Materials", "DD": "Materials", "NUE": "Materials",
    "NEE": "Utilities", "DUK": "Utilities", "SO": "Utilities", "D": "Utilities", "AEP": "Utilities",
    "EXC": "Utilities", "CEG": "Utilities", "VST": "Utilities",
    "AMT": "RealEstate", "PLD": "RealEstate", "CCI": "RealEstate", "SPG": "RealEstate", "EQIX": "RealEstate",
}
ETF_LIST = [t for t in UNIVERSE if is_etf(t) or t in {"GLD", "EFA", "EEM", "SMH", "IWM", "QQQ", "SPY"}]
HAND_LIST = [t for t in UNIVERSE if t not in ETF_LIST]

COSTS = {"0.1% (as before)": 0.001, "0.5% (stress)": 0.005, "1.6% (CAD->USD FX fee + spread)": 0.016}


# ------------------------------------------------------------------ fast per-date tables
def build_pre(feats, stocks, etfs, top_liquid=None):
    """{date: (regime, table)} with the columns active_sim needs, built with whole-history arrays.

    eligible = price >= $5, 20-day dollar volume >= $25M, above its 200-day, >= 1 year of history,
    and (if top_liquid) among the top_liquid stocks by trailing 1-year dollar volume on that date.
    ETFs are always in the pool (subject to the same price/volume/trend rules).
    """
    names = [t for t in stocks + etfs if t in feats]
    spy = feats["SPY"]
    idx = spy.index

    def panel(col):
        return pd.DataFrame({t: feats[t][col] for t in names}).reindex(idx)

    close, atr_, sma50, sma200 = panel("Close"), panel("atr"), panel("sma50"), panel("sma200")
    rsi_, dvol = panel("rsi"), panel("dollar_vol")
    r21, r63, r126 = panel("ret21"), panel("ret63"), panel("ret126")
    n_hist = close.notna().cumsum()
    fresh = pd.DataFrame({t: idx.isin(feats[t].index) for t in names}, index=idx)
    elig = (close >= MIN_PRICE) & (dvol >= MIN_DOLLAR_VOL) & (close > sma200) & (n_hist >= MIN_HISTORY) & fresh
    if top_liquid:
        st = [t for t in stocks if t in feats]
        dv_year = (close[st] * panel("Volume")[st]).rolling(252, min_periods=MIN_HISTORY).mean()
        rank = dv_year.rank(axis=1, ascending=False)
        in_top = (rank <= top_liquid).reindex(columns=names, fill_value=True)
        elig &= in_top.fillna(False)
    mom = 0.5 * r126 + 0.3 * r63 + 0.2 * r21
    ram = mom / (atr_ / close)
    # Step 2 signals (decided before the run):
    # 12-1 momentum: return from 12 months ago to 1 month ago (skips the last month), per unit of volatility.
    mom_12_1 = (close.shift(21) / close.shift(252) - 1) / (atr_ / close)
    # Residual momentum: the part of each stock's daily moves not explained by the S&P 500 (beta from the
    # prior year), summed over months 12 to 2 and divided by its own volatility (Blitz, Huij & Martens 2011).
    r = close.pct_change()
    m = spy.Close.reindex(idx).pct_change()
    beta = r.rolling(252, min_periods=200).cov(m).div(m.rolling(252, min_periods=200).var(), axis=0)
    resid = r - beta.shift(1).mul(m, axis=0)
    resid_mom = resid.shift(21).rolling(231, min_periods=180).sum() / resid.rolling(252, min_periods=200).std()

    vix = feats.get("^VIX")
    vixc = vix.Close.reindex(idx).ffill() if vix is not None else pd.Series(18.0, index=idx)
    pre = {}
    for d in idx[MIN_HISTORY:]:
        sp = spy.loc[d]
        if pd.isna(sp.sma200):
            continue
        v = float(vixc.loc[d])
        regime = "GREEN" if (sp.Close > sp.sma50 > sp.sma200 and v < 20) else \
                 "YELLOW" if (sp.Close > sp.sma200 and v < 28) else "RED"
        live = fresh.loc[d]
        cols = [t for t in names if live[t]]
        sc = pd.DataFrame({"eligible": elig.loc[d, cols], "rsi": rsi_.loc[d, cols],
                           "risk_adj_mom": ram.loc[d, cols], "Close": close.loc[d, cols],
                           "atr": atr_.loc[d, cols], "sma50": sma50.loc[d, cols],
                           "mom_12_1": mom_12_1.loc[d, cols], "resid_mom": resid_mom.loc[d, cols]})
        pre[d] = (regime, sc)
    return pre, elig


def equal_weight_curve(feats, elig, dates):
    """Own every eligible stock (no ETFs) equally, rebalanced weekly, no costs: the 'stock list' baseline.

    Weights are set at each week's last close from that day's eligible list and left to drift until
    the next week, so the baseline gets no daily-rebalancing bonus.
    """
    names = [c for c in elig.columns if not is_etf(c)]
    close = pd.DataFrame({t: feats[t].Close for t in names}).reindex(pd.DatetimeIndex(dates)).ffill()
    week = pd.Series([d.isocalendar()[:2] for d in close.index], index=close.index)
    ends = [d for d, nxt in zip(close.index[:-1], close.index[1:]) if week[d] != week[nxt]]
    eq, val, cur = [], 1.0, None
    for d in close.index:
        if cur is not None:
            g = (close.loc[d, cur] / base).mean()
            eq.append(val * g)
        else:
            eq.append(val)
        if d in ends or cur is None:
            val = eq[-1]
            e = elig.loc[d, names]
            cur = [t for t in names if e[t] and pd.notna(close.loc[d, t])] or None
            base = close.loc[d, cur] if cur else None
    return pd.Series(eq, index=close.index)


def yearly(eq):
    """Calendar-year returns in %. The first year runs from the first day in the test."""
    last = eq.groupby(eq.index.year).last()
    start = last.shift(1).fillna(eq.iloc[0])
    return {int(y): round(float(last[y] / start[y] - 1) * 100, 1) for y in last.index}


def cagr(eq):
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    return round(float((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100, 1) if yrs > 0 else None


def summarize(eq, trades=None):
    out = stats(eq, trades)
    out["cagr_pct"] = cagr(eq)
    out["by_year"] = yearly(eq)
    return out


def verdict(rule, ew, spy, rule_x, spy_full, rule_stress):
    """Pre-written pass/fail checks, so the result is not judged after seeing it."""
    yrs = [y for y in rule["by_year"] if y in ew["by_year"]]
    beat_ew = sum(rule["by_year"][y] > ew["by_year"][y] for y in yrs)
    beat_spy = sum(rule["by_year"][y] > spy["by_year"][y] for y in yrs)
    checks = {
        f"beats the equal-weight stock list in most years ({beat_ew} of {len(yrs)})": beat_ew > len(yrs) / 2,
        f"beats SPY in most years ({beat_spy} of {len(yrs)})": beat_spy > len(yrs) / 2,
        "beats SPY per year (CAGR) without its 15 biggest winners": (rule_x["cagr_pct"] or -99) > (spy_full["cagr_pct"] or 0),
        "beats SPY per year (CAGR) at 0.5% cost per trade": (rule_stress["cagr_pct"] or -99) > (spy_full["cagr_pct"] or 0),
    }
    return {"checks": checks, "passes": all(checks.values())}


LIVE = dict(BASE, rank_col="risk_adj_mom", hold_rank=8, tech_like_max=3)
# Step 2: four variants fixed before the run. Everything else stays as the live rules.
RULES = {
    "Live rules (T3): risk-adj momentum, top 5, hold top 8, max 3 tech+chips": LIVE,
    "Old style: top 3, rank-only exits, equal weight":
        dict(BASE, rank_col="risk_adj_mom", top_n=3, hold_rank=5, stop_atr=None, stop_floor=None,
             trend_exit=None, profit_take=None, sizing="equal"),
    "V1 12-1 momentum (skip last month), weekly review": dict(LIVE, rank_col="mom_12_1"),
    "V2 residual momentum (vs the S&P 500), weekly review": dict(LIVE, rank_col="resid_mom"),
    "V3 12-1 momentum, review every 4 weeks, hold top 10": dict(LIVE, rank_col="mom_12_1", review_weeks=4, hold_rank=10),
    "V4 residual momentum, review every 4 weeks, hold top 10": dict(LIVE, rank_col="resid_mom", review_weeks=4, hold_rank=10),
}


def run_universe(feats, label, stocks, top_liquid, spy_eq, qqq_eq):
    pre, elig = build_pre(feats, stocks, ETF_LIST, top_liquid)
    dates = list(pre)
    ew = summarize(equal_weight_curve(feats, elig, dates))
    spy_s, qqq_s = summarize(spy_eq.reindex(dates).ffill()), summarize(qqq_eq.reindex(dates).ffill())
    d0, d1 = dates[0], dates[-1]
    total = {t: float(feats[t].Close.loc[:d1].iloc[-1] / feats[t].Close.loc[:d0].iloc[-1] - 1)
             for t in stocks if t in feats and len(feats[t].Close.loc[:d0])}
    winners = sorted(total, key=total.get, reverse=True)[:15]
    out = {"period": [str(d0.date()), str(d1.date())], "stocks_in_pool": len([t for t in stocks if t in feats]),
           "avg_eligible_per_day": round(float(elig.sum(axis=1).loc[dates].mean()), 1),
           "baselines": {"SPY": spy_s, "QQQ": qqq_s, "equal-weight stock list (no costs)": ew},
           "biggest_winners": {t: round(total[t] * 100) for t in winners}, "rules": {}}
    for name, p in RULES.items():
        row = {}
        for cname, c in COSTS.items():
            act, tr = active_sim(feats, pre, dates, {**p, "cost": c})
            row[f"active only, cost {cname}"] = summarize(act, tr)
            if c == 0.001:
                row["account 30% SPY + 70% active, cost 0.1%"] = summarize(combine(act, feats["SPY"].Close, 0.30))
        act_x, tr_x = active_sim(feats, pre, dates, {**p, "excluded": set(winners)})
        row["active only, without the 15 biggest winners, cost 0.1%"] = summarize(act_x, tr_x)
        row["verdict"] = verdict(row["active only, cost 0.1% (as before)"], ew, spy_s,
                                 row["active only, without the 15 biggest winners, cost 0.1%"], spy_s,
                                 row["active only, cost 0.5% (stress)"])
        out["rules"][name] = row
        print(label, "|", name, "| CAGR", row["active only, cost 0.1% (as before)"]["cagr_pct"],
              "| SPY", spy_s["cagr_pct"], "| EW", ew["cagr_pct"], "| pass", row["verdict"]["passes"], flush=True)
    return out


def main():
    stocks_all = sorted(set(POOL) | set(HAND_LIST))
    tickers = sorted(set(stocks_all) | set(ETF_LIST) | {"SPY", "QQQ", "^VIX"})
    prices = data.download_prices(tickers, period=YEARS)
    feats = {t: add_features(df) for t, df in prices.items()}
    for t, s in POOL.items():          # sector labels for the per-sector caps (in this process only)
        UNIVERSE.setdefault(t, s)
    spy_eq, qqq_eq = feats["SPY"].Close, feats["QQQ"].Close
    res = {"generated_from": "habibi/fair_test.py", "notes": __doc__.split("  python")[0].strip(),
           "missing_tickers": sorted(set(tickers) - set(feats)),
           "universes": {
               "A. Hand-picked list (universe.py), 10 years": run_universe(feats, "A", HAND_LIST, None, spy_eq, qqq_eq),
               "B. Rule-based list: 150 most-traded large caps each date, 10 years":
                   run_universe(feats, "B", sorted(POOL), TOP_LIQUID, spy_eq, qqq_eq),
           }}
    OUT.mkdir(exist_ok=True)
    (OUT / "fair_test.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
