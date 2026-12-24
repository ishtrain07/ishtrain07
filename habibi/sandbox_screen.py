"""Research helper for the sandbox: one snapshot of candidate stocks (price, 52-week high, earnings,
quality numbers, recent headlines). Runs in GitHub Actions because Yahoo is the data source.
Output: habibi/output/sandbox_screen.json. It picks nothing by itself; a person reads it."""
import datetime as dt
import json
import pathlib
import time

from habibi import data

CANDIDATES = """BKNG UBER ADBE CPRT FICO CMG LULU DECK ZTS UNH ELV NVO PODD DOCS VMI XMTR SPXC QLYS SAIC
ODFL POOL IDXX MSCI SPGI INTU NOW CRM ACN ORLY TSCO WST EW ISRG REGN VRTX ABNB NKE SBUX HSY
ROL CTAS FAST AXON TTD PAYC EPAM MEDP ICLR ULTA ELF MNST CELH TXRH WING CAVA DUOL HUBS VEEV
TYL WDAY ADP PAYX CBOE NDAQ MKTX ASML TSM KLAC ANET CDNS SNPS HD LOW COST WMT TJX ROST DE CAT
ETN PH ITW MMC AON AJG PGR CB ICE CME FDS VRSK ROP DHR A MTD WAT IQV LLY ABBV JNJ MRK AMGN
BMY GILD SYK BSX MDT ABT KO PEP PG CL MCD YUM DPZ LIN SHW ECL APD NFLX META AMZN MSFT AAPL
GOOG AVGO SPY""".split()


def main():
    prices = data.download_prices(CANDIDATES, period="1y")
    funds = data.fundamentals(CANDIDATES)
    out, today = {}, dt.date.today()
    for t in CANDIDATES:
        df = prices.get(t)
        if df is None or df.empty:
            continue
        close = float(df.Close.iloc[-1])
        hi = float(df.High.max())
        lo = float(df.Low.min())
        row = {"price": round(close, 2), "as_of": str(df.index[-1].date()),
               "high_52w": round(hi, 2), "low_52w": round(lo, 2),
               "off_high_pct": round((close / hi - 1) * 100, 1),
               "ret_1y_pct": round((close / float(df.Close.iloc[0]) - 1) * 100, 1),
               "ret_1m_pct": round((close / float(df.Close.iloc[-22]) - 1) * 100, 1) if len(df) > 22 else None}
        row.update({k: v for k, v in (funds.get(t) or {}).items()})
        row["news"] = data.news(t, 4)
        out[t] = row
        time.sleep(0.1)
    path = pathlib.Path(__file__).parent / "output" / "sandbox_screen.json"
    path.write_text(json.dumps({"generated": today.isoformat(), "stocks": out}, indent=1, default=str))
    print(f"wrote {len(out)} rows to {path}")


if __name__ == "__main__":
    main()
