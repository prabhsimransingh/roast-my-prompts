"""A 1200 x 630 results card (SVG) holding scores and habits only: no chat names, projects or prompts."""
import html
import textwrap

FONT = "'Avenir Next','Segoe UI',system-ui,sans-serif"
# The joke (by key, see roast.py) that tells the same story as each playing style.
JOKE_FOR_STYLE = {"The Marathoner": "novel", "The Comeback Kid": "comeback", "The Night Owl": "evening",
                  "The Weekend Builder": "weekend", "The Playwriter": "median_words"}


def _text(x, y, size, text, fill="#fff", weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(text))}</text>'


def build(r):
    s, lv, t = r["style"], r["level"], r["time"]
    hours = [t["by_hour"][str(h)] for h in range(24)]
    top = max(hours) or 1
    # Match the joke to the style where there is one, so the card tells a single story.
    joke_key = JOKE_FOR_STYLE.get(s["name"])
    joke = next((x for x in r["roast"] if x["key"] == joke_key), r["roast"][0])["line"]
    peak = hours.index(max(hours))
    clock = f"{peak % 12 or 12} {'AM' if peak < 12 else 'PM'}"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" font-family="{FONT}" role="img" aria-label="{html.escape(s["name"])}. Features {lv["breadth"]["score"]} of 10, efficiency {lv["efficiency"]["score"]} of 10.">',
           '<rect width="1200" height="630" fill="#13203f"/>', _text(64, 92, 26, "My prompts got roasted. Apparently I am", "#c6d1ec", 500),
           _text(60, 190, 88, s["name"], weight=750), *[_text(64, 240 + 38 * k, 29, part, "#c6d1ec") for k, part in enumerate(textwrap.wrap(f"\u201c{joke}\u201d", 74)[:2])]]
    for x, label, score, color in ((64, "Features", lv["breadth"]["score"], "#7ea6ff"), (330, "Efficiency", lv["efficiency"]["score"], "#ff9a52")):
        out += [_text(x, 368, 76, score, color, 750), _text(x + (114 if score > 9 else 60), 368, 30, "/ 10", "#c6d1ec"), _text(x, 406, 24, label)]
    for x, value, label in ((640, f"{r['totals']['prompts']:,}", "prompts"), (840, r["period"]["active_days"], "active days"), (990, clock, "busiest hour")):
        out += [_text(x, 360, 44, value, weight=700), _text(x, 398, 22, label, "#c6d1ec")]
    for h, n in enumerate(hours):
        size = max(4, 104 * n / top)
        out.append(f'<rect x="{64 + h * 44.8:.1f}" y="{548 - size:.1f}" width="38" height="{size:.1f}" rx="4" fill="{"#ff9a52" if h == peak else "#7ea6ff"}"/>')
    for h in (0, 6, 12, 18):
        out.append(_text(64 + h * 44.8, 582, 20, f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}", "#c6d1ec"))
    out += [_text(1136, 92, 26, "roast-my-prompts", "#fff", 700, "end"), "</svg>"]
    return "".join(out)
