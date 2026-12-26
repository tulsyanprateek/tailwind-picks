"""My plan, the first page: type an amount, see it split into stocks or the Safe Basket with the
stop loss and target of each, then follow the buying steps one at a time.

The page carries the prices as data and the browser does the sums, so the amount typed never
leaves the phone.
"""
from __future__ import annotations

import json

from .checkin import next_checkin
from .html_common import esc, page
from .live_js import LIVE_JS
from .utils import inr, pct

FAILED_BANNER = "STRATEGY FAILED OUT OF SAMPLE"

PLAN_CSS = """
.pl{--ink:#ECE8E1;--ink2:#A3A3AE;--s1:#121214;--s2:#1C1C20;--s3:#26262B;--gold:#FBAE1A;--good:#3FB68B;--bad:#EF6A5E;
max-width:960px;margin:0 auto;color:var(--ink);font-size:15px;line-height:1.45}
.pl [hidden]{display:none!important}
.pl h1{font-size:28px;line-height:1.15;margin:0;letter-spacing:-.02em}.pl h2{font-size:22px;line-height:1.2;margin:0}
.pl .m{color:var(--ink2);font-size:13px}.pl .g{color:var(--good)}.pl .r{color:var(--bad)}
.pl b{font-weight:600}.pl p{margin:4px 0 0}
.pl button{color:var(--ink);background:var(--s2);border-radius:999px;min-height:44px;font:600 15px/1.2 Inter,sans-serif;padding:0 12px;
box-shadow:inset 0 1px 0 rgba(255,255,255,.08);transition:transform .12s}
.pl button:active{transform:scale(.97)}.pl button:focus-visible,.pl a:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.pl button[aria-pressed=true]{background:#3A2C10;color:#FBD38A}
.pl .fresh{display:inline-flex;align-items:center;gap:8px;width:auto;min-height:36px;margin:0 0 12px;padding:4px 12px 4px 0;background:none;
border:0;box-shadow:none;color:var(--ink2);font-size:13px;font-weight:500;text-align:left}
.fdot{flex:none;width:8px;height:8px;border-radius:50%;background:#64748b}.fresh.live .fdot{background:var(--good)}
.fresh.old .fdot{background:var(--gold)}.fresh.closed .fdot{background:#7AA7E8}
.amt{margin-top:24px;text-align:center}.amt label{display:block}
.amt input{display:block;width:100%;height:60px;background:none;border:0;outline:0;color:var(--ink);text-align:center;padding:0;
font:700 28px "Space Grotesk",Inter,sans-serif;border-radius:12px}
.amt input:focus{box-shadow:inset 0 0 0 2px var(--gold)}
.chips3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:4px}
.seg{display:grid;grid-template-columns:1fr 1fr;gap:4px;background:var(--s1);border-radius:999px;padding:4px;margin-top:12px}
.pl .seg button[aria-pressed=false]{background:none;box-shadow:none;color:var(--ink2)}
.bx{background:var(--s1);border-radius:28px;padding:16px;margin-top:8px}
.rw{display:flex;align-items:center;gap:12px}.rw>.t{flex:1;min-width:0}.rw>.e{text-align:right;flex:none}
.sp{display:flex;justify-content:space-between;align-items:baseline;gap:12px}.sp+.sp{margin-top:8px}.sp>:last-child{text-align:right}
.big1{font-size:18px;font-weight:600;overflow-wrap:anywhere}.nm1{font-size:16px;font-weight:600}
.lg1{position:relative;flex:none;width:44px;height:44px;border-radius:50%;background:#fff;color:#121214;display:grid;place-items:center;
overflow:hidden;font-weight:700;font-size:13px}.lg1 img{position:absolute;inset:8px;width:28px;height:28px;object-fit:contain;background:#fff}
.tr1{position:relative;display:flex;gap:4px;height:8px;margin:16px 8px 12px}.tr1 i{border-radius:4px;min-width:0}
.tr1 i:first-child{background:var(--bad)}.tr1 i:nth-child(2){flex:1;background:var(--good)}
.tr1 b{position:absolute;top:-4px;width:16px;height:16px;margin-left:-8px;border-radius:50%;background:var(--ink);box-shadow:0 0 0 4px var(--s1)}
.pl .main{display:block;width:100%;min-height:52px;background:var(--ink);color:#000;margin-top:16px}
.pl .stick{position:sticky;bottom:16px;z-index:2;box-shadow:0 0 0 8px #000}
.wait{padding:24px 16px}.pl a.lk{display:inline-flex;align-items:center;min-height:48px;color:var(--gold);font-weight:600;text-decoration:none}
.stp{max-width:480px;margin:0 auto}.stp .bar1{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:4px;margin:12px 0}
.stp .bar1 i{height:4px;border-radius:2px;background:var(--s3)}.stp .bar1 i.on{background:var(--gold)}
.pl .back{width:48px;min-height:48px;padding:0;font-size:22px}
@media(min-width:860px){.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:32px;align-items:start}
.two>.ctl{position:sticky;top:16px}.two>.lst{margin-top:16px}.pl .stick{position:static;box-shadow:none}}
@media(max-width:859px){.two{display:flex;flex-direction:column}.two>.ctl{display:contents}
.amt{order:1}.chips3{order:2}.seg{order:3}.lst{order:4;margin-top:4px}.sumw{order:5}.stick{order:6}.foot1{order:7}}
@media(prefers-reduced-motion:reduce){.pl button{transition:none}}
"""

