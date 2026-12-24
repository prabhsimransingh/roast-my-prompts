"""A short, visual usage page: last 24 hours, what to do next, and a few charts.

Color has one meaning: blue is ordinary use, orange is use that could be avoided.
"""
import html

import card
from analyze_usage import OUTCOME_NOTE, OUTCOMES

REPO = "https://github.com/prabhsimransingh/roast-my-prompts"
JOKE_URL = REPO + "/issues/new?template=joke.yml"
BUG_URL = REPO + "/issues/new?template=bug.yml"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
CSS = """
:root{color-scheme:light dark;--bg:#eef1f6;--card:#fff;--ink:#141b2d;--soft:#54607a;--line:#dbe1ec;--use:#2f62d9;--use-rgb:47,98,217;--waste:#d9620f;--waste-ink:#a94605;--waste-bg:#fdeee2;--tint:#e8eefc;--hero:#13203f}
@media(prefers-color-scheme:dark){:root{--bg:#0c1120;--card:#151c2f;--ink:#e9eefa;--soft:#a0acc8;--line:#28324c;--use:#5b8aef;--use-rgb:91,138,239;--waste:#e0742c;--waste-ink:#f6a066;--waste-bg:#36221a;--tint:#1d2948;--hero:#1a2a52}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 "Avenir Next","Segoe UI Variable Text","Segoe UI",system-ui,sans-serif}
main{max-width:1000px;margin:0 auto;padding:20px 18px 48px}h1,h2,h3,p,ol,ul{margin:0}h2{font-size:21px;font-weight:650;letter-spacing:-.01em;margin-bottom:4px}h3{font-size:16px;font-weight:650}
section{margin-top:36px}.lead{color:var(--soft);font-size:15px}small{font-size:13px;color:var(--soft)}.num{font-variant-numeric:tabular-nums}.soft{color:var(--soft)}
.card{background:var(--card);border-radius:14px;padding:20px;min-width:0}.grid{display:grid;gap:14px;margin-top:14px}.two{grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}.four{grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr))}
.hero{background:var(--hero);color:#fff;border-radius:22px;padding:30px;display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:28px;align-items:center}
.hero h1{font-size:clamp(26px,3.8vw,40px);line-height:1.1;font-weight:700;letter-spacing:-.02em;text-wrap:balance;margin:12px 0}.hero p,.hero small{color:#c6d1ec}
.badge{display:inline-block;background:#fff;color:#13203f;font-weight:650;font-size:13px;border-radius:99px;padding:4px 12px}
.gauges{display:grid;grid-template-columns:1fr 1fr;gap:12px;text-align:center}.gauges svg{width:100%;max-width:170px;display:block;margin:0 auto}.gauges b{display:block;font-size:14px;font-weight:600}
.tile{padding:16px 18px}.share svg{width:100%;height:auto;display:block;border-radius:14px}.share .foot{margin-top:12px}.fact{font-size:30px;line-height:1.1;font-weight:700;letter-spacing:-.02em}.hot{color:var(--waste-ink)}.tile.hot{background:var(--waste-bg)}
.bar{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;margin-top:12px;font-size:14px}.bar .t{grid-column:1/-1;height:9px;border-radius:4px;background:var(--tint)}.bar .f{display:block;height:100%;border-radius:4px;background:var(--use);min-width:3px}.bar span:first-child{overflow-wrap:anywhere}
.three{grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}.roast{background:var(--waste-bg);display:flex;flex-direction:column;gap:12px}.roast p{font-size:19px;line-height:1.35;font-weight:650;text-wrap:pretty}.roast small{margin-top:auto;color:var(--ink);font-size:14px}.swap .from p{font-size:14px;color:var(--waste-ink)}.act{display:grid;grid-template-columns:38px minmax(0,1fr);gap:14px;align-items:start}.act .n{width:38px;height:38px;border-radius:50%;background:var(--use);color:#fff;font-weight:700;display:grid;place-items:center}@media(prefers-color-scheme:dark){.act .n{color:#0c1120}}
.swap{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr);border-radius:14px;overflow:hidden;margin-top:10px}.swap>div{padding:16px 18px;background:var(--card)}.swap .to{background:var(--tint)}.swap q{quotes:none;display:block;font-size:16px;margin:4px 0 8px;overflow-wrap:anywhere}.swap .from q{color:var(--soft)}
.foot{display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap}
button{font:600 14px/1 inherit;font-family:inherit;color:var(--card);background:var(--ink);border:0;border-radius:99px;min-height:40px;padding:0 16px;cursor:pointer}button:hover{opacity:.85}button:focus-visible,a:focus-visible,[tabindex]:focus-visible{outline:3px solid var(--use);outline-offset:2px}a{color:var(--use)}
.btns{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.caption{margin-top:14px;padding:12px 14px;border-radius:12px;background:var(--tint);font-size:15px;overflow-wrap:anywhere}
.rematch li{flex-wrap:wrap}.links{display:flex;gap:6px 18px;flex-wrap:wrap;align-items:center;margin-top:6px}.links a{display:inline-flex;align-items:center;min-height:40px;font-weight:600}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}.chip{background:var(--tint);border-radius:99px;padding:6px 12px;font-size:14px}.chip b{font-weight:650}
.rows{list-style:none;padding:0;margin:0}.rows li{display:flex;gap:14px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line)}.rows li:last-child{border:0;padding-bottom:0}.rows li>span:not(.ico):not(.chip){flex:1;min-width:0}.chip{white-space:nowrap}.rows small{display:block}.ages li{align-items:flex-start}.ages .chip{min-width:92px;text-align:center}
.ico{width:38px;height:38px;border-radius:11px;background:var(--tint);color:var(--use);display:grid;place-items:center;flex:none}.ico svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.week{display:grid;grid-template-columns:34px repeat(24,minmax(0,1fr)) 36px;gap:3px;align-items:center;font-size:11px;color:var(--soft)}.week .c{height:24px;border-radius:4px}.week .c:hover{outline:2px solid var(--ink)}.week .h{height:60px;display:flex;align-items:flex-end}.week .h i{display:block;width:100%;background:var(--use);border-radius:3px 3px 0 0}.week .x{white-space:nowrap;overflow:visible}.week .r{text-align:right}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--card);font-size:13px;padding:6px 10px;border-radius:8px;opacity:0;transition:opacity .12s;z-index:10;white-space:nowrap}
details{margin-top:12px;font-size:13px}summary{cursor:pointer;color:var(--soft);min-height:40px;display:flex;align-items:center}.scroll{overflow-x:auto}table{border-collapse:collapse;font-size:12px}th,td{text-align:right;padding:4px 6px;border-bottom:1px solid var(--line)}
@media(max-width:760px){.hero{grid-template-columns:1fr;padding:24px 20px}.swap{grid-template-columns:1fr}.act{gap:10px}.week{gap:2px;grid-template-columns:28px repeat(24,minmax(0,1fr)) 24px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}@media print{body{background:#fff}button,details{display:none}.card,.hero{break-inside:avoid}}
"""
JS = """
const tip=document.getElementById('tip');
document.addEventListener('pointermove',e=>{const c=e.target.closest('[data-tip]');if(!c){tip.style.opacity=0;return}
tip.textContent=c.dataset.tip;tip.style.opacity=1;const w=tip.offsetWidth;tip.style.left=Math.max(8,Math.min(e.clientX-w/2,innerWidth-w-8))+'px';tip.style.top=Math.max(8,e.clientY-42)+'px'});
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;const old=b.textContent;let ok=true;
try{await navigator.clipboard.writeText(b.dataset.copy)}catch{const t=document.createElement('textarea');t.value=b.dataset.copy;document.body.append(t);t.select();document.execCommand('copy');t.remove();ok=false}
if(!ok){const q=b.dataset.select?document.getElementById(b.dataset.select):b.closest('.swap').querySelector('.to q');const r=document.createRange();r.selectNodeContents(q);const s=getSelection();s.removeAllRanges();s.addRange(r)}
b.textContent=ok?'Copied':'Selected: press Ctrl+C or \u2318C';setTimeout(()=>b.textContent=old,2200)});
document.getElementById('save').addEventListener('click',()=>{const s=document.querySelector('#card svg').cloneNode(true);s.setAttribute('width',1200);s.setAttribute('height',630);
const i=new Image();i.onload=()=>{const c=document.createElement('canvas');c.width=2400;c.height=1260;c.getContext('2d').drawImage(i,0,0,2400,1260);const a=document.createElement('a');a.download='my-roast.png';a.href=c.toDataURL('image/png');a.click()};
i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(s))});
"""
ICONS = {
    "schedule": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "skill": '<path d="M5 4h11l3 3v13H5z"/><path d="M9 11h6M9 15h4"/>',
    "agent": '<circle cx="12" cy="5.5" r="2.5"/><circle cx="5.5" cy="18" r="2.5"/><circle cx="18.5" cy="18" r="2.5"/><path d="M12 8v4M12 12l-5 4M12 12l5 4"/>',
    "chat": '<path d="M4 5h16v11H10l-5 4v-4H4z"/>',
}


