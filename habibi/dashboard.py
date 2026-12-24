"""Renders the self-contained Habibi dashboard (docs/index.html)."""
import html
import json
import urllib.parse
from pathlib import Path

CSS = """
:root{--bg:#f3f4f7;--card:#fff;--ink:#14161c;--mute:#667085;--line:#e6e8ee;--buy:#067647;--buy-bg:#ecfdf3;
--sell:#b42318;--sell-bg:#fef3f2;--warn:#b54708;--warn-bg:#fffaeb;--acc:#4f46e5;--acc-bg:#eef2ff;--chip:#eef0f4;
--shadow:0 1px 2px rgba(16,24,40,.04),0 2px 8px rgba(16,24,40,.05);--hero:linear-gradient(135deg,#0f172a 0%,#1e1b4b 55%,#312e81 100%)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0b0d12;--card:#151821;--ink:#e9ebf1;--mute:#98a0b3;
--line:#262a36;--buy:#4ade80;--buy-bg:#0f2a1c;--sell:#fb8b7e;--sell-bg:#33161a;--warn:#fbbf5e;--warn-bg:#2e2210;--acc:#a5b4fc;--acc-bg:#1e2140;--chip:#1f2330;
--shadow:0 1px 2px rgba(0,0,0,.3);--hero:linear-gradient(135deg,#0b1020 0%,#17153a 55%,#262266 100%)}}
:root[data-theme=dark]{--bg:#0b0d12;--card:#151821;--ink:#e9ebf1;--mute:#98a0b3;--line:#262a36;--buy:#4ade80;--buy-bg:#0f2a1c;
--sell:#fb8b7e;--sell-bg:#33161a;--warn:#fbbf5e;--warn-bg:#2e2210;--acc:#a5b4fc;--acc-bg:#1e2140;--chip:#1f2330;--shadow:0 1px 2px rgba(0,0,0,.3)}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1120px;margin:0 auto;padding:0 16px 24px}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin:16px 0 0;padding:22px 24px;
border-radius:18px;background:var(--hero);color:#fff;box-shadow:0 8px 24px rgba(30,27,75,.18)}
header .sub{color:rgba(255,255,255,.7)}
h1{font-size:24px;margin:0 0 2px;letter-spacing:-.02em;font-weight:700}
h1 .mark{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:9px;margin-right:10px;vertical-align:-5px;
background:linear-gradient(135deg,#818cf8,#22c55e);font-size:16px;color:#fff}
h2{font-size:19px;margin:36px 0 12px;letter-spacing:-.01em;color:var(--ink);display:flex;align-items:center;gap:10px}
h2::before{content:"";width:4px;height:18px;border-radius:4px;background:var(--acc)}
.sub{color:var(--mute);font-size:13px}
nav{position:sticky;top:0;z-index:20;display:flex;gap:6px;flex-wrap:wrap;margin:12px -16px 16px;padding:10px 16px;
background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
nav a{font-size:13px;font-weight:550;padding:6px 12px;border-radius:99px;background:var(--card);color:var(--ink);text-decoration:none;
border:1px solid var(--line);transition:background .15s,color .15s}nav a:hover{background:var(--acc);color:#fff;border-color:var(--acc)}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;box-shadow:var(--shadow)}
.kpi .v{font-size:28px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;margin:2px 0}
.kpi .l{font-size:11.5px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.06em}
.wrap>.grid:first-of-type>.kpi:first-child{border-top:3px solid var(--acc)}
.light{display:inline-flex;align-items:center;gap:8px;font-weight:650;font-size:14px;padding:7px 14px;border-radius:99px;
background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2)}
.dot{width:10px;height:10px;border-radius:50%;box-shadow:0 0 0 4px rgba(255,255,255,.12)}
.GREEN{background:#22c55e}.YELLOW{background:#facc15}.RED{background:#f43f5e}
.bar{height:8px;background:var(--chip);border-radius:99px;overflow:hidden;margin-top:10px}
.bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--acc),#22c55e)}
.order{border-left:4px solid var(--buy);background:linear-gradient(90deg,var(--buy-bg),var(--card) 70%)}
.order.sell{border-left-color:var(--sell);background:linear-gradient(90deg,var(--sell-bg),var(--card) 70%)}
.order.warn{border-left-color:var(--warn);background:linear-gradient(90deg,var(--warn-bg),var(--card) 80%)}
.order h3>span:first-child{margin-right:auto}.order h3{margin:0 0 8px;font-size:18px;letter-spacing:-.01em;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.tag{font-size:11px;font-weight:700;letter-spacing:.03em;padding:3px 10px;border-radius:99px;background:var(--chip);color:var(--ink);white-space:nowrap}
.order .tag{background:var(--buy);color:#fff}.order.sell .tag{background:var(--sell)}.order.warn .tag{background:var(--warn)}.order .tag[style]{color:var(--warn);border:1px solid var(--warn)}
.plan{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin:12px 0;font-variant-numeric:tabular-nums}
.plan div{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 10px}
.plan b{display:block;font-size:17px;letter-spacing:-.01em}.plan span{font-size:10.5px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.05em}
ul.why{margin:6px 0 0;padding-left:18px}ul.why li{margin:3px 0}ul.why li::marker{color:var(--acc)}
.tbl{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{color:var(--mute);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.05em;background:var(--chip)}
tbody tr:hover td,table tr:hover td{background:color-mix(in srgb,var(--acc) 5%,transparent)}
td:first-child,th:first-child,td.l,th.l{text-align:left}tr:last-child td{border-bottom:0}
.pos{color:var(--buy)}.neg{color:var(--sell)}.mute{color:var(--mute)}
a{color:var(--acc)}.news a{font-size:13px;text-decoration:none}.news a:hover{text-decoration:underline}.stack>*+*{margin-top:12px}
form{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;align-items:end}
label{font-size:12px;color:var(--mute);display:grid;gap:4px;min-width:0}input,select,button{width:100%;min-width:0;font:inherit;padding:9px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
input:focus,select:focus{outline:2px solid var(--acc);outline-offset:-1px}
button{background:var(--acc);color:#fff;border:0;font-weight:600;cursor:pointer}button:hover{filter:brightness(1.08)}
code{background:var(--chip);padding:2px 6px;border-radius:6px;font-size:13px;word-break:break-all}
.note{font-size:12.5px;color:var(--mute)}
.flag{display:flex;gap:10px;align-items:flex-start;padding:10px 0;border-bottom:1px solid var(--line)}.flag:last-child{border-bottom:0}
.vd{font-size:10.5px;font-weight:700;letter-spacing:.04em;padding:3px 9px;border-radius:99px;white-space:nowrap}.vd.caution{background:var(--sell-bg);color:var(--sell)}.vd.positive{background:var(--buy-bg);color:var(--buy)}.vd.neutral,.vd.few{background:var(--chip);color:var(--mute)}
.tbl td.stick,.tbl th.stick{position:sticky;left:0;background:var(--card);z-index:1}.tbl th.stick{background:var(--chip)}
.st{font-size:11px;font-weight:700;padding:2px 7px;border-radius:99px;white-space:nowrap}
.st.buy{background:var(--buy-bg);color:var(--buy)}.st.hold{background:var(--chip);color:var(--ink)}.st.next{background:var(--warn-bg);color:var(--warn)}
details.sec{margin-top:12px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:0 16px;box-shadow:var(--shadow)}
details.sec>summary{cursor:pointer;padding:14px 0;font-weight:600;list-style:none;display:flex;justify-content:space-between;align-items:center}
details.sec>summary::-webkit-details-marker{display:none}
details.sec>summary::after{content:"";width:8px;height:8px;border-right:2px solid var(--mute);border-bottom:2px solid var(--mute);transform:rotate(45deg);transition:transform .2s;margin-right:4px}
details.sec[open]>summary::after{transform:rotate(-135deg)}
details.sec[open]{padding-bottom:16px}details.sec .tbl,details.sec .card{box-shadow:none}
.headline{font-size:17px;margin:16px 0 0;padding:16px 18px;border-radius:14px;background:var(--acc-bg);border:1px solid color-mix(in srgb,var(--acc) 25%,transparent)}
.headline b:first-child{color:var(--acc)}
.foot{margin-top:40px;padding-top:16px;border-top:1px solid var(--line);text-align:center}
@media (max-width:600px){nav{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}nav a{flex:none}.kpi .v{font-size:22px}header{padding:18px;border-radius:14px}h1{font-size:20px}h2{font-size:17px}}
"""


def e(x):
    return html.escape("" if x is None else str(x))


def pct(x, d=1):
    if x is None:
        return "-"
    cls = "pos" if x > 0 else "neg" if x < 0 else ""
    return f'<span class="{cls}">{x:+.{d}f}%</span>'


def money(x):
    if x is None:
        return "-"
    cls = "pos" if x > 0 else "neg" if x < 0 else ""
    sign = "+" if x > 0 else "-" if x < 0 else ""
    return f'<span class="{cls}">{sign}${abs(x):,.2f}</span>'


