"""Top of the dashboard: the amount field, the Safe Basket card and the stocks (or wait) card."""
from __future__ import annotations

import json
import math

from .basket import Basket
from .html_common import esc
from .utils import inr, pct

BASKET_CSS = """
.start{--ink:#ECE8E1;--ink2:#A3A3AE;--s1:#121214;--s2:#1C1C20;--gold:#FBAE1A;--good:#3FB68B;--bad:#EF6A5E;
display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-template-rows:auto 1fr;
grid-template-areas:"amt bsk" "stk bsk";gap:12px;margin-top:12px;color:var(--ink);font-size:15px;line-height:1.5}
.start>.b1{grid-area:amt}.start>.b2{grid-area:bsk}.start>.b3{grid-area:stk;align-self:start}
.bx{background:var(--s1);border-radius:28px;padding:24px 16px;min-width:0}
.bx h2{font-size:22px;line-height:1.25;margin:0;color:var(--ink)}
.bx p{margin:4px 0 0;color:var(--ink2)}
.fld{display:block;height:60px;background:#000;border-radius:12px;padding:8px 16px;box-shadow:inset 0 0 0 1px #2A2A30;cursor:text}
.fld:focus-within{box-shadow:inset 0 0 0 2px var(--gold)}
.fld span{display:block;font-size:12px;line-height:16px;color:var(--ink2);letter-spacing:.04em}
.fld div{display:flex;gap:4px;font-size:16px;line-height:28px;font-weight:600}
.fld input{flex:1;min-width:0;background:none;border:0;outline:0;padding:0;color:var(--ink);font:inherit;line-height:28px}
.bx .note{margin-top:12px}
.frow{display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-top:1px solid #2A2A30}
.frow:first-child{border-top:0}
.frow>div{min-width:0}.frow b{display:block;font-weight:600;font-size:16px;color:var(--ink)}
.frow span{color:var(--ink2);font-size:13px;display:block}.frow>div:last-child{text-align:right;flex:none}
.frow .q{font-size:18px}
.buys{margin-top:12px}.past{margin-top:12px;background:var(--s2);border-radius:20px;padding:4px 16px}
.past .frow{font-size:15px}.past .frow b{font-size:15px}.past b.g{color:var(--good)}.past b.r{color:var(--bad)}
.bx details summary{display:flex;align-items:center;min-height:48px;cursor:pointer;color:var(--gold);font-weight:600;list-style:none}
.bx details summary::-webkit-details-marker{display:none}
.bx details ol{margin:0;padding-left:20px;color:var(--ink2)}.bx details li{margin:0 0 8px}
.bx .names{color:var(--ink);font-weight:600;margin-top:12px;overflow-wrap:anywhere}
.bx .low{color:var(--gold);min-height:0}.bx .low:empty{display:none}
@media(max-width:860px){.start{grid-template-columns:minmax(0,1fr);grid-template-rows:none;grid-template-areas:"amt" "bsk" "stk"}}
"""

# Works out how many units and shares the typed amount buys, using live prices when they are in.
BASKET_JS = r"""
(function(){
var B=window.__START||{},inp=document.getElementById('amt');if(!inp)return;
var px={};(B.funds||[]).forEach(function(f){px[f.s]=f.p});
function grp(n){return Number(n).toLocaleString('en-IN',{maximumFractionDigits:0})}
function digits(){return inp.value.replace(/\D/g,'').replace(/^0+/,'').slice(0,9)}
function show(sel,fn){document.querySelectorAll(sel).forEach(fn)}
function calc(){var a=+digits()||0,used=0,ok=true;
 (B.funds||[]).forEach(function(f){var q=Math.floor(a*f.w/100/px[f.s]+1e-9);used+=q*px[f.s];if(q<1)ok=false;
  show('[data-bq="'+f.s+'"]',function(e){e.textContent=grp(q)+(q===1?' unit':' units')});
  show('[data-ba="'+f.s+'"]',function(e){e.textContent='about ₹'+grp(q*px[f.s])})});
 var low=document.getElementById('low');
 if(low){var need=Math.max.apply(null,B.funds.map(function(f){return px[f.s]*100/f.w}));
  low.textContent=ok||!a?'':'You need about ₹'+grp(Math.ceil(need/100)*100)+' to buy all three.'}
 var per=a/B.n;
 show('[data-buy]',function(e){var d=e.dataset,q=Math.floor(per/+d.limit+1e-9);
  e.textContent=!a?'Type your amount at the top to see how many shares to buy.':q<1?'One share costs more than ₹'+grp(per)+', your amount for each stock, so skip it.':
   d.pre+(d.pre?'buy ':'Buy ')+grp(q)+(q===1?' share':' shares')+' (about ₹'+grp(q*d.last)+'). '+d.tail;
  show('[data-oq="'+d.buy+'"]',function(x){x.textContent=q});
  show('[data-order="'+d.buy+'"]',function(x){x.hidden=q<1})});}
function type(){var left=inp.value.slice(0,inp.selectionStart).replace(/\D/g,'').length,d=digits();
 inp.value=d?grp(d):'';var i=0,n=0;while(n<left&&i<inp.value.length){if(/\d/.test(inp.value[i]))n++;i++}
 try{inp.setSelectionRange(i,i)}catch(e){}
 try{d?localStorage.setItem('tp-amount',d):localStorage.removeItem('tp-amount')}catch(e){}calc()}
try{var s=localStorage.getItem('tp-amount');if(s&&/^\d{1,9}$/.test(s))inp.value=grp(s)}catch(e){}
inp.addEventListener('input',type);
window.addEventListener('tp-live',function(ev){var q=ev.detail.q||{};Object.keys(px).forEach(function(k){if(q[k]&&q[k].price>0)px[k]=q[k].price});calc();head(ev.detail.t)});
calc();
// Weekend, after 3:30 pm, or no price today by 9:45 am (a market holiday): say "next trading day".
function ist(d){return new Date(d.getTime()+(d.getTimezoneOffset()+330)*60000)}
function head(asOf){var h=document.getElementById('today');if(!h)return;var t=ist(new Date()),m=t.getHours()*60+t.getMinutes();
 var shut=t.getDay()===0||t.getDay()===6||m>=930||(asOf&&m>=585&&ist(new Date(asOf)).toDateString()!==t.toDateString());
 h.textContent=shut?'You can buy on the next trading day':'You can buy today'}
head();
})();
"""