PLAN_JS = r"""
(function(){
var P=window.__PLAN,$=function(i){return document.getElementById(i)},inp=$('amt');if(!inp)return;
var px={},safe=!P.stocksOk,k=-1,run=null;
P.stocks.concat(P.funds).forEach(function(x){px[x.s]=x.p});
function store(n,v){try{if(v===undefined)return localStorage.getItem(n);v?localStorage.setItem(n,v):localStorage.removeItem(n)}catch(e){return null}}
function esc(t){return String(t).replace(/[&<>"']/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function grp(v,d){return Number(v).toLocaleString('en-IN',{minimumFractionDigits:d||0,maximumFractionDigits:d||0})}
function rs(v,d){return '₹'+grp(v,d)}
function digits(){return inp.value.replace(/\D/g,'').replace(/^0+/,'').slice(0,9)}
function ist(d){return new Date(d.getTime()+(d.getTimezoneOffset()+330)*60000)}
function plan(){var A=+digits()||0;
 if(safe)return P.funds.map(function(f){var q=Math.floor(A*f.w/100/px[f.s]+1e-9);return{s:f.s,d:f.d,l:'',q:q,cost:q*px[f.s],max:px[f.s],word:'unit'}});
 if(!P.stocksOk)return [];
 return P.stocks.map(function(x){var p=px[x.s],q=Math.floor(A/P.stocks.length/x.max+1e-9),why='';
  if(p>x.max)why='Now '+rs(p)+', above our limit of '+rs(x.max)+'. Wait.';
  if(p<=x.stop)why='Below its stop loss now. Do not buy.';
  if(q<1&&!why)why='1 share costs '+rs(x.max);
  if(why)q=0;
  return{s:x.s,d:x.d,l:x.l,q:q,cost:q*p,max:x.max,stop:x.stop,gtt:x.gtt,aim:x.aim,p:p,why:why,lose:q*(p-x.stop),gain:x.aim?q*(x.aim-p):0,word:'share'}})}
function logo(x){return '<span class="lg1">'+esc(x.s.slice(0,2))+(x.l?'<img alt="" src="'+esc(x.l)+'">':'')+'</span>'}
function count(x){return grp(x.q)+' '+x.word+(x.q===1?'':'s')}
function row(x){var h='<div class="bx"><div class="rw">'+logo(x)+'<div class="t"><div class="nm1">'+esc(x.s)+'</div><div class="m">'+esc(x.d)+
  '</div></div><div class="e"><div class="big1">'+(x.q?rs(x.cost):'Skip')+'</div>'+(x.q?'<div class="m">'+count(x)+'</div>':'')+'</div></div>';
 if(!x.q)return h+(x.why?'<div class="m" style="margin-top:8px">'+esc(x.why)+'</div>':'')+'</div>';
 if(!x.stop)return h+'</div>';
 if(x.aim){var w=Math.max(4,Math.min(96,(x.p-x.stop)/(x.aim-x.stop)*100)).toFixed(1);
  h+='<div class="tr1"><i style="width:'+w+'%"></i><i></i><b style="left:'+w+'%"></b></div>'}
 h+='<div class="sp"'+(x.aim?'':' style="margin-top:12px"')+'><div><div class="m">Stop loss</div><b class="r">'+rs(x.stop)+'</b><div class="m">lose '+rs(x.lose)+'</div></div>';
 if(x.aim)h+='<div><div class="m">Target</div><b class="g">'+rs(x.aim)+'</b><div class="m">gain '+rs(Math.max(0,x.gain))+'</div></div>';
 return h+'</div></div>'}
function line(a,b,c){return '<div class="sp"><span>'+a+'</span><b class="'+(c||'')+'">'+b+'</b></div>'}
function draw(){var A=+digits()||0,L=plan(),used=0,lose=0,any=false;
 L.forEach(function(x){used+=x.cost;lose+=x.lose||0;if(x.q)any=true});
 document.querySelectorAll('[data-a]').forEach(function(b){b.setAttribute('aria-pressed',+b.dataset.a===A)});
 if($('mS')){$('mS').setAttribute('aria-pressed',safe);$('mT').setAttribute('aria-pressed',!safe)}
 $('wait').hidden=safe||P.stocksOk;$('list').innerHTML=L.map(row).join('');
 $('sum').hidden=!L.length;$('go').hidden=!any;
 var s=line('Money used',rs(used))+line('Left with you',rs(A-used));
 if(safe){s+=line('Average year since '+P.b.since,P.b.avg,'g')+line('Worst fall',P.b.fall,'r')+
   '<p class="m">'+esc(P.b.fd)+'</p>'}
 else s+=line('If every stop loss hits','-'+rs(lose),'r')+'<p class="m">'+esc(P.odds)+'</p>';
 if(!A)s='<p class="m" style="margin:0">Type an amount to see your plan.</p>';
 $('sum').innerHTML=s}
function step(){var L=run||(run=plan().filter(function(x){return x.q})),n=L.length,h;
 $('plan').hidden=k>=0;$('step').hidden=k<0;if(k<0){run=null;draw();return}
 var back='<button class="back" id="bk" aria-label="Back">←</button>';
 if(k>=n){h=back+'<div class="bx wait" style="text-align:center"><h2>All done</h2><p>'+esc(safe?P.b.after:P.after)+'</p></div><button class="main" id="nx">Back to my plan</button>'}
 else{var x=L[k];
  h=back+'<div class="bar1">'+L.map(function(_,i){return '<i class="'+(i<=k?'on':'')+'"></i>'}).join('')+'</div><div class="m">'+(k+1)+' of '+n+
   '</div><div class="rw" style="margin:12px 0 16px">'+logo(x)+'<div class="t"><h2>'+esc(x.s)+'</h2><div class="m">'+esc(x.d)+'</div></div></div>'+
   '<div class="bx"><div class="m" style="margin-bottom:8px">'+(safe?'':'1. ')+'Buy on Kite: CNC, limit order</div>'+big('Quantity',grp(x.q))+
   big(safe?'Price now':'Price, not more than',rs(x.max,2))+'</div>';
  if(!safe){h+='<div class="bx"><div class="m" style="margin-bottom:8px">2. Once it is bought, set a stop loss (GTT in Kite)</div>'+
    big('Trigger price',rs(x.stop,2),'r')+big('Sell price',rs(x.gtt,2),'r')+big('Quantity',grp(x.q))+'</div>';
   if(x.aim)h+='<div class="bx"><div class="m" style="margin-bottom:8px">Target, only a guide. No order needed.</div>'+big('Typical winning price',rs(x.aim),'g')+'</div>';
   h+='<a class="lk" href="charts.html#c-'+encodeURIComponent(x.s)+'">See its chart</a>'}
  h+='<button class="main" id="nx">'+(k+1<n?'Done, next':'Done')+'</button>'}
 $('step').innerHTML=h;
 $('bk').onclick=function(){history.back()};
 $('nx').onclick=function(){if(k>=n)history.go(-(n+1));else go(k+1)}}
function big(a,b,c){return '<div class="sp"><span>'+a+'</span><b class="big1 '+(c||'')+'">'+b+'</b></div>'}
function go(i){k=i;try{history.pushState({k:i},'')}catch(e){}step();window.scrollTo(0,0)}
window.addEventListener('popstate',function(e){k=e.state&&typeof e.state.k==='number'?e.state.k:-1;step();window.scrollTo(0,0)});
function set(v,at){inp.value=v?rs(v):'';store('tp-amount',v);if(at!==undefined){var i=0,n=0;
 while(n<at&&i<inp.value.length){if(/\d/.test(inp.value[i]))n++;i++}if(!at)i=Math.min(1,inp.value.length);try{inp.setSelectionRange(i,i)}catch(e){}}draw()}
inp.addEventListener('input',function(){var at=inp.value.slice(0,inp.selectionStart).replace(/\D/g,'').length;set(digits(),at)});
inp.addEventListener('keydown',function(e){if(e.key==='Enter')inp.blur()});
document.querySelectorAll('[data-a]').forEach(function(b){b.onclick=function(){set(b.dataset.a)}});
function mode(s){safe=s;store('tp-mode',s?'safe':'stocks');draw()}
if($('mS')){$('mS').onclick=function(){mode(true)};$('mT').onclick=function(){mode(false)}}
$('go').onclick=function(){run=null;go(0)};
var a0=store('tp-amount');if(a0&&/^\d{1,9}$/.test(a0))inp.value=rs(a0);
if(P.funds.length&&store('tp-mode')==='safe')safe=true;if(!P.funds.length)safe=false;
// Weekend, after 3:30 pm, or no price today by 9:45 am (a market holiday): say "next trading day".
function head(asOf){var h=$('today');if(!h)return;var t=ist(new Date()),m=t.getHours()*60+t.getMinutes();
 var shut=t.getDay()===0||t.getDay()===6||m>=930||(asOf&&m>=585&&ist(new Date(asOf)).toDateString()!==t.toDateString());
 h.textContent=shut?'You can buy on the next trading day':'You can buy today'}
window.addEventListener('tp-live',function(ev){var q=ev.detail.q||{};Object.keys(px).forEach(function(s){if(q[s]&&q[s].price>0)px[s]=q[s].price});
 head(ev.detail.t);if(k<0)draw()});
// Coming back from a chart: carry on at the same step.
var h0=history.state;if(h0&&typeof h0.k==='number'){k=h0.k;step()}
head();draw();
})();
"""