def e(x):
    return html.escape(str(x))


def icon(use):
    u = use.lower()
    name = "chat" if u.startswith("none") or "normal chat" in u else "schedule" if "schedul" in u else "skill" if ("skill" in u or "claude.md" in u) else "agent" if "agent" in u else "chat"
    return f'<span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg></span>'


def gauge(score, top, label, color):
    arc = "M14 88 A66 66 0 0 1 146 88"
    fill = f'<path d="{arc}" fill="none" stroke="{color}" stroke-width="15" stroke-linecap="round" pathLength="100" stroke-dasharray="{100 * score / top:.1f} 200"/>' if score else ""
    return (f'<div><svg viewBox="0 0 160 98" role="img" aria-label="{e(label)}: {score} out of {top}"><path d="{arc}" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="15" stroke-linecap="round"/>{fill}'
            f'<text x="80" y="84" text-anchor="middle" fill="#fff" font-size="40" font-weight="700">{score}</text></svg><b>{e(label)}</b><small>out of {top}</small></div>')


def bars(items):
    top = max([i[1] for i in items] or [0]) or 1
    return "".join(f'<div class="bar"><span>{e(i[0])}</span><span class="num">{i[1]:g}%</span><div class="t"><span class="f" style="width:{100 * i[1] / top:.1f}%"></span></div>'
                   + (f'<small style="grid-column:1/-1">{e(i[2])}</small>' if len(i) > 2 else "") + "</div>" for i in items)