def _past_row(label: str, value: str, cls: str = "") -> str:
    return f'<div class="frow"><div>{esc(label)}</div><div><b class="{cls}">{esc(value)}</b></div></div>'


def _tenths(p: float) -> str:
    return f"{round(p / 10)} times in 10"


def basket_card(b: Basket, amount: float, fd_pct: float, number: str = "") -> str:
    rows = ""
    for f in b.items:
        q = math.floor(amount * f["weight"] / 100 / f["price"] + 1e-9)
        rows += (f'<div class="frow"><div><b>{esc(f["symbol"])}</b><span>{esc(f["name"])}</span>'
                 f'<span>{f["weight"]:g}% of your money</span></div>'
                 f'<div><b class="q" data-bq="{esc(f["symbol"])}">{inr(q, symbol=False)} unit{"" if q == 1 else "s"}</b>'
                 f'<span data-ba="{esc(f["symbol"])}">about {inr(q * f["price"])}</span></div></div>')
    s = b.stats
    mix = "/".join(f"{f['weight']:g}" for f in b.items)
    past = (_past_row(f"Average year since {s['since']}", pct(s["cagr"], 1, signed=True), "g")
            + _past_row("Worst fall", pct(s["max_dd"], 0), "r")
            + _past_row("This past year", pct(s["last_year"], 0, signed=True), "g" if s["last_year"] >= 0 else "r")
            + _past_row(f"Beat a {fd_pct:g}% FD over 3 years", _tenths(s["beat_fd_3y"])))
    return (f'<section class="bx b2"><h2>{number}Safe Basket</h2><p>Low risk, not zero risk. Buy any day.</p>'
            f'<div class="buys">{rows}</div><p class="low" id="low"></p><div class="past">{past}</div>'
            '<p class="note">It is not guaranteed to beat an FD. Tax is not included.</p>'
            '<details><summary>How to buy and keep it</summary><ol>'
            '<li>On Kite, search each name and buy the units shown: CNC, limit order, at the current price.</li>'
            '<li>Do nothing when the price falls. That is part of the plan.</li>'
            f'<li>Once a year, bring it back to {mix}: sell a little of what grew, buy what fell behind.</li></ol></details></section>')


def start_section(ctx: dict, cfg: dict, top_names: list[str]) -> str:
    """Amount field, basket and stocks. Without basket data only the amount and stocks are shown."""
    b: Basket | None = ctx.get("basket")
    st, regime_on = ctx["backtest_status"], ctx["regime_on"]
    failed = st is not None and not st["passed"]
    amount = cfg["portfolio"]["capital"]
    n = cfg["portfolio"]["holdings"]
    stocks_ok = regime_on and not failed and bool(top_names)
    out = ('<section class="bx b1"><label class="fld"><span>I have this much to invest</span>'
           f'<div>₹<input id="amt" inputmode="numeric" autocomplete="off" value="{inr(amount, symbol=False)}"></div></label>'
           '<p class="note">Money you may need within 3 years belongs in an FD, not here.</p></section>')
    if b:
        out += basket_card(b, amount, cfg["basket"]["fd_rate_pct"], "1. " if stocks_ok else "")
    if stocks_ok:
        dd = ((st or {}).get("summary") or {}).get("full_max_dd_pct")
        risk = f"High risk. Fell {abs(dd):.0f}% at worst." if dd else "High risk."
        both = " Pick one, or split your money between the two." if b else ""
        out += (f'<section class="bx b3"><h2>{"2. " if b else ""}Top {n} stocks</h2><p>{risk}</p>'
                f'<p class="names">{esc(", ".join(top_names))}</p>'
                f'<p class="note">Put the same amount in each. Prices and stop losses are below.{both}</p></section>')
    elif not failed:
        out += ('<section class="bx b3"><h2>Feel like buying a stock?</h2>'
                '<p>Wait. Stocks open again when the market turns strong. This page will say so at the top.</p></section>')
    return f'<div class="start">{out}</div>'


def start_js(ctx: dict, cfg: dict) -> str:
    b: Basket | None = ctx.get("basket")
    data = {"n": cfg["portfolio"]["holdings"],
            "funds": [{"s": f["symbol"], "w": f["weight"], "p": round(f["price"], 2)} for f in b.items] if b else []}
    return "window.__START=" + json.dumps(data, separators=(",", ":")) + ";" + BASKET_JS