def _day(d) -> str:
    return f"{d:%a} {d.day} {d:%b}"


def headline(ctx: dict, cfg: dict, has_stocks: bool) -> tuple[str, str]:
    """The one-line answer at the top and the line for people who already own the stocks."""
    st, when = ctx["backtest_status"], _day(ctx["next_checkin"])
    n, keep = cfg["portfolio"]["holdings"], cfg["portfolio"]["keep_if_rank_within"]
    if st is not None and not st["passed"]:
        return "Do not buy the stocks", "The 12-year test shows no edge since 2021."
    if not ctx["regime_on"]:
        big = "Safe Basket only today" if ctx.get("basket") else "Don't buy stocks now"
        return big, f"The market is weak. Already own our stocks? Sell them on {when}."
    if ctx["checkin_next"]:
        sells = [h.symbol for h in ctx["holdings"] if h.action == "SELL"]
        first = ("Sell " + ", ".join(sells) if sells else "Hold what you own" if ctx["holdings"]
                 else f"Own our stocks? Sell any that left the Top {keep}")
        return f"Check-in on {when}", f"{first}, then buy until you own {n}. New here? You can buy too."
    if not has_stocks:
        return "No stocks to buy today", f"Already own our stocks? Hold them until {when}."
    return "You can buy today", f"Already own our stocks? Hold them until {when}."