def week(grid):
    peak = max([n for d in DAYS for n in grid[d]] or [0]) or 1
    hours = [sum(grid[d][h] for d in DAYS) for h in range(24)]
    top = max(hours) or 1
    name = lambda h: f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}"  # noqa: E731
    out = ["<span></span>"] + [f'<div class="h" data-tip="{name(h)}: {n} prompts"><i style="height:{100 * n / top:.0f}%"></i></div>' for h, n in enumerate(hours)] + ["<span></span>"]
    for d in DAYS:
        out.append(f"<span>{d}</span>")
        out += [f'<div class="c" data-tip="{d} {name(h)}: {n} prompts" style="background:rgba(var(--use-rgb),{0.14 + 0.86 * n / peak if n else 0.06:.2f})"></div>' for h, n in enumerate(grid[d])]
        out.append(f'<span class="r num">{sum(grid[d])}</span>')
    out += ["<span></span>"] + [f'<span class="x">{name(h) if h % 6 == 0 else ""}</span>' for h in range(24)] + ["<span></span>"]
    rows = "".join(f"<tr><th>{d}</th>" + "".join(f"<td>{n}</td>" for n in grid[d]) + "</tr>" for d in DAYS)
    table = (f'<details><summary>Show as a table</summary><div class="scroll"><table><tr><th></th>{"".join(f"<th>{h}</th>" for h in range(24))}</tr>{rows}</table></div></details>')
    return f'<div class="week" role="img" aria-label="Prompts by day and hour. The table is below.">{"".join(out)}</div>{table}', name(hours.index(top))


def default_changes(r):
    """Plain suggestions from the numbers, for when no coaching notes are supplied."""
    o, out = r["opportunities"], []
    if o["long_context"]["max_saving_pct"] >= 5:
        out.append((o["long_context"]["max_saving_pct"], "Keep chats shorter", f"Long chats could account for up to {o['long_context']['max_saving_pct']}% of usage.",
                    "One chat per topic. At a milestone, ask for a handoff note and start fresh with it."))
    if o["cold_cache"]["cost_share_pct"] >= 5:
        out.append((o["cold_cache"]["cost_share_pct"], "Hand off before long breaks", f"Big chats were resumed after a long pause, {o['cold_cache']['cost_share_pct']}% of usage.",
                    "Before stopping, ask for a handoff note. Come back in a new chat."))
    if o["light_turns_on_premium"]["cost_share_pct"] >= 5:
        out.append((o["light_turns_on_premium"]["max_saving_pct"], "Use a mid-tier model for quick requests", f"{o['light_turns_on_premium']['count']} light requests ran on a premium model.",
                    "Make the mid-tier model the default and move up only when a task needs it."))
    return [dict(title=t, why=w, how=h) for _, t, w, h in sorted(out, key=lambda x: -x[0])]