def render(r):
    if r.get("strategy") == "growth":
        return render_growth(r)
    cfg = r["config"]
    acct = r["account"]
    goal = cfg["goal_return_pct"]
    progress = max(0, min(100, acct["return_pct"] / goal * 100)) if goal else 0
    reg = r["regime"]
    parts = [f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Habibi Wealth Management</title>
<style>{CSS}</style></head><body><div class="wrap">
<header><div><h1><span class="mark">H</span>Habibi Wealth Management</h1><div class="sub">Updated {e(r['generated_at'])} · refreshes 9:00 ET + position checks 11:30 / 13:30 / 15:30 ET</div></div>
<div class="light"><span class="dot {e(reg['light'])}"></span>Market {e(reg['light'])}</div></header>
<nav><a href="#orders">Orders</a><a href="#positions">Positions</a><a href="#log">Log a trade</a></nav>
<div class="grid">
<div class="card kpi"><div class="l">Account value</div><div class="v">${acct['equity']:,.2f}</div><div class="sub">cash ${acct['cash']:,.2f}</div></div>
<div class="card kpi"><div class="l">Return</div><div class="v">{pct(acct['return_pct'], 2)}</div><div class="sub">realized {money(acct['realized'])} · open {money(acct['unrealized'])}</div></div>
<div class="card kpi"><div class="l">Goal +{goal}% by {e(cfg['goal_date'])}</div><div class="v">{progress:.0f}%</div><div class="bar"><i style="width:{progress:.0f}%"></i></div></div>
{_scoreboard(r)}
<div class="card kpi"><div class="l">Trading days left</div><div class="v">{r['trading_days_left']}</div><div class="sub">loss limit -{cfg['max_drawdown_halt_pct']}% halt</div></div>
</div>"""]

    parts.append(f'<div class="headline"><b>Today:</b> {e(_headline(r))}<div class="note">{e(reg["message"])}</div></div>')
    if r.get("analyst"):
        parts.append(_analyst(r["analyst"]))
    if r.get("drawdown_msg"):
        parts.append(f'<div class="card order sell" style="margin-top:12px"><b>{e(r["drawdown_msg"])}</b></div>')

    # ---- orders
    parts.append('<h2 id="orders">Today\'s orders</h2><div class="stack">')
    for a in r["alerts"]:
        parts.append(f'<div class="card order sell"><h3><span>SELL {e(a["ticker"])}</span><span class="tag">{e(a["action"])}</span></h3>'
                     f'<div>Sell <b>{a["shares"]}</b> shares at market (~${a["price"]}). {e(a["why"])}</div></div>')
    for i, b in enumerate(r.get("buys", [])[:3], 1):
        parts.append(_buy_card(b, i))
    if not r["alerts"] and not r.get("buys"):
        parts.append('<div class="card order warn"><b>No trades today.</b> Nothing meets the bar, and cash is a position. '
                     'Forcing trades is how accounts lose money.</div>')
    parts.append("</div>")
    if r.get("backups"):
        parts.append('<p class="note">Backups (qualify but no slot / sector limit): ' +
                     ", ".join(f'<b>{e(b["ticker"])}</b> ({b["score"]})' for b in r["backups"]) + "</p>")

    # ---- positions
    parts.append('<h2 id="positions">Open positions</h2>')
    if r["positions"]:
        rows = "".join(
            f'<tr><td><b>{e(p["ticker"])}</b>{"" if p["system_pick"] else " <span class=mute>(own pick)</span>"}</td>'
            f'<td>{p["shares"]}</td><td>${p["avg_cost"]}</td><td>${p["price"]}</td><td>{money(p["pnl"])}</td><td>{pct(p["pnl_pct"])}</td>'
            f'<td>${p["active_stop"]}</td><td>${p["t1"]} / ${p["t2"]}</td><td>{p["days_held"]}/{p["hold_days"]}</td><td>{e(p["sell_by"])}</td>'
            f'<td class="l"><b class="{"neg" if p["action"] != "HOLD" else "pos"}">{e(p["action"])}</b> <span class="mute">{e(p["why"])}</span></td></tr>'
            for p in r["positions"])
        parts.append('<div class="tbl"><table><tr><th>Ticker</th><th>Shares</th><th>Avg cost</th><th>Price</th><th>P&amp;L</th><th>%</th>'
                     f'<th>Stop</th><th>T1 / T2</th><th>Days</th><th>Sell by</th><th class="l">Action</th></tr>{rows}</table></div>')
    else:
        parts.append('<div class="card mute">No open positions. Log your fills below so the engine can track and alert you.</div>')

    if r.get("anomalies"):
        parts.append(_anomalies(r["anomalies"]))
    # ---- watch / extended / avoid
    parts.append(f'<h2>Details</h2><details class="sec" id="watch"><summary>Watchlist: buy only if the trigger happens ({len(r.get("watch", []))})</summary>'.replace("Watchlist: buy only if the trigger happens", "Next in line" if r.get("strategy") == "momentum" else "Watchlist: buy only if the trigger happens"))
    if r.get("watch"):
        parts.append(_simple_table(r["watch"], [("Ticker", "ticker"), ("Score", "score"), ("Price", "price"),
                                                ("Setup", "setup"), ("RSI", "rsi"), ("Trigger", "action")]))
    else:
        parts.append('<div class="card mute">Nothing on watch.</div>')
    if r.get("cheap"):
        parts.append('<details class="sec"><summary>Best under $40 (passed the fundamentals check)</summary>' + _simple_table(
            [{**c, "revenue_growth": f'{c["revenue_growth"] * 100:+.0f}%' if c.get("revenue_growth") is not None else "-",
              "fwd_pe": round(c["fwd_pe"], 1) if c.get("fwd_pe") else "-"} for c in r["cheap"]],
            [("Ticker", "ticker"), ("Price", "price"), ("Overall rank", "rank"), ("3-mo %", "ret63"), ("Fwd P/E", "fwd_pe"),
             ("Revenue growth", "revenue_growth")]) +
            '<p class="note">These only become orders if they climb into the top 3 overall. Cheap is not a reason to buy on its own.</p></details>')
    if r.get("extended"):
        parts.append('<p class="note"><b>Strong but stretched (do not chase):</b> ' +
                     "; ".join(f'{e(x["ticker"])}: {e(x["action"])}' for x in r["extended"]) + "</p>")
    if r.get("avoid"):
        parts.append('<p class="note"><b>Avoid today:</b> ' +
                     "; ".join(f'{e(x["ticker"])} ({e(x["why_not"])})' for x in r["avoid"][:8]) + "</p>")

    parts.append("</details>")
    # ---- macro
    parts.append('<details class="sec" id="macro"><summary>Macro and global read</summary><ul class="why">' +
                 "".join(f"<li>{e(n)}</li>" for n in r["macro_read"]) + "</ul>")
    if r.get("brief"):
        parts.append(f'<div class="card" style="margin-top:12px"><b>Analyst brief</b><div style="white-space:pre-wrap">{e(r["brief"])}</div></div>')
    mrows = "".join(f'<tr><td class="l">{e(m["label"])}</td><td>{m["last"]:,}</td><td>{pct(m["d1"], 2)}</td>'
                    f'<td>{pct(m["d5"])}</td><td>{pct(m["m1"])}</td></tr>' for m in r["macro"])
    parts.append(f'<div class="tbl" style="margin-top:12px"><table><tr><th class="l">Market</th><th>Last</th><th>1D</th><th>5D</th><th>1M</th></tr>{mrows}</table></div></details>')

    # ---- ranking
    parts.append(_ranking(r))

    if r.get("universe"):
        parts.append(_universe(r["universe"]))
    parts.append(_log_form(cfg))
    if r.get("replay"):
        parts.append(f'<details class="sec"><summary>Replay: what the engine said the last 10 mornings, and what happened</summary>{_replay(r["replay"])}</details>')
    if r.get("learned"):
        lr = "".join(f'<tr><td class="l">{e(x["factor"])}</td><td>{x["weight"]}%</td><td>{"-" if x["recent_ic"] is None else x["recent_ic"]}</td></tr>'
                     for x in r["learned"])
        parts.append('<details class="sec"><summary>What the model learned (updates daily)</summary><p class="note">Each factor is scored by how well it '
                     'predicted the next week of returns across the universe over the last ~60 days (IC: above 0 = it worked). '
                     'Weights shift toward what is working, half-anchored to risk-adjusted momentum.</p>'
                     f'<div class="tbl"><table><tr><th class="l">Signal</th><th>Weight now</th><th>Recent IC</th></tr>{lr}</table></div></details>')
    if r.get("research"):
        parts.append(f'<details class="sec"><summary>Strategy lab: rulebooks compared</summary>{_research(r["research"])}</details>')
    for title, body in (("You vs the system", _tracking(r)), ("Backtest: does this rulebook work?", _backtest(r.get("backtest") or {})),
                        ("How decisions are made", _method(cfg))):
        parts.append(f'<details class="sec"><summary>{title}</summary>{body}</details>')
    parts.append('<p class="note foot">Rules-based signals for personal use, not financial advice. '
                 'No strategy guarantees profits; every trade can lose money. Size positions so a stop-out never hurts.</p>')
    parts.append("</div></body></html>")
    return "\n".join(parts)


def _buy_card(b, rank=1):
    news = "".join(f'<li><a href="{e(n["url"])}" target="_blank" rel="noopener">{e(n["title"])}</a> '
                   f'<span class="mute">{e(n.get("source"))}</span></li>' for n in b.get("news", []) if n.get("url"))
    er = f' · earnings {e(b["next_earnings"])}' if b.get("next_earnings") else ""
    return f"""<div class="card order"><h3><span>#{rank} {'ADD TO' if b.get('kind') == 'add' else 'BUY'} {e(b['ticker'])} <span class="mute" style="font-weight:400;font-size:14px">{e(b['name'])}</span></span>
<span class="tag">{e(b['setup']).upper()} · score {b['score']}</span></h3>
<div style="font-size:16px">Buy <b>{b['shares']} shares</b> (~<b>${b['dollars']:,.0f}</b>) · limit <b>${b['limit']}</b> ·
target range <b class="pos">${b['t1']} – ${b['t2']}</b> (+{b['t1_pct']}% to +{b['t2_pct']}%) · stop <b class="neg">${b['stop']}</b> · {'hold until it drops out of the top 3 (' + e(b['sell_by']) + ')' if b['setup'] == 'momentum' else 'sell by <b>' + e(b['sell_by']) + '</b>'}</div>
<div class="note">Worst case if stopped: -${b['risk_dollars']:.0f}. Upside at top of target range: +${b['shares'] * (b['t2'] - b['entry']):.0f}.</div>
{_plan_grid(b)}
<b>Why</b><ul class="why">{''.join(f'<li>{e(x)}</li>' for x in b['reason'][:3])}</ul>
<div class="note">Momentum {b['momentum']} · RS {b['rs']} · Trend {b['trend']} · Fundamentals {b['fund']} · RSI {b['rsi']}{er}</div>
{f'<ul class="why news">{news}</ul>' if news else ''}</div>"""


def _simple_table(rows, cols):
    head = "".join(f'<th class="{"l" if i in (0, len(cols) - 1) else ""}">{c}</th>' for i, (c, _) in enumerate(cols))
    body = "".join("<tr>" + "".join(f'<td class="{"l" if i in (0, len(cols) - 1) else ""}">{e(x.get(k))}</td>'
                                    for i, (_, k) in enumerate(cols)) + "</tr>" for x in rows)
    return f'<div class="tbl"><table><tr>{head}</tr>{body}</table></div>'


def _log_form(cfg):
    repo = cfg["github_repo"]
    edit = f"https://github.com/{repo}/edit/main/habibi/trades.csv"
    issue = f"https://github.com/{repo}/issues/new?labels=trade&title="
    return f"""<details class="sec" id="log" open><summary>Log a trade you actually made</summary><div>
<form onsubmit="return mk(event)"><label>Date<input id="d" type="date" required></label>
<label>Ticker<input id="t" required placeholder="NVDA" style="text-transform:uppercase"></label>
<label>Side<select id="s"><option>BUY</option><option>SELL</option></select></label>
<label>Shares<input id="n" type="number" step="0.0001" required></label>
<label>Fill price (USD)<input id="p" type="number" step="0.0001" required></label>
<label>Note<input id="o" placeholder="write value for a quality-dip buy"></label><button>Create log line</button></form>
<div id="out" style="margin-top:12px;display:none"><div>1. Copy this line: <code id="line"></code> <button type="button" onclick="cp()">Copy</button></div>
<div style="margin-top:6px">2. <a id="ed" href="{e(edit)}" target="_blank">Open trades.csv on GitHub</a>, paste it as a new last line, then Commit.
The next engine run picks it up. <span class="mute">(Or send it to Claude in chat.)</span></div>
<div class="note" style="margin-top:6px">If Issues are enabled on the repo: <a id="is" target="_blank">submit as an issue</a> and the robot appends it for you.</div></div></div>
<script>
document.getElementById('d').valueAsDate=new Date();
function mk(ev){{ev.preventDefault();const v=id=>document.getElementById(id).value.trim();
const l=[v('d'),v('t').toUpperCase(),v('s'),v('n'),v('p'),0,v('o').replace(/,/g,' ')].join(',');
document.getElementById('line').textContent=l;document.getElementById('out').style.display='block';
document.getElementById('is').href={json.dumps(issue)}+encodeURIComponent('TRADE '+l)+'&body='+encodeURIComponent(l);return false}}
function cp(){{navigator.clipboard&&navigator.clipboard.writeText(document.getElementById('line').textContent)}}
</script></details>"""


def _scoreboard(r):
    pa = (r.get("paper") or {}).get("account")
    if not pa:
        return ""
    you, sysr = r["account"]["return_pct"], pa["return_pct"]
    lead = "tied" if abs(you - sysr) < 0.05 else ("you lead" if you > sysr else "system leads")
    def rec(x):
        x = x or {}
        return f'{x.get("wins", 0)}W-{x.get("losses", 0)}L' + (f' ({x["win_rate"]:.0f}%)' if x.get("win_rate") is not None else "")
    bm = (r.get("benchmark") or {}).get("spy_return_pct")
    mkt = f' · market (S&amp;P 500) {pct(bm, 1)}' if bm is not None else ""
    return (f'<div class="card kpi"><div class="l">You vs system vs market</div><div class="v">{pct(you, 1)} <span class="mute" style="font-size:15px">vs</span> {pct(sysr, 1)}</div>'
            f'<div class="sub">{lead}{mkt} · you {rec(r.get("record"))} · system {rec((r.get("paper") or {}).get("record"))}</div></div>')


def _tracking(r):
    pa = r.get("paper") or {}
    if pa.get("account"):
        rows = "".join(f'<tr><td><b>{e(p["ticker"])}</b></td><td>{p["shares"]}</td><td>${p["avg_cost"]}</td><td>${p["price"]}</td>'
                       f'<td>{money(p["pnl"])}</td><td>{pct(p["pnl_pct"])}</td><td class="l">{e(p["action"])}</td></tr>' for p in pa["positions"])
        closed = pa.get("closed") or []
        a = pa["account"]
        out = [f'<div class="grid"><div class="card kpi"><div class="l">Your account</div><div class="v">{pct(r["account"]["return_pct"], 2)}</div>'
               f'<div class="sub">${r["account"]["equity"]:,.2f}</div></div><div class="card kpi"><div class="l">System paper account</div>'
               f'<div class="v">{pct(a["return_pct"], 2)}</div><div class="sub">${a["equity"]:,.2f} · realized {money(a["realized"])}</div></div></div>'
               + _record_table(r) +
               '<p class="note">The system starts with the same capital and auto-executes every order it gives you: buys at the limit price, '
               'sells when the alert fires. Only your logged trades count for you.</p>']
        if rows:
            out.append('<div class="tbl"><table><tr><th>System holds</th><th>Shares</th><th>Cost</th><th>Price</th><th>P&amp;L</th><th>%</th>'
                       f'<th class="l">Status</th></tr>{rows}</table></div>')
        if closed:
            out.append('<h2>System closed trades</h2>' + _simple_table(closed[-15:], [("Date", "date"), ("Ticker", "ticker"), ("Shares", "shares"),
                                                                                      ("Sold at", "price"), ("Cost", "avg_cost"), ("P&L $", "pnl"), ("P&L %", "pnl_pct")]))
        if r.get("closed"):
            out.append('<h2>Your closed trades</h2>' + _simple_table(r["closed"], [("Date", "date"), ("Ticker", "ticker"), ("Shares", "shares"),
                                                                                   ("Sold at", "price"), ("Avg cost", "avg_cost"), ("P&L $", "pnl"), ("P&L %", "pnl_pct")]))
        return "".join(out)
    sp = r.get("system_paper") or {}
    closed = r.get("closed") or []
    you = r["account"]["return_pct"]
    out = [f'<h2 id="track">You vs the system</h2><div class="grid">'
           f'<div class="card kpi"><div class="l">Your account</div><div class="v">{pct(you, 2)}</div></div>'
           f'<div class="card kpi"><div class="l">System paper (all its buys)</div><div class="v">{pct(sp.get("return_pct"), 2)}</div>'
           f'<div class="sub">{len(sp.get("trades", []))} signals since {e(r["config"]["start_date"])}</div></div></div>']
    if closed:
        out.append('<h2>Your closed trades</h2>' + _simple_table(closed, [("Date", "date"), ("Ticker", "ticker"), ("Shares", "shares"),
                                                                           ("Sold at", "price"), ("Avg cost", "avg_cost"), ("P&L $", "pnl"), ("P&L %", "pnl_pct")]))
    if sp.get("trades"):
        out.append('<h2>System picks (paper)</h2>' + _simple_table(sp["trades"][-20:], [
            ("Date", "date"), ("Ticker", "ticker"), ("Entry", "entry"), ("Status", "status"),
            ("Exit", "exit_price"), ("Why", "exit_reason"), ("P&L $", "pnl")]))
    missed = [p for p in r.get("positions", []) if p.get("system_pick") and p.get("plan_entry")]
    if missed:
        out.append('<p class="note">Fill quality vs plan: ' + "; ".join(
            f'{e(p["ticker"])} paid ${p["avg_cost"]} vs plan ${p["plan_entry"]} ({(p["avg_cost"] / p["plan_entry"] - 1) * 100:+.2f}%)'
            for p in missed) + "</p>")
    return "".join(out)


def _backtest(bt):
    if not bt.get("n"):
        return '<h2 id="backtest">Backtest</h2><div class="card mute">Backtest not available yet.</div>'
    setups = "; ".join(f'{k}: {v["n"]} trades, {v["win_rate"]}% win, {v["avg_r"]}R avg' for k, v in bt["by_setup"].items())
    return f"""<h2 id="backtest">Backtest of these exact rules ({e(bt['from'])} to {e(bt['to'])})</h2><div class="grid">
<div class="card kpi"><div class="l">Trades</div><div class="v">{bt['n']}</div><div class="sub">avg {bt['avg_days']} days held</div></div>
<div class="card kpi"><div class="l">Win rate</div><div class="v">{bt['win_rate']}%</div><div class="sub">avg win {bt['avg_win_pct']}% · loss {bt['avg_loss_pct']}%</div></div>
<div class="card kpi"><div class="l">Expectancy</div><div class="v">{bt['avg_r']}R</div><div class="sub">per trade, in units of risk</div></div>
<div class="card kpi"><div class="l">Max drawdown</div><div class="v">{bt['max_drawdown_pct']}%</div><div class="sub">total {bt['total_return_pct']:+}%</div></div>
<div class="card kpi"><div class="l">Odds of +20% in 5 weeks</div><div class="v">{bt.get('p_25d_gain_20pct')}%</div><div class="sub">+10%: {bt.get('p_25d_gain_10pct')}% · loss: {bt.get('p_25d_loss')}%</div></div>
</div><p class="note">{e(setups)}. Median 5-week return {bt.get('median_25d_pct')}%. Caveats: uses today's stock list (survivorship bias), no historical
earnings filter, fills at signal-day close. Treat as a sanity check, not a promise. Refreshed weekly ({e(bt.get('run_date'))}).</p>"""


def _method(cfg):
    if cfg.get("strategy") == "momentum":
        return f"""<ol class="why">
<li><b>Market light</b>: S&amp;P 500 vs its 50/200-day averages + VIX. RED = sell rotation holdings to cash, no buys.</li>
<li><b>Universe filters</b>: price &gt; ${cfg['min_price']}, &gt;${cfg['min_dollar_volume'] / 1e6:.0f}M traded daily, above the 200-day average, RSI below 80.</li>
<li><b>Rank</b>: risk-adjusted momentum = (50% 6-month + 30% 3-month + 20% 1-month return) / daily volatility (ATR %). Rewards steady winners over lottery tickets.</li>
<li><b>Every Monday</b>: hold the top {cfg['max_positions']} in equal dollar amounts. Anything that falls out of the top {cfg['max_positions']} is sold and replaced. No buys within 3 days of earnings.</li>
<li><b>Every day</b>: {cfg.get('momentum_stop_pct', 10)}% hard stop per stock (checked 4x a day). Account down {cfg['max_drawdown_halt_pct']}% = no new buys; down {cfg['max_drawdown_liquidate_pct']}% = everything to cash.</li>
<li><b>Why this rulebook</b>: in the 2-year portfolio simulation it beat every swing variant and QQQ in both halves of history. The cost is big swings: without the account stop its worst drop was about 37%. Details in the Strategy lab.</li></ol>"""
    return f"""<h2 id="method">How decisions are made</h2><div class="card"><ol class="why">
<li><b>Market light</b>: S&amp;P 500 vs its 50/200-day averages + VIX. GREEN = up to {cfg['max_positions']} positions at full risk; YELLOW = half risk, top grades only; RED = no buys.</li>
<li><b>Filters</b>: price &gt; ${cfg['min_price']}, &gt;${cfg['min_dollar_volume'] / 1e6:.0f}M traded daily, above the 200-day average. No penny stocks, no downtrends.</li>
<li><b>Score 0-100</b> (quant multi-factor, ranked across ~90 names): momentum 30% (6/3/1-month), relative strength vs S&amp;P 15%, trend quality 20%,
entry setup 25%, fundamentals 10% (growth, margins, forward P/E vs growth), ±5 for leading/lagging sector.</li>
<li><b>Setups</b>: PULLBACK = dip to the 20-day EMA in an uptrend that bounces green (RSI 35-58). BREAKOUT = new 20-day high on ≥1.4x volume. Stretched stocks (&gt;3 ATR above EMA or RSI &gt; 76) are never chased.</li>
<li><b>BUY</b> = score ≥ {cfg['buy_score_threshold']} + setup triggered today + no earnings inside the hold window + slot free (max {cfg['max_per_sector']} per sector).</li>
<li><b>Exits</b>: stop = recent swing low or 1-2 ATR (never more than 8%). Sell half at 1.5x risk and move the stop to breakeven, sell the rest at 3x risk or on the trailing stop.
Time stop after {cfg['hold_days']['pullback']} days (pullback) / {cfg['hold_days']['breakout']} (breakout). Always out before earnings.</li>
<li><b>Sizing</b>: each trade risks {cfg['risk_per_trade_pct']}% of the account (~${cfg['starting_capital_usd'] * cfg['risk_per_trade_pct'] / 100:.0f}); max {cfg['max_position_pct']}% in one stock.
Account down {cfg['max_drawdown_halt_pct']}% = stop buying; down {cfg['max_drawdown_liquidate_pct']}% = go to cash.</li></ol></div>"""


def _headline(r):
    sells = [f'{a["action"].lower()} {a["ticker"]}' for a in r["alerts"]]
    buys = [f'buy {b["ticker"]}' for b in r.get("buys", [])]
    holds = [p["ticker"] for p in r.get("positions", []) if p.get("action") == "HOLD"]
    bits = sells + buys
    if holds:
        bits.append("hold " + ", ".join(holds))
    text = ", ".join(bits)
    return (text[0].upper() + text[1:] + ".") if bits else "Nothing to do. Stay in cash and check back tomorrow."


def _replay(rp):
    rows = []
    for d in reversed(rp["days"]):
        if not d["picks"]:
            rows.append(f'<tr><td>{e(d["date"])}</td><td class="l">{e(d["regime"])}</td><td class="l mute" colspan="5">no buys (cash)</td></tr>')
        for p in d["picks"]:
            if not p.get("filled"):
                res, pnl = e(p.get("note")), "-"
            else:
                res = (f'{e(p["exit_reason"])} {e(p["exit_date"])} @ ${p["exit_price"]}' if p["status"] == "closed"
                       else f'still open @ ${p["last"]}')
                pnl = f'{money(p["pnl"])} ({pct(p["pnl_pct"])})'
            rows.append(f'<tr><td>{e(d["date"])}</td><td class="l">{e(d["regime"])}</td><td><b>{e(p["ticker"])}</b></td>'
                        f'<td>{p["shares"]} @ ${p.get("fill", p["limit"])}</td><td>${p["t1"]} – ${p["t2"]}</td><td class="l">{res}</td><td>{pnl}</td></tr>')
    return (f'<p class="note">{rp["n_picks"]} picks, {rp["n_filled"]} filled, {rp["n_winners"]} winners, '
            f'P&amp;L if followed {money(rp["pnl"])}. {rp["empty_days"]} of {len(rp["days"])} days had no buys. '
            'The engine only saw data up to the prior close each morning.</p>'
            '<div class="tbl"><table><tr><th>Day</th><th class="l">Market</th><th>Pick</th><th>Bought</th><th>Target range</th>'
            f'<th class="l">Outcome</th><th>P&amp;L</th></tr>{"".join(rows)}</table></div>')


def _research(rs):
    rows = []
    for name, v in rs["results"].items():
        f, h1, h2 = v.get("full", {}), v.get("half1", {}), v.get("half2", {})
        rows.append(f'<tr><td class="l">{e(name)}</td><td>{pct(f.get("total_pct"))}</td><td>{pct(h1.get("total_pct"))}</td>'
                    f'<td>{pct(h2.get("total_pct"))}</td><td>{f.get("max_dd_pct")}%</td><td>{f.get("trades")}</td>'
                    f'<td>{f.get("win_rate") if f.get("win_rate") is not None else "-"}</td><td>{f.get("p25_20")}%</td><td>{f.get("p25_loss")}%</td></tr>')
    p = rs["periods"]
    return (f'<p class="note">Portfolio simulation with real limits. Full {e(p["full"][0])} to {e(p["full"][1])}; each half tested separately. '
            '"+20% odds" = share of 5-week windows that gained 20%+.</p><div class="tbl"><table><tr><th class="l">Rulebook</th><th>Full</th>'
            f'<th>Half 1</th><th>Half 2</th><th>Max DD</th><th>Trades</th><th>Win %</th><th>+20% odds</th><th>Loss odds</th></tr>{"".join(rows)}</table></div>')


def _plan_grid(b):
    if b["setup"] == "momentum":
        cells = [("Entry", f"${b['entry']}", ""), ("Hard stop", f"<b class=neg>${b['stop']}</b>", f"{b['stop_pct']}%"),
                 ("Target (typical move)", f"<b class=pos>${b['t1']}</b>", f"+{b['t1_pct']}% in 1–2 wks"),
                 ("Target (strong move)", f"<b class=pos>${b['t2']}</b>", f"+{b['t2_pct']}% in 1–2 wks"),
                 ("Review date", f"<b>{e(b['sell_by'].replace('reviewed ', ''))}</b>", "keep + top up, or sell")]
    else:
        cells = [("Entry", f"${b['entry']}", ""), ("Stop-loss", f"<b class=neg>${b['stop']}</b>", f"{b['stop_pct']}%"),
                 ("Target 1 (sell ½)", f"<b class=pos>${b['t1']}</b>", f"+{b['t1_pct']}%"),
                 ("Target 2 (sell rest)", f"<b class=pos>${b['t2']}</b>", f"+{b['t2_pct']}%"),
                 ("Hold max", f"<b>{b['hold_days']} days</b>", f"sell by {e(b['sell_by'])}")]
    return '<div class="plan">' + "".join(f"<div><span>{k}</span><b>{v}</b>{sub}</div>" for k, v, sub in cells) + "</div>"


def _record_table(r):
    rows = []
    for who, x in (("You", r.get("record")), ("System", (r.get("paper") or {}).get("record"))):
        x = x or {}
        rows.append(f'<tr><td class="l"><b>{who}</b></td><td>{x.get("trades", 0)}</td><td>{x.get("wins", 0)}</td><td>{x.get("losses", 0)}</td>'
                    f'<td>{"-" if x.get("win_rate") is None else str(x["win_rate"]) + "%"}</td><td>{pct(x.get("avg_win_pct"))}</td>'
                    f'<td>{pct(x.get("avg_loss_pct"))}</td><td>{money(x.get("net"))}</td></tr>')
    return ('<div class="tbl" style="margin-top:12px"><table><tr><th class="l">Win/loss</th><th>Closed</th><th>Wins</th><th>Losses</th>'
            f'<th>Win rate</th><th>Avg win</th><th>Avg loss</th><th>Net realized</th></tr>{"".join(rows)}</table></div>')


def _ranking(r):
    buys = {b["ticker"]: b for b in r.get("buys", [])}
    held = {p["ticker"] for p in r.get("positions", [])}
    nxt = {w["ticker"] for w in r.get("watch", [])}
    review = next((b["sell_by"].replace("reviewed ", "") for b in r.get("buys", []) if b.get("sell_by", "").startswith("reviewed")), "next Monday")
    rows = []
    for x in r.get("ranking", []):
        t = x["ticker"]
        if t in buys:
            st = '<span class="st buy">BUY TODAY</span>'
        elif t in held:
            st = '<span class="st hold">HOLDING</span>'
        elif t in nxt:
            st = '<span class="st next">NEXT IN LINE</span>'
        else:
            st = '<span class="mute">-</span>'
        lo, hi = x.get("range_lo"), x.get("range_hi")
        rng = f'${lo} – ${hi}<div class="note">+{x["range_lo_pct"]}% to +{x["range_hi_pct"]}%</div>' if lo else "-"
        an = (f'${x["analyst_target"]}<div class="note">{"+" if x["analyst_upside"] > 0 else ""}{x["analyst_upside"]}%</div>'
              if x.get("analyst_target") else "-")
        rows.append(f'<tr><td class="stick l"><b>{x.get("rank", "")}. {e(t)}</b><div class="note">{e(x.get("name", ""))[:22]}</div></td>'
                    f'<td class="l">{st}</td><td>${x["price"]}</td><td>{pct(x["ret21"])}</td><td>{pct(x["ret63"])}</td>'
                    f'<td>{rng}</td><td>{an}</td><td>{"-" if not x["fwd_pe"] else round(x["fwd_pe"], 1)}</td>'
                    f'<td>{e(x["next_earnings"] or "-")}</td></tr>')
    return ('<details class="sec" id="ranking"><summary>Full ranking (top 40, best first)</summary>'
            '<p class="note"><b>Past 1M / Past 3M</b> = how much the stock already moved (history, not a forecast). '
            f'<b>Target range</b> = a typical to strong move over the next 1–2 weeks, based on how much the stock normally swings; judge it at the '
            f'weekly review on <b>{e(review)}</b>. <b>Analyst target</b> = Wall Street consensus 12-month price. Only the top 3 are bought; '
            '"Next in line" names replace a holding that drops out.</p>'
            '<div class="tbl"><table><tr><th class="stick l">Rank · Ticker</th><th class="l">Status</th><th>Price</th><th>Past 1M</th><th>Past 3M</th>'
            '<th>Target range (1–2 wk)</th><th>Analyst target (12-mo)</th><th>Fwd P/E</th><th>Earnings</th></tr>'
            f'{"".join(rows)}</table></div></details>')


def _universe(rows):
    body = "".join(
        f'<tr data-t="{e(x["ticker"])} {e(x["name"]).lower()}"><td class="stick l"><b>{e(x["ticker"])}</b><div class="note">{e(x["name"])[:22]}</div></td>'
        f'<td class="l">{e(x["status"])}</td><td>${x["price"]}</td><td>{pct(x["ret21"])}</td><td>{pct(x["ret63"])}</td><td>{pct(x["ret126"])}</td>'
        f'<td>{x["rsi"]}</td><td class="l">{e(x["gate"])}</td><td>{"-" if not x["fwd_pe"] else round(x["fwd_pe"], 1)}</td>'
        f'<td>{"-" if not x["analyst_target"] else "$" + str(round(x["analyst_target"], 2))}</td></tr>' for x in rows)
    return ('<details class="sec" id="lookup"><summary>Look up any stock (all ' + str(len(rows)) + ' tracked)</summary>'
            '<input id="q" placeholder="Type a ticker or name, e.g. AKAM" oninput="flt()" style="margin-bottom:10px">'
            '<div class="tbl"><table id="ut"><tr><th class="stick l">Ticker</th><th class="l">Rank / status</th><th>Price</th><th>Past 1M</th>'
            '<th>Past 3M</th><th>Past 6M</th><th>RSI</th><th class="l">Fundamentals</th><th>Fwd P/E</th><th>Analyst target</th></tr>'
            f'{body}</table></div><p class="note">Only the top 3 ranked names are bought. "Excluded" names cannot be bought while that condition holds.</p>'
            '<script>function flt(){const q=document.getElementById("q").value.trim().toLowerCase();'
            'document.querySelectorAll("#ut tr[data-t]").forEach(r=>{r.style.display=!q||r.dataset.t.toLowerCase().includes(q)?"":"none"})}</script></details>')


def _analyst(a):
    cautions = "".join(f'<li><b>{e(c.get("ticker"))}</b>: {e(c.get("why"))}</li>' for c in a.get("cautions", []))
    return (f'<div class="card" style="margin-top:12px"><b>Analyst note</b> <span class="note">({e(a.get("date"))}, written by Claude after reading the news and today\'s numbers)</span>'
            f'<div style="white-space:pre-wrap;margin-top:6px">{e(a.get("text"))}</div>'
            + (f'<div style="margin-top:8px"><b class="neg">Caution flags</b><ul class="why">{cautions}</ul></div>' if cautions else "") + '</div>')


def _anomalies(an):
    flags = an.get("flags") or []
    rows = []
    for f in flags[:12]:
        vd = f.get("verdict") or "too few cases"
        cls = {"caution": "caution", "positive": "positive", "neutral": "neutral"}.get(vd, "few")
        hist = (f'After this signal over the past year ({f["n"]} cases): avg {f["avg_pct"]:+.2f}% over the next 5 days, '
                f'{f["down_pct"]:.0f}% fell; {f["edge_pct"]:+.2f}% vs a normal day.') if f.get("avg_pct") is not None else \
               f'Not enough past cases ({f.get("n") or 0}) to judge.'
        rows.append(f'<div class="flag"><span class="vd {cls}">{e(vd.upper())}</span><div><b>{e(f["ticker"])}</b>'
                    f'{" <span class=tag>you hold</span>" if f.get("held") else ""} {e(f["label"])} '
                    f'<span class="mute">({pct(f.get("day_pct"), 1)} today)</span><div class="note">{e(hist)}</div></div></div>')
    trends = an.get("rank_trends") or []
    trow = "".join(
        f'<tr><td class="l"><b>{e(t["ticker"])}</b>{" (held)" if t["held"] else ""}</td><td>#{t["rank"]}</td>'
        f'<td>{"▲" if t["change"] > 0 else "▼" if t["change"] < 0 else "="} {abs(t["change"])}</td>'
        f'<td class="l mute">{" → ".join("#" + str(x) for x in t["path"][-6:])}</td>'
        f'<td class="l">{"<b class=neg>likely sold at Monday review</b>" if t["warning"] else ""}</td></tr>' for t in trends[:10])
    held_flags = [f for f in flags if f.get("held")]
    summary = (f'{len(flags)} flag(s) today' + (f', {len(held_flags)} on stocks you hold' if held_flags else '')) if flags else "Nothing unusual today."
    conc = f'<p class="note"><b class="neg">Concentration:</b> {e(an["concentration"])}</p>' if an.get("concentration") else ""
    return (f'<details class="sec" id="unusual" {"open" if held_flags or an.get("concentration") else ""}><summary>Unusual activity &amp; rank trends ({e(summary)})</summary>'
            '<p class="note">Flags are learned, not guessed: each signal type was tested across the whole universe over the past year, and '
            'the verdict comes from what stocks actually did in the 5 days after it fired.</p>'
            + conc + ("".join(rows) if rows else '<div class="mute">No unusual moves on holdings or top-ranked stocks.</div>')
            + (f'<div class="tbl" style="margin-top:12px"><table><tr><th class="l">Rank trend (learning model)</th><th>Now</th><th>5-day change</th>'
               f'<th class="l">Path</th><th class="l"></th></tr>{trow}</table></div>' if trow else "")
            + '</details>')


# ====================================================================== growth engine dashboard
GROWTH_CSS = """
.sleeve{display:flex;height:14px;border-radius:99px;overflow:hidden;background:var(--chip);margin:10px 0 6px}
.sleeve i{display:block;height:100%}.s-core{background:#6366f1}.s-act{background:#0f7b4a}.s-val{background:#d97706}.s-own{background:#0ea5e9}.s-cash{background:#c9c6bb}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--mute)}.legend b{color:var(--ink)}
.sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.hold{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.hc h3{margin:0;font-size:17px;display:flex;justify-content:space-between;gap:8px}
.hc .row{display:flex;justify-content:space-between;font-size:13px;padding:3px 0;border-bottom:1px dashed var(--line)}
.hc .row:last-of-type{border-bottom:0}.hc .row span:first-child{color:var(--mute)}
.split{font-size:12px;margin-top:8px;padding:8px;border-radius:8px;background:var(--chip)}
.heat td.h{font-weight:600}.lesson{border-left:4px solid var(--acc)}
.chk{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
.sleeve{height:16px;gap:2px;background:transparent}.sleeve i:first-child{border-radius:99px 0 0 99px}.sleeve i:last-child{border-radius:0 99px 99px 0}
.hc{display:flex;flex-direction:column;position:relative;overflow:hidden;padding-top:19px}
.hc::before{content:"";position:absolute;inset:0 0 auto 0;height:3px;background:var(--line)}
.hc.up::before{background:var(--buy)}.hc.down::before{background:var(--sell)}
.hc h3{align-items:center}.hc .big{font-size:24px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;margin:4px 0 8px}
.hc .big small{font-size:13px;font-weight:600;margin-left:8px}.hc .big .note{font-size:11px;font-weight:400;letter-spacing:0;margin-top:-2px}
.hc .row{gap:12px;padding:5px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}
.hc .split{background:var(--bg);border:1px solid var(--line);border-radius:10px}
.tag.t-core{background:var(--acc-bg);color:var(--acc)}.tag.t-dip{background:var(--warn-bg);color:var(--warn)}
.tag.t-hold{background:var(--buy-bg);color:var(--buy)}.tag.t-sell{background:var(--sell);color:#fff}.tag.t-notice{background:var(--warn);color:#fff}
.lesson{border-left:4px solid var(--acc);background:linear-gradient(90deg,var(--acc-bg),var(--card) 70%)}
.heat th{position:sticky;top:0}
.hold{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}.hc .row span:first-child{white-space:nowrap}.hc .row span:last-child{text-align:right}
"""


def _heat_cell(x):
    if x is None:
        return "<td>-</td>"
    a = min(abs(x) / 8, 1)
    col = f"rgba(22,163,74,{0.12 + 0.5 * a:.2f})" if x > 0 else f"rgba(220,38,38,{0.12 + 0.5 * a:.2f})"
    return f'<td class="h" style="background:{col}">{x:+.1f}%</td>'


def _holding_card(p):
    split = p.get("split") or {}
    act = p.get("action", "HOLD")
    cls = "sell" if act.startswith("SELL") else ""
    sl = ""
    if split:
        sl = (f'<div class="split"><b>Last session {split["day_pct"]:+.1f}%</b> = market {split["day_market_pct"]:+.1f}% '
              f'(beta {split["beta"]}) + stock-specific {split["day_specific_pct"]:+.1f}%. '
              f'This week {split["week_pct"]:+.1f}% (market {split["week_market_pct"]:+.1f}%). '
              f'<b>{e(split["verdict"]).capitalize()}.</b></div>')
    shares = f'{p["shares"]}' + (f' ({p["cdr_units"]} CDRs)' if p.get("cdr_units") else "")
    rows = [("Shares", shares), ("Avg cost → now", f'${p["avg_cost"]} → ${p["price"]}'),
            ("P&amp;L", f'{money(p["pnl"])} ({pct(p["pnl_pct"])})')]
    if p.get("sleeve") != "core":
        rows += [("Emergency stop", f'${p["active_stop"]}' if p.get("active_stop") else "-"),
                 ("Take half at", f'${p["t1"]}' if p.get("t1") else "-"),
                 ("CAD-hedged CDR", "yes" if p.get("cdr") else "no")]
    body = "".join(f'<div class="row"><span>{k}</span><span>{v}</span></div>' for k, v in rows)
    tag = ("CORE" if p.get("sleeve") == "core" else ("ON NOTICE" if p.get("on_notice") else
           ("QUALITY DIP" if p.get("sleeve") == "value" and act == "HOLD" else e(act))))
    if p.get("data_warning"):
        sl += f'<div class="split neg"><b>Data warning:</b> {e(p["data_warning"])}</div>'
    tcls = ("t-sell" if cls else "t-core" if p.get("sleeve") == "core" else "t-notice" if p.get("on_notice") else
            "t-dip" if p.get("sleeve") == "value" else "t-hold")
    trend = "up" if (p.get("pnl") or 0) > 0 else "down" if (p.get("pnl") or 0) < 0 else ""
    val = (p.get("shares") or 0) * (p.get("price") or 0)
    big = f'<div class="big">${val:,.2f}<small>{pct(p.get("pnl_pct"))}</small><div class="note">position value · P&amp;L since entry</div></div>' if val else ""
    return (f'<div class="card hc {trend} {"order " + cls if cls else ""}"><h3><span>{e(p["ticker"])}</span><span class="tag {tcls}">{tag}</span></h3>'
            f'{big}{body}<div class="note" style="margin-top:6px">{e(p.get("why"))}</div>{sl}</div>')


def _growth_order(b, i):
    news = "".join(f'<li><a href="{e(n["url"])}" target="_blank" rel="noopener">{e(n["title"])}</a></li>'
                   for n in b.get("news", []) if n.get("url"))
    head = ("CORE: " if b.get("kind", "").startswith("core") else
            "QUALITY DIP: " if b.get("kind", "").startswith("value") else "")
    cells = [("Buy", f'<b>{b["shares"]} sh</b>', f'~${b["dollars"]:,.0f}'), ("Limit", f'<b>${b["limit"]}</b>', "skip if it opens above")]
    if b.get("stop"):
        cells.append(("Emergency stop", f'<b class=neg>${b["stop"]}</b>', f'{b["stop_pct"]}%'))
    if b.get("target"):
        cells.append(("Take half at", f'<b class=pos>${b["target"]}</b>', f'+{b["target_pct"]}%'))
    if b.get("weekly_move_pct"):
        cells.append(("Normal week", f'<b>±{b["weekly_move_pct"]}%</b>', "expect this much noise"))
    if b.get("peg") is not None and b.get("kind", "").startswith("value"):
        cells.append(("Value", f'<b>PEG {b["peg"]}</b>', f'{abs(b.get("off_high_pct") or 0):.0f}% below its high' if b.get("off_high_pct") else "second half"))
    if b.get("pct_below_high") is not None:
        cells.append(("52-week high", f'<b class={"neg" if b.get("near_high") else ""}>{b["pct_below_high"]:.1f}% below</b>',
                      "near the high: warning only" if b.get("near_high") else "room below the high"))
    if b.get("quality") is not None and not b.get("etf"):
        cells.append(("Business quality", f'<b>{b["quality"]}/100</b>', "growth, margins, valuation"))
    grid = '<div class="plan">' + "".join(f"<div><span>{k}</span><b>{v}</b>{s}</div>" for k, v, s in cells) + "</div>"
    extra = []
    if b.get("cdr"):
        extra.append("CDR available")
    if b.get("next_earnings"):
        extra.append(f'earnings {e(b["next_earnings"])}')
    flag = ('<span class="tag" style="background:var(--warn-bg);border-color:var(--warn)">⚠ near 52-week high</span>'
            if b.get("near_high") else "")
    return (f'<div class="card order{" warn" if b.get("near_high") else ""}"><h3><span>#{i} {head}BUY {e(b["ticker"])} <span class="mute" style="font-weight:400;font-size:14px">'
            f'{e(b.get("name"))}</span></span><span class="tag">{e(b.get("sector"))}{" · rank #" + str(b["rank"]) if b.get("rank") else ""}</span>{flag}</h3>'
            + grid + '<b>Why</b><ul class="why">' + "".join(f"<li>{e(x)}</li>" for x in b.get("reason", [])[:4]) + '</ul>'
            + ("<div class=note>" + " · ".join(extra) + "</div>" if extra else "")
            + (f'<ul class="why news">{news}</ul>' if news else "") + '</div>')


def _tracker_card(t):
    """Paper-tracked index mix vs VOO (habibi/tracker.py). No money involved."""
    if not t:
        return ""
    mix = " / ".join(f"{e(k)} {v}%" for k, v in t["mix"].items())
    cls = {"stop": "sell", "review": "warn"}.get(t["status"], "")
    if t["status"] == "waiting":
        body = f'<div class="sub">{e(t["message"])}</div>'
    else:
        body = (f'<div class="v">{pct(t["mix_return_pct"], 1)} <span class="mute" style="font-size:15px">vs</span> '
                f'{pct(t["bench_return_pct"], 1)}</div><div class="sub">mix vs {e(t["bench"])} alone since {e(t["start"])} · '
                f'gap {t["gap_pts"]:+.1f} points · as of {e(t["as_of"])}</div><div class="note">{e(t["message"])}</div>')
    return (f'<div class="card kpi {cls}" style="margin-top:12px"><div class="l">Paper test: {mix} (no money)</div>{body}'
            f'<div class="note">Why: in the 2018-2026 test this mix beat {e(t["bench"])} in about two thirds of 3-year stretches '
            f'and trailed by at most 1.6 points a year, '
            f'but many ideas were tried on those years, so it has to prove itself live first. '
            f'Stop rule, set in advance: after {t["review_after_months"]} months, drop it if it trails by more than '
            f'{t["stop_gap_pct"]} points.</div></div>')


def render_growth(r):
    cfg = r["config"]
    acct, reg = r["account"], r["regime"]
    ph = r.get("phase") or {}
    sl = r.get("sleeves") or {}
    pa = (r.get("paper") or {}).get("account") or {}
    bm = (r.get("benchmark") or {}).get("spy_return_pct")
    core_pct, act_pct, cash_pct = (sl.get("core", {}).get("pct", 0), sl.get("active", {}).get("pct", 0),
                                   sl.get("cash", {}).get("pct", 0))
    val_pct, val_tgt = sl.get("value", {}).get("pct", 0), sl.get("value", {}).get("target_pct", 0)
    own_pct, own_n = sl.get("own", {}).get("pct", 0), sl.get("own", {}).get("n", 0)
    out = [f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Habibi Wealth Management</title>
<style>{CSS}{GROWTH_CSS}</style></head><body><div class="wrap">
<header><div><h1><span class="mark">H</span>Habibi Wealth Management</h1><div class="sub">Updated {e(r['generated_at'])} · weekly review Mondays · plans Mon/Wed/Fri 9:00 ET · midday alert check</div></div>
<div class="light"><span class="dot {e(reg['light'])}"></span>Market {e(reg['light'])}</div></header>
<nav><a href="#orders">This week</a><a href="#holdings">Holdings</a><a href="#reentry">Re-entry</a><a href="#macro">Macro &amp; sectors</a><a href="#learn">Learn</a><a href="#log">Log a trade</a></nav>
<div class="grid">
<div class="card kpi"><div class="l">Account value</div><div class="v">${acct['equity']:,.2f}</div><div class="sub">cash ${acct['cash']:,.2f}</div></div>
<div class="card kpi"><div class="l">Since the new plan ({e(ph.get('start'))})</div><div class="v">{pct(ph.get('return_pct'), 2)}</div>
<div class="sub">S&amp;P 500 {pct(ph.get('spy_return_pct'), 1)} · started at ${ph.get('start_equity', 0):,.0f}</div></div>
<div class="card kpi"><div class="l">You vs system vs market (since {e(cfg['phase_start'])})</div><div class="v">{pct(ph.get('return_pct'), 1)} <span class="mute" style="font-size:15px">vs</span> {pct(pa.get('return_pct'), 1)}</div>
<div class="sub">S&amp;P 500 {pct(ph.get('spy_return_pct'), 1)} · system = paper account on the same rules, same start · all-time since {e(cfg['start_date'])}: you {pct(acct['return_pct'], 1)}, S&amp;P 500 {pct(bm, 1)}</div></div>
</div>
<div class="card" style="margin-top:12px"><b>Where the money is</b> <span class="note">(target {cfg['core']['pct']}% index core / {(cfg.get('growth') or {}).get('pct', 100 - cfg['core']['pct'] - val_tgt)}% weekly picks / {val_tgt}% quality dips; the rest is your own picks)</span>
<div class="sleeve"><i class="s-core" style="width:{core_pct}%"></i><i class="s-act" style="width:{act_pct}%"></i><i class="s-val" style="width:{val_pct}%"></i><i class="s-own" style="width:{own_pct}%"></i><i class="s-cash" style="width:{cash_pct}%"></i></div>
<div class="legend"><span><i class="sw s-core"></i>Core {e(cfg['core']['ticker'])} <b>{core_pct}%</b></span><span><i class="sw s-act"></i>Active picks <b>{act_pct}%</b>
({sl.get('active', {}).get('n', 0)} holdings)</span><span><i class="sw s-val"></i>Quality dips <b>{val_pct}%</b> ({sl.get('value', {}).get('n', 0)})</span>{f'<span><i class="sw s-own"></i>Your own picks <b>{own_pct}%</b> ({own_n})</span>' if own_n else ''}<span><i class="sw s-cash"></i>Cash <b>{cash_pct}%</b></span>
<span>{'Cash deployment starts at the first weekly review' if r.get('preview') else 'Cash deployment: batch ' + str((r.get('deploy') or {}).get('batches_total', 0) - (r.get('deploy') or {}).get('batches_left', 0)) + ' of ' + str((r.get('deploy') or {}).get('batches_total', 0)) + ' done'}</span></div></div>"""]
    out.append(_tracker_card(r.get("tracker")))
    checks = "".join(f'<div class="card kpi"><div class="l">{e(c["label"])} · {e(c["date"])}</div><div class="v">{c["progress"]:.0f}%</div>'
                     f'<div class="bar"><i style="width:{c["progress"]:.0f}%"></i></div><div class="sub">goal +{c["goal_pct"]}%</div></div>'
                     for c in ph.get("checks", []))
    if checks:
        out.append(f'<div class="chk" style="margin-top:12px">{checks}</div><p class="note">{e(ph.get("take_profit_rule"))} '
                   'Goals are targets, not promises: markets can be down over any 3-6 month stretch.</p>')
        out.append(_honest_line(r.get("growth_research")))
    if r.get("preview"):
        out.append(f'<div class="card order warn" style="margin-top:12px"><b>{e(r["preview"])}</b></div>')
    if r.get("stale_note"):
        out.append(f'<div class="card order warn" style="margin-top:12px">{e(r["stale_note"])}</div>')
    out.append(f'<div class="headline"><b>Today:</b> {e(_headline(r))}<div class="note">{e(reg["message"])} Next weekly review: {e(r.get("next_review"))}.</div></div>')
    if r.get("analyst"):
        out.append(_analyst(r["analyst"]))
    if r.get("drawdown_msg"):
        out.append(f'<div class="card order sell" style="margin-top:12px"><b>{e(r["drawdown_msg"])}</b></div>')

    # ---- this week's orders
    out.append(f'<h2 id="orders">{"This week&#39;s orders (weekly review)" if r.get("rebalance") else "Open orders this week"}</h2><div class="stack">')
    for a in r.get("alerts", []):
        out.append(f'<div class="card order sell"><h3><span>SELL {e(a["ticker"])}</span><span class="tag">{e(a["action"])} · {e(a.get("rule", ""))}</span></h3>'
                   f'<div>Sell <b>{a["shares"]}</b> shares at the open (~${a["price"]}). {e(a["why"])}'
                   + (f' <b>{e(a["units_note"])}</b>' if a.get("units_note") else "") + '</div></div>')
    for i, b in enumerate(r.get("buys", []), 1):
        out.append(_growth_order(b, i))
    if not r.get("alerts") and not r.get("buys"):
        out.append(f'<div class="card order warn"><b>No orders today.</b> The plan is set at the weekly review ({e(r.get("next_review"))}). '
                   'Between reviews we only act on real alerts, never on ordinary market swings.</div>')
    out.append("</div>")
    dep = r.get("deploy") or {}
    if r.get("rebalance") and dep:
        out.append(f'<p class="note">This batch: ${dep.get("this_batch", 0):,.0f}. Cash after these orders: about ${dep.get("cash_after", 0):,.0f}. '
                   f'Batches left after this one: {dep.get("batches_left")}. New Canadian-dollar money: use CAD-hedged versions '
                   f'(CDRs, or {e(r.get("cad_core"))} for the core) to avoid the ~1.5% currency fee.</p>')
    idea = r.get("idea")
    if idea:
        out.append(f'<div class="card order warn" style="margin-top:12px"><h3><span>Idea of the week: {e(idea["ticker"])} '
                   f'<span class="mute" style="font-weight:400;font-size:14px">{e(idea["name"])}</span></span><span class="tag">{e(idea["sector"])}</span></h3>'
                   f'<div>${idea["price"]} · past 3 months {pct(idea["ret63"])} · RSI {idea["rsi"]}{" · CDR available" if idea.get("cdr") else ""}</div>'
                   f'<div class="note">{e(idea["why"])}</div></div>')
    if r.get("watch"):
        out.append('<p class="note"><b>Next in line:</b> ' + ", ".join(
            f'{e(w["ticker"])} (#{w["rank"]}, {e(w["sector"])})' for w in r["watch"]) + "</p>")
    if r.get("avoid"):
        out.append('<p class="note"><b>Skipped this week:</b> ' + "; ".join(
            f'{e(x["ticker"])} ({e(x["why_not"])})' for x in r["avoid"][:6]) + "</p>")

    # ---- holdings
    out.append('<h2 id="holdings">Holdings</h2>')
    if r.get("positions"):
        out.append('<div class="hold">' + "".join(_holding_card(p) for p in r["positions"]) + "</div>")
        out.append('<p class="note"><b>How to read the split:</b> a holding\'s move = what the market did (scaled by how much this stock usually '
                   'moves with it, its beta) + the part that is about the company. Between reviews we never sell on market weather; at the weekly review the ranking decides, even after a market-wide drop.</p>')
    else:
        out.append('<div class="card mute">No holdings yet. Log your fills below.</div>')

    # ---- re-entry watchlist
    re_rows = r.get("reentry") or []
    if re_rows:
        def cell(v, suf="%"):
            return "-" if v is None else f"{v:+.0f}{suf}" if suf == "%" else f"{v}"
        body = "".join(
            f'<tr><td class="l"><b>{e(x["ticker"])}</b>{" <span class=tag>held</span>" if x["held"] else ""}'
            f'<div class="note">{e(x["sector"])}</div></td><td>${x["price"]}</td><td class="neg">{x["off_high_pct"]:+.0f}%</td>'
            f'<td>{cell(x["revenue_growth_pct"])}</td><td>{cell(x["fwd_pe"], "")}</td><td>{cell(x["peg"], "")}</td>'
            f'<td>{cell(x["analyst_upside_pct"])}</td><td>{x["quality"]}</td>'
            f'<td class="l" style="white-space:normal;min-width:220px">{"<b class=pos>" if x["ready"] else ""}{e(x["status"])}{"</b>" if x["ready"] else ""}</td></tr>'
            for x in re_rows)
        out.append('<h2 id="reentry">Re-entry watchlist: good businesses, falling prices</h2>'
                   '<p class="note">Fundamentals tell us <b>whether</b> a company is worth owning; the trend tells us <b>when</b>. These names '
                   'pass the business-quality check (score 55+) but have fallen 15%+ from their 1-year high. We do not catch falling knives and we '
                   'do not write good companies off forever: each one can be bought again when it ranks in the top 5 at a weekly review '
                   '(a close back above its 50-day average is usually the first sign). PEG = forward P/E divided by revenue growth (under ~1.5 is reasonable for growth).</p>'
                   '<div class="tbl"><table><tr><th class="l">Company</th><th>Price</th><th>From 1-yr high</th><th>Revenue growth</th>'
                   f'<th>Fwd P/E</th><th>PEG</th><th>Analyst upside</th><th>Quality</th><th class="l">Re-entry status</th></tr>{body}</table></div>')

    # ---- macro and sectors
    heat = r.get("sector_heat") or []
    hrows = "".join(f'<tr><td class="l"><b>{h["rank"]}. {e(h["sector"])}</b> <span class="mute">{e(h["etf"])}</span></td>'
                    f'{_heat_cell(h["d1"])}{_heat_cell(h["w1"])}{_heat_cell(h["m1"])}{_heat_cell(h["m3"])}<td class="l">{e(h["trend"])}</td></tr>'
                    for h in heat)
    out.append('<h2 id="macro">Macro picture &amp; where money is moving</h2><div class="card"><ul class="why">' +
               "".join(f"<li>{e(n)}</li>" for n in (r.get("macro_tilts") or [])) +
               "".join(f"<li>{e(n)}</li>" for n in r.get("macro_read", [])) + "</ul></div>")
    if hrows:
        out.append('<div class="tbl heat" style="margin-top:12px"><table><tr><th class="l">Sector (ETF)</th><th>1D</th><th>1W</th><th>1M</th><th>3M</th>'
                   f'<th class="l">Trend</th></tr>{hrows}</table></div>')
    mrows = "".join(f'<tr><td class="l">{e(m["label"])}</td><td>{m["last"]:,}</td><td>{pct(m["d1"], 2)}</td>'
                    f'<td>{pct(m["d5"])}</td><td>{pct(m["m1"])}</td></tr>' for m in r.get("macro", []))
    out.append(f'<details class="sec"><summary>Global markets, rates, dollar, commodities</summary><div class="tbl"><table><tr><th class="l">Market</th>'
               f'<th>Last</th><th>1D</th><th>5D</th><th>1M</th></tr>{mrows}</table></div></details>')
    if r.get("anomalies"):
        out.append(_anomalies(r["anomalies"]))

    # ---- learn
    les = r.get("lesson") or {}
    gl = "".join(f'<tr><td class="l"><b>{e(k)}</b></td><td class="l" style="white-space:normal">{e(v)}</td></tr>' for k, v in r.get("glossary", []))
    out.append(f'<h2 id="learn">Learn</h2><div class="card lesson"><b>Lesson of the week: {e(les.get("title"))}</b><div>{e(les.get("body"))}</div></div>')
    out.append(f'<details class="sec"><summary>The rules, in plain English</summary>{_growth_method(cfg)}</details>')
    out.append(f'<details class="sec"><summary>Glossary</summary><div class="tbl"><table>{gl}</table></div></details>')
    out.append(_ranking(r))
    if r.get("universe"):
        out.append(_universe(r["universe"]))
    out.append(f'<details class="sec"><summary>Trade journal (you and the system)</summary>{_tracking(r)}</details>')
    if r.get("growth_research"):
        out.append(f'<details class="sec"><summary>Backtest: how these rules did, and how much to trust it</summary>{_growth_research(r["growth_research"])}</details>')
    out.append(_log_form(cfg))
    out.append('<p class="note foot">Rules-based signals for personal use, not financial advice. '
               'No strategy guarantees profits; every position can lose money.</p></div></body></html>')
    return _with_tabs("\n".join(out), r)


def _honest_line(rs):
    """One plain sentence next to the goals: what the hindsight-checked backtest really says."""
    res = (rs or {}).get("results", {})
    spy = (res.get("Z buy & hold SPY") or {}).get("full", {}).get("20_80", {}).get("total_pct")
    s1 = res.get("T3x T3 minus the 15 biggest winners") or next((v for k, v in res.items() if "biggest winners" in k), None)
    if spy is None or not s1:
        return ""
    s1 = s1["full"].get("30_70") or s1["full"]["20_80"]
    return (f'<div class="card order warn" style="margin-top:12px"><b>Honest expectation:</b> with hindsight removed (the 15 biggest '
            f'winners of the last 2 years taken out of the list), these rules made {s1["total_pct"]:+.0f}% over 2 years vs the S&amp;P 500\'s '
            f'{spy:+.0f}%, and lost money in {s1.get("p6m_loss")}% of 6-month windows. The big backtest wins came from catching a few '
            'runaway stocks. Realistic expectation: anywhere from well behind the index to well ahead of it, with bigger swings; '
            'beating it depends on catching the next big winners.</div>')


def _growth_method(cfg):
    g, c = cfg["growth"], cfg["core"]
    return f"""<ol class="why">
<li><b>Two parts.</b> {c['pct']}% in {e(c['ticker'])} (the S&amp;P 500), held long term and topped up toward its target from cash at weekly reviews.
The other {100 - c['pct']}% is the active portfolio, reviewed once a week.</li>
<li><b>Weekly review (Monday).</b> Every stock and sector ETF on the list is ranked by risk-adjusted momentum: its 6-, 3- and 1-month gains
divided by how much it normally swings. Every stock must also pass a business-quality check (growing revenue, expected profits, sane valuation).
We hold the top {g['top_n']}, at most {g['max_per_sector']} per sector and at most {g.get('tech_like_max')} across tech + chips combined, and keep a holding while it stays in the
top {g['hold_rank']}. Decisions use Friday's close; you place orders at Monday's open.</li>
<li><b>Size by swings.</b> Jumpier names get fewer dollars, so each holding can hurt about the same. No holding is more than {g['pos_cap_pct']}% of the active part.</li>
<li><b>Exits.</b> Sell at the weekly review if it falls out of the top {g['hold_rank']}{', or closes below its 50-day average two weeks in a row' if g.get('trend_exit') else ''}.
Sell half at +{g.get('profit_take_pct')}% and trail the rest. A rank exit needs {g.get('exit_confirm', 1)} weekly review(s) in a row outside the top {g['hold_rank']}. Emergency stop {g['stop_atr']:.0f} normal daily swings below entry (at most {g['stop_floor_pct']}%).
Between reviews, a market-wide drop never triggers a sale (only the emergency stop can). At the weekly review a holding outside the top {g['hold_rank']} is sold even after a market-wide drop: rank is relative, so it means other names are holding up better. Waiting an extra week tested worse.</li>
<li><b>Quality dips ({(cfg.get('value') or {}).get('pct', 0)}% of the account).</b> Great businesses on sale: business-quality score {(cfg.get('value') or {}).get('min_quality', 80)}+,
at least {(cfg.get('value') or {}).get('min_off_high_pct', 20)}% below the 1-year high, and cheap for their growth (forward P/E divided by revenue growth under {(cfg.get('value') or {}).get('peg_max', 1.0)}).
Up to {(cfg.get('value') or {}).get('max_names', 3)} names (at most {(cfg.get('value') or {}).get('max_per_sector', 1)} per sector; obvious cyclical peaks with a forward P/E under 6 or revenue growth over 150% are skipped), at most {(cfg.get('value') or {}).get('max_name_pct', 7)}% of the account each, bought in two halves (the second once it closes back above its 50-day
average or after {(cfg.get('value') or {}).get('second_tranche_days', 20)} trading days). Held 6-12 months; sold only if the business story breaks (quality below {(cfg.get('value') or {}).get('exit_quality', 60)} or shrinking revenue),
at the -{(cfg.get('value') or {}).get('disaster_stop_pct', 35)}% disaster stop, or half at +{(cfg.get('value') or {}).get('take_half_pct', 40)}%. Not bought while the market light is RED or the account loss limit is hit. Log these fills with the note "value". This part is not backtested: free data has no history of fundamentals, so it has its own scoreboard line.</li>
<li><b>Market light.</b> RED (S&amp;P 500 below its 200-day average or fear spiking) = no new buys. Holdings follow their own rules.</li>
<li><b>Safety limits.</b> Down {g['halt_pct']}% since the new plan began = no new buys. Down {g['rethink_pct']}% = full review together. Nothing is ever sold automatically just because the account is down.</li>
<li><b>New cash</b> goes in over {cfg['deploy']['batches']} weekly batches. No buys within 3 trading days of an earnings report.</li></ol>"""


def _growth_research(rs):
    rows = []
    for name, v in rs.get("results", {}).items():
        if not (name[:2] in ("T2", "T3", "T4", "S1", "S3") or name.startswith("Z")):
            continue
        col = "30_70" if "30_70" in v["full"] else "20_80"
        f, h1, h2 = v["full"][col], v["half1"][col], v["half2"][col]
        rows.append(f'<tr><td class="l" style="white-space:normal">{e(name)}</td><td>{pct(f.get("total_pct"))}</td><td>{pct(h1.get("total_pct"))}</td>'
                    f'<td>{pct(h2.get("total_pct"))}</td><td>{f.get("max_dd_pct")}%</td><td>{f.get("p6m_gain10")}%</td><td>{f.get("p6m_loss")}%</td></tr>')
    p = rs.get("periods", {}).get("full", ["", ""])
    return ('<p class="note">Simulated 30% S&amp;P 500 + 70% active, decisions on Friday close, filled at Monday open, 0.1% cost each way, '
            f'{e(p[0])} to {e(p[1])}; results shown for each year, but the settings were chosen after seeing both years. <b>Big caveat:</b> '
            'the stock list was built in 2026, so it contains the stocks that went on to win (survivorship bias). With the 15 biggest winners '
            'removed, the rules fall well behind simply holding the S&amp;P 500. Read the "CHOSEN" row as a best case and its "minus the 15 biggest winners" row as the sober case. '
            'The sector-ETF-only version is less exposed to this bias (its list was also picked in 2026) and roughly matched the index '
            'with a smaller worst drop.</p>'
            '<div class="tbl"><table><tr><th class="l">Rulebook</th><th>2 years</th><th>Year 1</th><th>Year 2</th><th>Worst drop</th>'
            f'<th>6-mo windows +10%</th><th>6-mo windows losing</th></tr>{"".join(rows)}</table></div>')


# ====================================================================== tabs + 2027 plan
PLAN_FILE = Path(__file__).with_name("plan_2027.json")

TAB_CSS = """
.tabs{display:flex;gap:4px;margin:14px 0 0;padding:4px;border-radius:14px;background:var(--card);border:1px solid var(--line);box-shadow:var(--shadow);width:max-content;max-width:100%}
.tabs a{padding:9px 16px;border-radius:10px;font-weight:600;font-size:14px;color:var(--mute);text-decoration:none;white-space:nowrap}
.tabs a.on{background:var(--hero);color:#fff;box-shadow:0 2px 8px rgba(30,27,75,.25)}
.tabs a:not(.on):hover{color:var(--ink);background:var(--chip)}
.tabs .new{font-size:10px;font-weight:700;margin-left:6px;padding:1px 6px;border-radius:99px;background:#22c55e;color:#fff;vertical-align:1px}
.pane[hidden]{display:none}
.p-hero{display:grid;grid-template-columns:200px 1fr;gap:22px;align-items:center}
.donut{width:200px;height:200px}.donut text{font:700 26px Inter,system-ui,sans-serif;fill:var(--ink)}.donut .s{font-size:11px;font-weight:600;fill:var(--mute);letter-spacing:.06em}
.parts{display:grid;gap:10px}.part{display:grid;grid-template-columns:14px 56px 1fr;gap:10px;align-items:start}
.part .sw2{width:14px;height:14px;border-radius:4px;margin-top:4px}.part .pc{font-size:22px;font-weight:700;letter-spacing:-.02em;line-height:1.1}
.part b{display:block}.status{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.04em;padding:3px 10px;border-radius:99px;background:var(--warn-bg);color:var(--warn);margin-bottom:8px}
.keep{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.keep .card{border-left:4px solid var(--acc);display:flex;gap:14px;align-items:flex-start}
.tk{flex:none;display:grid;place-items:center;min-width:54px;height:40px;padding:0 8px;border-radius:10px;background:var(--acc-bg);color:var(--acc);font-weight:800;font-size:14px;letter-spacing:.02em}
.ideas{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.idea{display:flex;flex-direction:column;gap:8px}.idea h3{margin:0;font-size:17px;display:flex;align-items:center;gap:10px}
.idea .meta{display:flex;gap:6px;flex-wrap:wrap}.idea .trig{margin-top:auto;font-size:13px;padding:8px 10px;border-radius:10px;background:var(--chip)}
.idea .trig b{color:var(--acc)}
.th-dip{background:var(--warn-bg);color:var(--warn)}.th-top{background:var(--acc);color:#fff}
.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.facts div{border:1px solid var(--line);border-radius:8px;padding:5px 8px}
.facts span{display:block;font-size:10px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.05em}.facts b{font-size:13px}
.moves{display:grid;gap:10px}.move{display:flex;gap:12px;align-items:flex-start}
.mv{flex:none;width:52px;text-align:center;font-size:11px;font-weight:700;padding:4px 0;border-radius:8px;text-transform:uppercase;letter-spacing:.04em}
.mv-sell{background:var(--sell-bg);color:var(--sell)}.mv-buy{background:var(--buy-bg);color:var(--buy)}.mv-keep{background:var(--acc-bg);color:var(--acc)}.mv-hold{background:var(--warn-bg);color:var(--warn)}
.parts{grid-template-columns:repeat(auto-fit,minmax(280px,1fr));column-gap:20px}.th-div{background:var(--buy-bg);color:var(--buy)}
.timeline{list-style:none;margin:0;padding:0 0 0 18px;border-left:2px solid var(--line)}
.timeline li{position:relative;padding:6px 0 10px 12px}.timeline li::before{content:"";position:absolute;left:-25px;top:11px;width:10px;height:10px;border-radius:50%;background:var(--acc);box-shadow:0 0 0 4px var(--acc-bg)}
.timeline b{display:inline-block;min-width:90px}
@media (max-width:600px){.p-hero{grid-template-columns:1fr;justify-items:center}.tabs{width:100%}.tabs a{flex:1;text-align:center;padding:9px 8px}}
"""


def _load_plan():
    try:
        return json.loads(PLAN_FILE.read_text())
    except (OSError, ValueError):
        return None


def _donut(parts, label):
    """Plain SVG donut: one arc per part, sized by pct."""
    r, c, off, arcs = 70, 2 * 3.14159265 * 70, 0.0, []
    total = sum(p["pct"] for p in parts) or 1
    for p in parts:
        ln = c * p["pct"] / total
        arcs.append(f'<circle r="{r}" cx="100" cy="100" fill="none" stroke="{e(p["color"])}" stroke-width="26" '
                    f'stroke-dasharray="{ln - 2:.1f} {c:.1f}" stroke-dashoffset="{-off:.1f}" transform="rotate(-90 100 100)"/>')
        off += ln
    return (f'<svg class="donut" viewBox="0 0 200 200" role="img" aria-label="{e(label)}">'
            f'<circle r="{r}" cx="100" cy="100" fill="none" stroke="var(--chip)" stroke-width="26"/>{"".join(arcs)}'
            f'<text x="100" y="98" text-anchor="middle">2027</text><text class="s" x="100" y="118" text-anchor="middle">TARGET MIX</text></svg>')


def _plan_tab(r, plan):
    if not plan:
        return '<div class="card mute" style="margin-top:16px">The 2027 plan has not been written yet.</div>'
    out = []
    parts = plan.get("parts", [])
    rows = "".join(f'<div class="part"><i class="sw2" style="background:{e(p["color"])}"></i><div class="pc">{p["pct"]}%</div>'
                   f'<div><b>{e(p["name"])}</b><span class="note">{e(p.get("detail"))}</span></div></div>' for p in parts)
    status = f'<span class="status">{e(plan["status"])}</span>' if plan.get("status") else ""
    out.append(f'<h2 id="plan-overview">{e(plan.get("title", "2027 plan"))}</h2><div class="card">{status}'
               f'<div style="font-size:17px;margin-bottom:14px">{e(plan.get("summary"))}</div>'
               + (f'<div class="l kpi" style="margin-bottom:8px"><span class="l">{e(plan["mix_label"])}</span></div>' if plan.get("mix_label") else "")
               + f'<div class="p-hero">{_donut(parts, "2027 target mix")}<div class="parts">{rows}</div></div>'
               + (f'<div class="note" style="margin-top:12px">{e(plan["mix_note"])}</div>' if plan.get("mix_note") else "") + '</div>')
    if plan.get("moves"):
        mv = "".join(f'<div class="move"><span class="mv mv-{e(m["action"]).lower()}">{e(m["action"])}</span><div><b>{e(m["what"])}</b>'
                     f'<div class="note">{e(m.get("why"))}</div></div></div>' for m in plan["moves"])
        out.append('<h2 id="plan-moves">Year-end moves (proposed)</h2><div class="card moves">' + mv + "</div>")
    if plan.get("why"):
        out.append('<div class="card lesson" style="margin-top:12px"><b>Why this shape</b><ul class="why">'
                   + "".join(f"<li>{e(x)}</li>" for x in plan["why"]) + "</ul></div>")
    held = {p["ticker"]: p for p in r.get("positions", [])}
    if plan.get("keep"):
        cards = []
        for k in plan["keep"]:
            p = held.get(k["ticker"])
            now = (f'<div class="note" style="margin-top:4px">Now: {p["shares"]} sh · {pct(p.get("pnl_pct"))} since entry</div>' if p else "")
            cards.append(f'<div class="card"><span class="tk">{e(k["ticker"])}</span><div><b>{e(k["name"])}</b>'
                         f'<div class="note">{e(k["note"])}</div>{now}</div></div>')
        out.append('<h2 id="plan-keep">Conviction holdings: kept</h2><div class="keep">' + "".join(cards) + "</div>")
    if plan.get("ideas"):
        cards = []
        live = r.get("plan_live") or {}
        for i in plan["ideas"]:
            lv = live.get(i["ticker"])
            if lv:   # refreshed by every engine run; the JSON values are only the fallback
                i = {**i, "price": f'${lv["price"]:,.2f}', "off_high": f'{abs(lv["off_high_pct"]):.1f}% below'}
            t = (i.get("theme") or "").lower()
            th = "th-top" if "top" in t else "th-dip" if "dip" in t else "th-div"
            cards.append(f'<div class="card idea"><h3><span class="tk">{e(i["ticker"])}</span>{e(i["name"])}</h3>'
                         f'<div class="meta"><span class="tag">{e(i.get("sector"))}</span><span class="tag {th}">{e(i.get("theme"))}</span></div>'
                         + (f'<div class="facts"><div><span>Price</span><b>{e(i["price"])}</b></div><div><span>From high</span><b>{e(i.get("off_high"))}</b></div>'
                            f'<div><span>Earnings</span><b>{e(i.get("earnings"))}</b></div></div>' if i.get("price") else "")
                         + f'<div>{e(i.get("thesis"))}</div><div class="trig"><b>Would become a buy if:</b> {e(i.get("trigger"))}</div></div>')
        out.append('<h2 id="plan-ideas">Shortlist: ideas to research</h2><p class="note">Ideas, not orders. Each one still has to pass '
                   f'the rules on the day it is bought. {e(plan.get("ideas_note"))}</p><div class="ideas">' + "".join(cards) + "</div>"
                   + (f'<p class="note">{e(plan["watch_only"])}</p>' if plan.get("watch_only") else ""))
    eng = []
    if r.get("idea"):
        x = r["idea"]
        eng.append(f'<tr><td class="l"><b>{e(x["ticker"])}</b></td><td class="l">{e(x["sector"])}</td><td>${x["price"]}</td><td>{pct(x.get("ret63"))}</td><td class="l">Idea of the week</td></tr>')
    for w in [w for w in r.get("watch", []) if w["ticker"] != (r.get("idea") or {}).get("ticker")][:6]:
        eng.append(f'<tr><td class="l"><b>{e(w["ticker"])}</b></td><td class="l">{e(w["sector"])}</td><td>${w["price"]}</td><td>{pct(w.get("ret63"))}</td><td class="l">Next in line (#{w["rank"]})</td></tr>')
    if eng:
        out.append('<details class="sec" open><summary>From the engine this week (refreshes automatically)</summary><div class="tbl"><table>'
                   '<tr><th class="l">Ticker</th><th class="l">Sector</th><th>Price</th><th>3 months</th><th class="l">Why it is listed</th></tr>'
                   + "".join(eng) + "</table></div></details>")
    if plan.get("rules"):
        out.append('<h2 id="plan-rules">Quick-trade rules</h2><div class="card"><ol class="why">'
                   + "".join(f"<li>{e(x)}</li>" for x in plan["rules"]) + "</ol></div>")
    if plan.get("dates"):
        out.append('<h2 id="plan-dates">Dates that matter</h2><div class="card"><ul class="timeline">'
                   + "".join(f"<li><b>{e(d)}</b> {e(w)}</li>" for d, w in plan["dates"]) + "</ul></div>")
    out.append(f'<p class="note foot">{e(plan.get("caveat"))} Plan last updated {e(plan.get("updated"))}.</p>')
    return "".join(out)


TAB_JS = """<script>
(function(){var panes=['today','plan','sandbox'];function show(){var h=location.hash,cur='today';
if(h.indexOf('#plan')===0)cur='plan';else if(h.indexOf('#sandbox')===0)cur='sandbox';
panes.forEach(function(p){var el=document.getElementById('pane-'+p),t=document.getElementById('t-'+p);
if(el)el.hidden=(p!==cur);if(t)t.className=(p===cur)?'on':'';});}
window.addEventListener('hashchange',show);show();})();
</script>"""

FAVICON = ('<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E'
           '%3Crect width=%2232%22 height=%2232%22 rx=%228%22 fill=%22%234f46e5%22/%3E%3Ctext x=%2216%22 y=%2222%22 font-size=%2218%22 '
           'font-family=%22sans-serif%22 font-weight=%22700%22 fill=%22white%22 text-anchor=%22middle%22%3EH%3C/text%3E%3C/svg%3E">')


def _with_tabs(page, r, plan=None):
    """Split the rendered page into tabs: this week (everything the engine renders), the 2027 plan, and the sandbox."""
    plan = plan if plan is not None else _load_plan()
    head, sep, rest = page.partition("</header>")
    body, end = (rest[:-len("</div></body></html>")], "</div></body></html>") if rest.endswith("</div></body></html>") else (rest, "")
    if not sep or not end:
        return page
    head = head.replace("</style>", TAB_CSS + "</style>" + FAVICON, 1)
    tabs = ('<div class="tabs" role="tablist"><a id="t-today" class="on" href="#today">This week</a>'
            '<a id="t-plan" href="#plan">2027 plan &amp; ideas</a>'
            '<a id="t-sandbox" href="#sandbox">Paper trading<span class="new">NEW</span></a></div>')
    head = head.replace("</style>", SANDBOX_CSS + "</style>", 1)
    return (f'{head}</header>{tabs}<div id="pane-today" class="pane">{body}</div>'
            f'<div id="pane-plan" class="pane" hidden>{_plan_tab(r, plan)}</div>'
            f'<div id="pane-sandbox" class="pane" hidden>{_sandbox_tab(r.get("sandbox"))}</div>{TAB_JS}{end}')


# ====================================================================== paper-trade sandbox tab
SANDBOX_CSS = """
.sb-tbl td.pos{color:var(--buy);font-weight:600}.sb-tbl td.neg{color:var(--sell);font-weight:600}
.sb-pill{display:inline-block;font-size:11px;font-weight:700;padding:2px 9px;border-radius:99px;background:var(--chip);color:var(--mute)}
.sb-pill.win{background:var(--buy-bg);color:var(--buy)}.sb-pill.no{background:var(--warn-bg);color:var(--warn)}
.sb-chart{width:100%;height:auto;max-height:240px}.sb-chart text{font:600 11px Inter,system-ui,sans-serif;fill:var(--mute)}
.sb-key{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--mute)}.sb-key i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:5px;vertical-align:3px}
.sb-picks{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.sb-picks .card{display:flex;flex-direction:column;gap:6px}.sb-picks h3{margin:0;font-size:16px;display:flex;align-items:center;gap:10px}
.sb-picks .meta{display:flex;gap:6px;flex-wrap:wrap}.sb-picks .catch{font-size:13px;padding:8px 10px;border-radius:10px;background:var(--warn-bg)}
"""

BOOK_TITLES = {"claude": "Claude's 10 picks", "quality-dip-rule": "Quality-dip rule", "engine-top10": "Engine top 10",
               "small-growth-rule": "Under-the-radar growth", "earnings-surprise-rule": "Earnings surprise"}
BOOK_COLORS = {"claude": "#4f46e5", "quality-dip-rule": "#d97706", "engine-top10": "#0891b2", "small-growth-rule": "#16a34a",
               "earnings-surprise-rule": "#db2777", "bench": "#94a3b8"}


def _sb_cell(x, pts=False):
    if x is None:
        return '<td class="mute">-</td>'
    return f'<td class="{"pos" if x > 0 else "neg" if x < 0 else ""}">{x:+.1f}{" pts" if pts else "%"}</td>'


def _sb_chart(books):
    lines = [(b["book"], b["curve"]["series"]) for b in books if b.get("curve") and len(b["curve"]["series"]) >= 2]
    if not lines:
        return ('<div class="note">The chart appears after the first full week of prices. '
                'Every book starts at 0% on its first entry close.</div>')
    bench = max(lines, key=lambda x: len(x[1]))[1]
    vals = [p["book"] for _, ser in lines for p in ser] + [p["bench"] for p in bench] + [0]
    lo, hi = min(vals), max(vals)
    pad = max(1.0, (hi - lo) * 0.1)
    lo, hi = lo - pad, hi + pad
    dates = sorted({p["date"] for _, ser in lines for p in ser})
    W, H, L = 640, 220, 36
    x = lambda d: L + (W - L - 8) * (dates.index(d) / max(1, len(dates) - 1))
    y = lambda v: 10 + (H - 30) * (hi - v) / (hi - lo)
    def poly(ser, key, col, dash=""):
        pts = " ".join(f"{x(p['date']):.1f},{y(p[key]):.1f}" for p in ser)
        return f'<polyline fill="none" stroke="{col}" stroke-width="2.5" {dash} points="{pts}"/>'
    svg = [f'<line x1="{L}" x2="{W - 8}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="var(--line)"/>',
           f'<text x="0" y="{y(0) + 4:.1f}">0%</text><text x="0" y="{y(hi - pad) + 4:.1f}">{hi - pad:+.0f}%</text>'
           f'<text x="0" y="{y(lo + pad) + 4:.1f}">{lo + pad:+.0f}%</text>',
           f'<text x="{L}" y="{H - 4}">{e(dates[0])}</text><text x="{W - 8}" y="{H - 4}" text-anchor="end">{e(dates[-1])}</text>',
           poly(bench, "bench", BOOK_COLORS["bench"], 'stroke-dasharray="5 4"')]
    svg += [poly(ser, "book", BOOK_COLORS.get(b, "#64748b")) for b, ser in lines]
    key = "".join(f'<span><i style="background:{BOOK_COLORS.get(b, "#64748b")}"></i>{e(BOOK_TITLES.get(b, b))}</span>' for b, _ in lines)
    key += f'<span><i style="background:{BOOK_COLORS["bench"]}"></i>S&amp;P 500 (same money, same dates)</span>'
    return (f'<svg class="sb-chart" viewBox="0 0 {W} {H}" role="img" aria-label="Paper books vs the S&amp;P 500">{"".join(svg)}</svg>'
            f'<div class="sb-key">{key}</div>')


def _sandbox_tab(sb):
    if not sb or not sb.get("books"):
        return '<div class="card mute" style="margin-top:16px">The sandbox has no picks yet.</div>'
    st = sb["settings"]
    w = st["win"]
    n_books = len(sb["books"])
    need = w["min_edge_pts"] + w["per_extra_book_pts"] * max(0, n_books - 1)
    out = [f'<h2 id="sandbox-top">Paper trading: Claude\'s sandbox</h2><div class="card">'
           '<div style="font-size:17px;margin-bottom:8px">Pretend money, real prices. Claude keeps its own stock ideas here, '
           'next to four simple rules, and scores them against the S&amp;P 500 and against the real buys. '
           'An idea only graduates to a real suggestion if it passes a rule that was written down before any result came in.</div>'
           f'<div class="note">Started {e(sb.get("started"))} · prices as of {e(sb.get("as_of") or "the next close")} · '
           f'${st["stake_usd"]:,} of paper money per pick · {st["cost_pct_each_way"]}% cost on every paper buy and sell · '
           'entry is the closing price on the day a pick is added, never typed in by hand · losers and dropped picks stay on the record.</div></div>']
    rows = []
    for b in sb["books"]:
        sm, cv = b["summary"], b.get("curve") or {}
        pill = {"winner": "win", "not yet": "no"}.get(b["verdict"], "")
        rows.append(f'<tr><td class="l"><b>{e(BOOK_TITLES.get(b["book"], b["book"]))}</b></td><td>{b["open"]}</td>'
                    + _sb_cell(cv.get("pct")) + _sb_cell(cv.get("bench_pct")) + _sb_cell(
                        None if not cv else round(cv["pct"] - cv["bench_pct"], 2), True)
                    + f'<td>{sm.get("beat_bench", 0)} of {sm.get("n", 0)}</td>' + _sb_cell(cv.get("worst_drop_pct"))
                    + f'<td class="l"><span class="sb-pill {pill}">{e(b["verdict"])}</span></td></tr>')
    rs = sb.get("real_summary") or {}
    if rs.get("n"):
        rows.append(f'<tr><td class="l"><b>Your real buys</b> <span class="mute">(dollar-weighted)</span></td><td>{rs["n"]}</td>'
                    + _sb_cell(rs["avg_pct"]) + _sb_cell(rs["avg_bench_pct"]) + _sb_cell(rs["avg_vs_bench_pts"], True)
                    + f'<td>{rs["beat_bench"]} of {rs["n"]}</td><td class="mute">-</td><td class="l"><span class="sb-pill">real money</span></td></tr>')
    out.append('<h2 id="sandbox-score">Scoreboard</h2><div class="card"><div class="tbl"><table class="sb-tbl">'
               '<tr><th class="l">Book</th><th>Picks</th><th>Return after costs</th><th>S&amp;P 500, same dates</th><th>Edge</th>'
               '<th>Beat the S&amp;P</th><th>Worst drop</th><th class="l">Verdict</th></tr>' + "".join(rows) + '</table></div>'
               + _sb_chart(sb["books"])
               + '<div class="note" style="margin-top:8px">Paper books: equal money in each pick. Real buys: each fill from trades.csv, '
               'from its own date, compared with the S&amp;P 500 bought the same day.</div></div>')
    out.append(f'<div class="card lesson" style="margin-top:12px"><b>The rule for a winner (fixed on {e(sb.get("started"))}, before any result)</b>'
               f'<ul class="why"><li>At least {w["min_months"]} months of live prices.</li>'
               f'<li>Beats the S&amp;P 500 by at least {need} points after costs ({w["min_edge_pts"]} points, plus {w["per_extra_book_pts"]} for each extra book '
               f'being tried, because testing {n_books} ideas at once makes a lucky winner more likely).</li>'
               f'<li>Its worst drop is no more than {w["max_extra_drop_pts"]} points deeper than the S&amp;P 500\'s.</li>'
               '<li>It is also ahead of the real buys over the same time.</li>'
               '<li>A winner is suggested as a real idea at normal sizes (about 10% of the account per stock), never all at once.</li></ul></div>')
    for b in sb["books"]:
        title = BOOK_TITLES.get(b["book"], b["book"])
        line = f'<div class="note">{e(b["about"])}. {e(b["verdict_line"])}</div>'
        if b["book"] == "claude":
            cards = []
            for p in b["rows"]:
                perf = (f'<div class="facts"><div><span>Entry</span><b>${p["entry"]}</b></div><div><span>After costs</span><b>{p["net_pct"]:+.1f}%</b></div>'
                        f'<div><span>vs S&amp;P</span><b>{p["vs_bench_pts"]:+.1f} pts</b></div></div>' if p.get("entry") else
                        '<div class="note">Entry price: the close on the day it was added (pending).</div>')
                flag = ' <span class="sb-pill no">review due</span>' if p.get("review_due") else (
                    ' <span class="sb-pill">dropped</span>' if p["status"] == "dropped" else "")
                cards.append(f'<div class="card"><h3><span class="tk">{e(p["ticker"])}</span>{e(p["name"])}{flag}</h3>'
                             f'<div class="meta"><span class="tag">{e(p.get("sector"))}</span><span class="tag">added {e(p["added"])}</span>'
                             f'<span class="tag">review by {e(p["review_by"])}</span></div>{perf}<div>{e(p["why"])}</div>'
                             f'<div class="catch"><b>The catch:</b> {e(p["catch"])}</div>'
                             + (f'<div class="note">Dropped {e(p["dropped_on"])}: {e(p["drop_reason"])}</div>' if p.get("dropped_on") else "")
                             + f'<div class="note"><a href="{e(p["source"])}" target="_blank" rel="noopener">Source</a></div></div>')
            out.append(f'<h2 id="sandbox-claude">{e(title)}</h2>{line}<div class="sb-picks">' + "".join(cards) + '</div>')
        else:
            trs = "".join(f'<tr><td class="l"><b>{e(p["ticker"])}</b></td><td class="l">{e(p.get("name"))}</td><td>{e(p["added"])}</td>'
                          f'<td>{"$" + str(p["entry"]) if p.get("entry") else "-"}</td>' + _sb_cell(p.get("net_pct")) + _sb_cell(p.get("vs_bench_pts"), True)
                          + f'<td class="l">{e(p["status"])}</td></tr>' for p in b["rows"])
            out.append(f'<details class="sec" id="sandbox-{e(b["book"])}"><summary>{e(title)} ({len(b["rows"])} picks)</summary>{line}'
                       f'<div class="note">{e(b["rows"][0]["why"].split(" (")[0] if b["rows"] else "")}. {e(b["rows"][0]["catch"] if b["rows"] else "")}</div>'
                       '<div class="tbl"><table class="sb-tbl"><tr><th class="l">Ticker</th><th class="l">Name</th><th>Added</th><th>Entry</th>'
                       f'<th>After costs</th><th>vs S&amp;P</th><th class="l">Status</th></tr>{trs}</table></div></details>')
    real = sb.get("real") or []
    if real:
        trs = "".join(f'<tr><td class="l"><b>{e(x["ticker"])}</b></td><td>{e(x["date"])}</td><td>${x["entry"]}</td><td>{"$" + str(x["last"]) if x.get("last") is not None else "-"}</td>'
                      + _sb_cell(x.get("net_pct")) + _sb_cell(x.get("bench_pct")) + _sb_cell(x.get("vs_bench_pts"), True)
                      + f'<td class="l">{e(x["status"])}</td></tr>' for x in real)
        out.append('<details class="sec" id="sandbox-real"><summary>Your real buys, scored the same way</summary><div class="tbl"><table class="sb-tbl">'
                   '<tr><th class="l">Ticker</th><th>Bought</th><th>Fill</th><th>Now</th><th>Return</th><th>S&amp;P same dates</th><th>Edge</th><th class="l">Status</th></tr>'
                   f'{trs}</table></div></details>')
    out.append('<div class="card" style="margin-top:12px"><b>How it stays fresh and honest</b><ul class="why">'
               '<li>Each pick has a dated reason, the catch, and a source. Picks are reviewed by their review date: kept with a new dated reason, or dropped.</li>'
               '<li>A replacement is a new line with a new entry price, so nothing is ever re-dated.</li>'
               '<li>The rule books are rebuilt every quarter from the same rules, so they test the rule, not hindsight.</li>'
               '<li>Earlier research on this project found that no stock-picking rule tested on 2018-2026 reliably beat the S&amp;P 500. '
               'Expect most books here to lose to it too; that result is useful.</li></ul></div>')
    out.append('<p class="note foot">Paper trades only. Not financial advice; no strategy guarantees returns.</p>')
    return "".join(out)