def build_plan_html(ctx: dict, cfg: dict) -> str:
    st, b = ctx["backtest_status"], ctx.get("basket")
    failed = st is not None and not st["passed"]
    n = cfg["portfolio"]["holdings"]
    top = (ctx.get("watch_why") or [])[:n]
    stocks_ok = bool(ctx["regime_on"] and not failed and top)
    big, why = headline(ctx, cfg, bool(top))
    today_id = ' id="today"' if big == "You can buy today" else ""

    stocks = []
    for w in top if stocks_ok else []:
        lv = w.levels
        stocks.append({"s": w.symbol, "d": ", ".join(w.brands[:2]) or w.company, "l": w.logo, "p": round(lv["close"], 2),
                       "max": lv["buy"], "stop": lv["stop"], "gtt": lv["gtt"], "aim": lv.get("aim")})
    funds = [{"s": f["symbol"], "d": f["name"], "w": f["weight"], "p": round(f["price"], 2)} for f in b.items] if b else []
    win = ((st or {}).get("summary") or {}).get("win_rate")
    odds = (f"Only about {round(win / 10)} in 10 trades made money in the past. " if win else "") + "A sudden fall can cost more."
    back_on = next_checkin(ctx["next_checkin"], cfg["schedule"]["rebalance_days_of_month"]) if ctx["checkin_next"] else ctx["next_checkin"]
    data = {"stocks": stocks, "funds": funds, "stocksOk": stocks_ok, "odds": odds,
            "after": f"Nothing to do until {_day(back_on)}. Come back that day to see what to keep and what to sell."}
    if b:
        s, fd = b.stats, cfg["basket"]["fd_rate_pct"]
        mix = "/".join(f"{f['weight']:g}" for f in b.items)
        data["b"] = {"since": s["since"], "avg": pct(s["cagr"], 1, signed=True), "fall": pct(s["max_dd"], 0),
                     "fd": f"Beat a {fd:g}% FD in {round(s['beat_fd_3y'] / 10)} of 10 three-year periods, before tax. This past year it "
                           f"made {pct(s['last_year'], 0, signed=True)}. It is not guaranteed to beat an FD.",
                     "after": f"Leave it alone when prices fall. Once a year, bring it back to {mix}."}

    banner = ""
    if failed:
        reasons = "; ".join(st.get("reasons", []))
        banner = (f'<div class="banner red"><span class="big">{FAILED_BANNER}</span>'
                  f'<p>{esc(reasons + ". " if reasons else "")}Do not trade these picks with real money.</p></div>')
    seg = ('<div class="seg"><button id="mS" aria-pressed="false">Safe Basket</button>'
           f'<button id="mT" aria-pressed="false">{n} stocks</button></div>') if b else ""
    wait_txt = ("The stock method failed its test, so there is nothing to buy here." if failed else
                "Wait. Stocks open again when the market turns strong. This page will say so at the top." if not ctx["regime_on"]
                else "No stock passes every rule today. Check again tomorrow.")
    chips = "".join(f'<button data-a="{a}" aria-pressed="false">{inr(a)}</button>' for a in (50000, 100000, 200000))
    more = '<a class="lk" href="how.html#basket">About the Safe Basket</a>' if b else ""
    body = f"""<div class="pl"><div id="plan">
<button class="fresh" id="fresh" onclick="location.replace(location.pathname+'?v='+Date.now())"><i class="fdot"></i><span id="fresh-a">Checking for the latest prices...</span></button>
<h1{today_id}>{esc(big)}</h1><p class="m">{esc(why)}</p>{banner}
<div class="two"><div class="ctl">
<div class="amt"><label class="m" for="amt">I want to invest</label>
<input id="amt" inputmode="numeric" autocomplete="off" value="{inr(cfg["portfolio"]["capital"])}"></div>
<div class="chips3">{chips}</div>{seg}
<div class="bx sumw" id="sum"></div>
<button class="main stick" id="go">Show me how to buy</button>
<div class="foot1"><p class="m" style="margin-top:16px">Money you may need within 3 years belongs in an FD, not here.</p>{more}
<p class="m">Prices of {ctx["data_date"].day} {ctx["data_date"]:%b}, updated {ctx["generated"].day} {ctx["generated"]:%b, %I:%M %p}. Picks change only after the market closes.</p></div>
</div><div class="lst"><div class="bx wait" id="wait" hidden><h2>Feel like buying a stock?</h2><p>{esc(wait_txt)}</p></div>
<div id="list"></div></div></div>
<noscript>This page needs JavaScript to work out your plan.</noscript>
</div><div class="stp" id="step" hidden></div></div>"""
    live = {"url": cfg.get("live", {}).get("url", ""), "gen": ctx["generated"].isoformat(timespec="seconds"),
            "close": f"{ctx['data_date'].day} {ctx['data_date']:%b}"}
    js = ("window.__PLAN=" + json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
          + ";window.__LIVE=" + json.dumps(live) + ";" + PLAN_JS + LIVE_JS)
    brand = (cfg.get("brand", {}).get("name", "Tailwind Picks"), cfg.get("brand", {}).get("tagline", ""))
    html = page("My plan", body, js, brand=brand, active="index.html")
    return html.replace("</style>", PLAN_CSS + "</style>", 1)