def caption(r):
    """Text to post with the card: style name, first roast line, repo link. Built from numbers only, never chat titles or prompts."""
    line = (r.get("roast") or [{}])[0].get("line", "")
    quote = f' "{line}"' if line else ""
    return f"Claude Code style: {r['style']['name']}.{quote} Roast your own prompts: {REPO}"


def build(r, advice=None, rm=None):
    """rm: the rematch from analyze_usage.rematch(), or None when there is no usable earlier snapshot."""
    a = advice or {}
    lv, o, p, ach = r["level"], r["opportunities"], r["prompts"], r.get("achieved") or {}
    oc = ach.get("outcomes", {})
    changes = (a.get("changes") or default_changes(r))[:3]
    H = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f'<title>Roast My Prompts</title><style>{CSS}</style></head><body><main>',
         f'<header class="hero"><div><span class="badge">{e(lv["name"])} user</span><h1>{e(a.get("headline") or lv["summary"])}</h1>'
         f'<p>{e(a.get("level_note") or "")}</p><p style="margin-top:12px"><small>{e(r["period"]["start"])} to {e(r["period"]["end"])}</small></p></div>'
         f'<div class="gauges">{gauge(lv["breadth"]["score"], 10, "Features used", "#7ea6ff")}{gauge(lv["efficiency"]["score"], 10, "Efficiency", "#ff9a52")}</div></header>']

    H.append('<section><h2>The roast</h2><p class="lead">All in good fun, all from your real numbers.</p><div class="grid three">' + "".join(
        f'<div class="card roast"><p>{e(x["line"])}</p><small><b>The fix:</b> {e(x["fix"])}</small></div>' for x in r["roast"]) + (f'<div class="card roast"><p>{e(r["parting_shot"])}</p><small><b>No fix for this one.</b></small></div>' if r.get("parting_shot") else "") + "</div></section>")

    if rm and rm.get("rows"):
        H.append(f'<section><h2>The rematch</h2><p class="lead">{e(rm["summary"])}</p><div class="card" style="margin-top:14px"><ul class="rows rematch">'
                 + "".join(f'<li><span>{e(x["label"])}</span><span class="num">Before {e(x["before"])}, now {e(x["now"])}</span><span class="chip"><b>{e(x["word"])}</b></span></li>'
                           for x in rm["rows"])
                 + "</ul></div></section>")

    if ach:
        tiles = [(oc[k], label, " hot" if k == "messages_sent" else "") for k, label in OUTCOMES if oc.get(k)]
        H.append(f'<section><h2>Last 24 hours</h2><p class="lead">{ach["prompts"]} prompts in {ach["chats"]} chats, worth about ${ach["usd"]:,.2f} at API list prices.</p>'
                 '<div class="grid four">' + "".join(f'<div class="card tile{c}"><div class="fact num">{v:,}</div><small>{e(k)}</small></div>' for v, k, c in tiles)
                 + f'</div><p style="margin-top:10px"><small>{e(OUTCOME_NOTE)}</small></p>')
        if ach.get("top"):
            H.append('<div class="card" style="margin-top:14px"><h3>Where the usage went</h3>'
                     + bars([(t["title"], t["cost_share_pct"], f"{t['prompts']} prompts") for t in ach["top"]]) + "</div>")
        H.append("</section>")

    old = r.get("longest") or {}
    if old.get("chats"):
        def ages(name, group):
            return (f'<div class="card"><h3>{name}</h3><ul class="rows ages">' + "".join(
                f'<li><span class="chip"><b class="num">{c["days"]}</b> days</span><span><h3>{e(c["title"])}</h3><small>Used on {c["active_days"]} days, {c["prompts"]} prompts, last on {e(c["last"])}. {e(c["advice"])}</small></span></li>'
                for c in group) + "</ul></div>") if group else ""
        H.append(f'<section><h2>Longest-running chats</h2><p class="lead">Every chat still on this computer. {old["over_30_days"]} ran for more than 30 days, and {old["over_90_days"]} for more than 90.</p>'
                 f'<div class="grid two">{ages("Still going", old.get("going"))}{ages("Longest ever", old["chats"]) if old["chats"] != old.get("going") else ""}</div></section>')

    if changes:
        H.append('<section><h2>Do these next</h2><div class="grid two">' + "".join(
            f'<div class="card act"><span class="n">{n}</span><div><h3>{e(c.get("title", ""))}</h3><p style="margin-top:4px">{e(c.get("how", ""))}</p><small>{e(c.get("why", ""))}</small></div></div>'
            for n, c in enumerate(changes, 1)) + "</div></section>")

    if a.get("prompts"):
        H.append('<section><h2>Better prompts</h2><p class="lead">Short follow-ups are fine. A little more detail in these could save a redo.</p>'
                 + "".join(f'<div class="swap"><div class="from"><small>You typed</small><q>{e(x.get("before", ""))}</q>'
                           + (f'<p>{e(x["roast"])}</p>' if x.get("roast") else "") + '</div>'
                           f'<div class="to"><small>Try this</small><q>{e(x.get("after", ""))}</q><div class="foot"><small>{e(x.get("why", ""))}</small>'
                           f'<button type="button" data-copy="{e(x.get("after", ""))}">Copy</button></div></div></div>' for x in a["prompts"][:2]) + "</section>")

    top_models = [(k.replace("claude-", ""), v["cost_share_pct"]) for k, v in list(r["models"].items())[:4]]
    H.append('<section><h2>Models</h2><div class="grid two"><div class="card"><h3>Share of usage</h3>' + bars(top_models) + "</div>"
             '<div class="card"><h3>Right model, right job</h3>'
             + ('<ul class="rows">' + "".join(f'<li><span>{e(x.get("work", ""))}</span><span class="chip"><b>{e(x.get("model", ""))}</b></span></li>' for x in a["models"]) + "</ul>"
                if a.get("models") else "")
             + f'<p class="soft" style="margin-top:12px;font-size:14px">{o["light_turns_on_premium"]["count"]} quick requests ran on a premium model ({o["light_turns_on_premium"]["cost_share_pct"]}% of usage).</p></div></div></section>')

    if a.get("automate"):
        H.append('<section><h2>Repeated work</h2><p class="lead">' + f'{p["repeated_requests"]} requests came up three or more times.' + '</p><div class="card" style="margin-top:14px"><ul class="rows">'
                 + "".join(f'<li>{icon(x.get("use", ""))}<span><h3>{e(x.get("use", ""))}</h3><small>{e(x.get("task", ""))}: {e(x.get("why", ""))}</small></span></li>' for x in a["automate"][:4])
                 + "</ul></div></section>")

    chart, busiest = week(r["time"]["grid"])
    H.append(f'<section><h2>When you work</h2><p class="lead">Busiest around {busiest}. {r["time"]["evening_8pm_midnight_pct"]:.0f}% of prompts are between 8 PM and midnight.</p>'
             f'<div class="card" style="margin-top:14px">{chart}</div></section>')

    cap = caption(r)
    H.append(f'<section class="share"><h2>Wear it with pride</h2><p class="lead">Scores, habits and one joke. No chat names or prompts, so it is safe to post.</p>'
             f'<div style="margin-top:14px" id="card">{card.build(r)}</div><p class="caption" id="caption">{e(cap)}</p>'
             f'<div class="foot"><span></span><span class="btns"><button type="button" data-copy="{e(cap)}" data-select="caption">Copy caption</button>'
             '<button type="button" id="save">Save as image</button></span></div></section>')
    H.append(f'<p style="margin-top:36px"><small>{e(a.get("caveat") or "Covers Claude Code on this computer only.")} Costs are list-price equivalents checked {e(r["notes"]["prices_checked"])}, not your bill. '
             'This page may show chat names, so check it before sharing.</small></p>'
             '<footer style="margin-top:28px"><p><b>Was this roast fair?</b></p>'
             f'<p class="links"><a href="{JOKE_URL}" target="_blank" rel="noopener noreferrer">Send a better joke</a>'
             f'<a href="{BUG_URL}" target="_blank" rel="noopener noreferrer">Something is wrong</a></p></footer></main>'
             f'<div id="tip" aria-hidden="true"></div><script>{JS}</script></body></html>')
    return "\n".join(H)
