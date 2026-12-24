#!/usr/bin/env python3
"""Analyze Claude Code session logs: when you work, what it costs, what to change.

Runs locally, uses only the Python standard library, makes no network calls, and
never writes to the logs. Prompt text is left out unless you pass --samples.

  python3 analyze_usage.py --days 30
  python3 analyze_usage.py --days 30 --json usage.json --save
  python3 analyze_usage.py --compare last
  python3 analyze_usage.py --demo --html demo.html     (invented data, nothing of yours)
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import statistics
import sys
import tempfile

from ages import longest
from roast import parting_shot, roast, style

HERE = os.path.dirname(os.path.abspath(__file__))
PRICES = os.path.join(HERE, "..", "assets", "prices.json")
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
PREMIUM = ("opus", "fable", "mythos")
LONG_CONTEXT = 200_000
HEALTHY_CONTEXT = 100_000

APPROVAL = re.compile(
    r"^(?!.*\b(what|how|why|where|which|when|who)\b)(yes|yep|yeah|y|ok|okay|sure|go|go ahead|do it|continue|proceed|approved?|"
    r"no|nope|not yet|not now|thanks?|thank you|done|stop|skip|perfect|great|good)\b[\s\w,.!]{0,25}$", re.I)
CORRECTION = re.compile(
    r"^(no,? (not|that|this isn|there (is|are)|bro\b|please|get|re-?plan)|not (that|what|this|like)|wrong|that'?s (not|wrong)|it'?s (not|still)|still (not|the same|broken)|"
    r"i (said|meant|asked)|why (did|didn'?t|are|is) (you|it|this)|undo|revert|you (missed|forgot|didn'?t)|"
    r"(try|do|check|test|run) (it |this )?again)", re.I)
HANDOFF = re.compile(r"^(Background \(from the session|\[Handoff|You are (a|an) (sub)?agent)", re.I)
SCHEDULED = re.compile(r"<scheduled-task|\[SCHEDULED TASK", re.I)
FILLER = frozenset("a an the is are was it its this that what whats to for of in on and or me my i you we our can could please "
                   "do does did now then so ok just with at be have has how show tell give".split())
SPECIFIC = re.compile(r"https?://|/[\w.-]+/|\.\w{2,4}\b|`|\d")


def load_prices(path):
    with open(path) as f:
        return json.load(f)


def price_for(model, prompt_tokens, prices):
    """Return (rates, exact). Falls back to the model's family, marked inexact."""
    name = (model or "").lower()
    table, exact = prices["models"], True
    entry = next((table[k] for k in sorted(table, key=len, reverse=True) if name.startswith(k)), None)
    if entry is None:
        exact = False
        family = next((f for f in prices["family_fallback"] if f in name), None)
        entry = table.get(prices["family_fallback"].get(family, "")) if family else None
    if entry is None:
        return None, False
    if "over" in entry and prompt_tokens > entry["over"]["prompt_tokens"]:
        return entry["over"], exact
    return entry, exact


def cost_of(call, prices, model=None):
    prompt = call["input"] + call["read"] + call["write5m"] + call["write1h"]
    rate, exact = price_for(model or call["model"], prompt, prices)
    if rate is None:
        return 0.0, False
    usd = (call["input"] * rate["input"] + call["output"] * rate["output"] + call["read"] * rate["cache_read"]
           + call["write5m"] * rate["cache_write_5m"] + call["write1h"] * rate["cache_write_1h"]) / 1e6
    return usd, exact


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
    return ""


def size_of(content):
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(len(c.get("text", "")) for c in content if isinstance(c, dict))
    return 0


def clean(text):
    text = re.sub(r"(?s)<(system-reminder|local-command-\w+|command-\w+)>.*?</\1>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def classify_trigger(o, raw):
    """What started this stretch of work: human, scheduled, agent, or None (not a prompt)."""
    kind = (o.get("origin") or {}).get("kind") if isinstance(o.get("origin"), dict) else None
    if SCHEDULED.search(raw):
        return "scheduled"
    if o.get("isCompactSummary"):
        return None
    if kind and kind != "human":
        return "agent"
    if o.get("isMeta"):
        return None
    if "<task-notification>" in raw or HANDOFF.match(clean(raw)):
        return "agent"
    text = clean(raw)
    if not text or text.startswith(("<", "[Request interrupted", "[SYSTEM NOTIFICATION", "Caveat:")):
        return None
    return "human"


def activity(tools):
    names = " ".join(tools)
    if any(t in ("Edit", "Write", "NotebookEdit", "MultiEdit") for t in tools):
        return "Writing files and code"
    if re.search(r"chrome|browser|computer-use|playwright", names, re.I):
        return "Browser and desktop control"
    if any(t in ("WebSearch", "WebFetch") for t in tools):
        return "Web research"
    if re.search(r"mail|calendar|outlook|gmail|slack|drive|threads", names, re.I):
        return "Email, calendar and docs"
    if any(t in ("Bash", "Read", "Grep", "Glob") for t in tools):
        return "Reading files and running commands"
    return "Conversation"


def new_turn(trigger, ts, sid, project, text=""):
    return dict(trigger=trigger, ts=ts, sid=sid, project=project, words=len(text.split()), text=text, calls=[], tools=[])


def slim(args):
    """Keep only the fields that show what was done, so large logs do not fill memory."""
    if not isinstance(args, dict):
        return {}
    kept = {k: args[k] for k in ("file_path", "status", "taskId", "todos", "items", "advance", "done") if k in args}
    if isinstance(args.get("command"), str) and "commit" in args["command"]:
        kept["command"] = args["command"]
    return kept


def parse_file(path, since, until, state):
    is_sub = "/subagents/" in path.replace(os.sep, "/")
    sid = os.path.basename(path)[:-6]
    turn, calls, results = None, {}, {}
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            # Skip bookkeeping entries without parsing them: they make up much of a large log.
            if line.startswith('{"') and '"assistant"' not in line and '"user"' not in line and 'itle"' not in line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                state["bad_lines"] += 1
                continue
            kind = o.get("type")
            if kind in ("custom-title", "ai-title"):
                title = o.get("customTitle") or o.get("aiTitle")
                if title and (kind == "custom-title" or sid not in state["titles"]):
                    state["titles"][sid] = title
                continue
            if kind not in ("user", "assistant") or not o.get("timestamp"):
                continue
            try:
                ts = dt.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).astimezone()
            except ValueError:
                continue
            msg = o.get("message") if isinstance(o.get("message"), dict) else {}
            content = msg.get("content")
            project = os.path.basename((o.get("cwd") or "").rstrip("/\\")) or "unknown"

            if kind == "user":
                blocks = content if isinstance(content, list) else []
                got = [b for b in blocks if isinstance(b, dict) and b.get("type") == "tool_result"]
                if got:
                    for b in got:
                        name = results.get(b.get("tool_use_id"))
                        key = ("r", b.get("tool_use_id"))
                        if since <= ts <= until and name and key not in state["seen"]:
                            state["seen"].add(key)
                            state["tool_chars"][name] += size_of(b.get("content"))
                            state["tool_errors"][name] += bool(b.get("is_error"))
                    continue
                raw = text_of(content)
                if "[Request interrupted" in raw and since <= ts <= until:
                    key = ("i", o.get("uuid"))
                    state["interrupts"] += key not in state["seen"]
                    state["seen"].add(key)
                trigger = None if is_sub else classify_trigger(o, raw)
                if trigger:
                    text = clean(raw) if trigger == "human" else ""
                    turn = new_turn(trigger, ts, sid, project, text)
                    key = ("p", o["timestamp"], raw[:80])
                    if since <= ts <= until and key not in state["seen"]:
                        state["seen"].add(key)
                        state["turns"].append(turn)
                continue

            mid = msg.get("id")
            if not mid or msg.get("model") == "<synthetic>":
                continue
            for b in content or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    results[b.get("id")] = b.get("name", "?")
            if not since <= ts <= until:
                continue
            u = msg.get("usage") or {}
            made = u.get("cache_creation") or {}
            w1h = made.get("ephemeral_1h_input_tokens", 0) or 0
            total_write = u.get("cache_creation_input_tokens", 0) or 0
            call = calls.get(mid)
            if call is None:
                call = calls[mid] = dict(id=mid, ts=ts, sid=sid, sub=is_sub, model=msg.get("model") or "unknown",
                                         project=project, tools=[], ids=set(), output=0, turn=turn,
                                         effort=o.get("effort"), skill=o.get("attributionSkill"))
            # One API message is logged once per content block, so keep the largest counts, never the sum.
            call["output"] = max(call["output"], u.get("output_tokens", 0) or 0)
            call.update(input=u.get("input_tokens", 0) or 0, read=u.get("cache_read_input_tokens", 0) or 0,
                        write1h=w1h, write5m=max(0, total_write - w1h))
            for b in content or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("id") not in call["ids"]:
                    call["ids"].add(b.get("id"))
                    call["tools"].append(b.get("name", "?"))
                    if ("u", b.get("id")) not in state["seen"]:
                        state["seen"].add(("u", b.get("id")))
                        state["uses"].append((ts, b.get("name", "?"), slim(b.get("input")), path))

    # Forked and resumed sessions copy history into new files; count each message once.
    fresh = [c for c in calls.values() if c["id"] not in state["calls"]]
    for c in fresh:
        state["calls"][c["id"]] = c
        if c["turn"] is not None:
            c["turn"]["calls"].append(c)
            c["turn"]["tools"].extend(c["tools"])


def share(part, whole):
    return round(100 * part / whole, 1) if whole else 0.0


def load(root, since, until, only_sid=None):
    """Read the logs once. Everything else is worked out from the result."""
    state = dict(seen=set(), calls={}, turns=[], titles={}, uses=[], tool_chars=collections.Counter(),
                 tool_errors=collections.Counter(), interrupts=0, bad_lines=0)
    files = [f for f in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True)
             if os.path.getmtime(f) >= since.timestamp() and (only_sid is None or only_sid in f)]
    for path in sorted(files, key=os.path.getmtime):
        parse_file(path, since, until, state)
    return state


def analyze(root, since, until, prices, project=None, only_sid=None):
    return summarize(load(root, since, until, only_sid), since, until, prices, project, only_sid)


def summarize(state, since, until, prices, project=None, only_sid=None):
    calls = [c for c in state["calls"].values() if c["ts"] >= since]
    turns = [t for t in state["turns"] if t["ts"] >= since]
    if project:
        calls = [c for c in calls if project.lower() in c["project"].lower()]
        turns = [t for t in turns if project.lower() in t["project"].lower()]
    if not calls:
        return None

    inexact = set()
    for c in calls:
        c["usd"], ok = cost_of(c, prices)
        c["prompt"] = c["input"] + c["read"] + c["write5m"] + c["write1h"]
        if not ok:
            inexact.add(c["model"])
    total = sum(c["usd"] for c in calls) or 1e-9
    tiered = {c["model"] for c in calls if c["usd"] - _base_tier_cost(c, prices) > 1e-9}
    human = [t for t in turns if t["trigger"] == "human"]

    models = {}
    for c in calls:
        m = models.setdefault(c["model"], collections.Counter())
        m.update(calls=1, usd=c["usd"], output=c["output"], read=c["read"], write=c["write5m"] + c["write1h"], input=c["input"])
    models = {k: dict(calls=int(v["calls"]), output_tokens=int(v["output"]), cache_read_tokens=int(v["read"]),
                      cache_write_tokens=int(v["write"]), fresh_input_tokens=int(v["input"]),
                      cost_share_pct=share(v["usd"], total), api_equivalent_usd=round(v["usd"], 2))
              for k, v in sorted(models.items(), key=lambda kv: -kv[1]["usd"])}

    hours, days = collections.Counter(), collections.Counter()
    grid = {d: [0] * 24 for d in DAYS}
    for t in human:
        grid[DAYS[t["ts"].weekday()]][t["ts"].hour] += 1
        hours[t["ts"].hour] += 1
        days[DAYS[t["ts"].weekday()]] += 1

    bands = collections.OrderedDict((b, [0, 0.0]) for b in ("under 50K", "50-100K", "100-200K", "200-500K", "over 500K"))
    for c in calls:
        p = c["prompt"]
        b = ("under 50K" if p < 5e4 else "50-100K" if p < 1e5 else "100-200K" if p < 2e5
             else "200-500K" if p < 5e5 else "over 500K")
        bands[b][0] += 1
        bands[b][1] += c["usd"]

    sessions = {}
    for c in calls:
        s = sessions.setdefault(c["sid"], dict(usd=0.0, calls=0, peak=0, project=c["project"], sub=c["sub"], prompts=0))
        s["usd"] += c["usd"]
        s["calls"] += 1
        s["peak"] = max(s["peak"], c["prompt"])
    for t in human:
        if t["sid"] in sessions:
            sessions[t["sid"]]["prompts"] += 1
    ranked = sorted(sessions.items(), key=lambda kv: -kv[1]["usd"])
    main = [s for s in sessions.values() if not s["sub"]]

    trig = collections.Counter()
    for c in calls:
        trig["subagents" if c["sub"] else (c["turn"] or {}).get("trigger", "unattributed")] += c["usd"]

    acts = collections.defaultdict(lambda: [0, 0.0])
    light_n, light_usd, light_alt = 0, 0.0, 0.0
    for t in turns:
        usd = sum(c.get("usd", 0) for c in t["calls"])
        a = acts[activity(t["tools"])]
        a[0] += 1
        a[1] += usd
        # Light = little output and few tools: the kind of request a mid-tier model usually handles.
        if (t["calls"] and t["trigger"] == "human" and len(t["tools"]) <= 3 and sum(c["output"] for c in t["calls"]) <= 1500
                and not any(x in ("Edit", "Write") for x in t["tools"])
                and all(any(p in c["model"] for p in PREMIUM) for c in t["calls"])):
            light_n += 1
            light_usd += usd
            light_alt += sum(cost_of(c, prices, prices["mid_tier"])[0] for c in t["calls"])

    long_calls = [c for c in calls if c["prompt"] > LONG_CONTEXT]
    long_excess = sum(_read_cost(c, prices) * (1 - HEALTHY_CONTEXT / c["prompt"])
                      for c in long_calls)
    cold = _cold_cache(calls, prices)
    switches, switch_usd = _model_switches(calls, prices)
    surcharge = sum(max(0, c["usd"] - _base_tier_cost(c, prices)) for c in calls)

    words = sorted(t["words"] for t in human)
    approvals = [t for t in human if APPROVAL.match(t["text"])]
    short = [t for t in human if t["words"] <= 5 and not APPROVAL.match(t["text"]) and not SPECIFIC.search(t["text"])]
    fixes = [t for t in human if CORRECTION.match(t["text"])]
    groups = collections.defaultdict(list)
    for t in human:
        key = frozenset(re.findall(r"\w+", t["text"].lower().replace("'", ""))) - FILLER
        if 2 <= t["words"] <= 25 and key and not APPROVAL.match(t["text"]):
            groups[key].append(t["text"])
    repeats = sorted(((v[0], len(v)) for v in groups.values() if len(v) >= 3), key=lambda x: -x[1])

    tools = collections.Counter(x for c in calls for x in c["tools"])
    effort = collections.Counter()
    for c in calls:
        effort[c["effort"] or "not recorded"] += c["usd"]
    active = {t["ts"].date() for t in human}
    out = dict(
        schema=1, generated=until.isoformat(timespec="seconds"), timezone=str(until.tzname()),
        period=dict(start=since.date().isoformat(), end=until.date().isoformat(), days=max(1, (until - since).days),
                    active_days=len(active)),
        totals=dict(prompts=len(human), sessions=len([s for s in main if s["prompts"]]), model_calls=len(calls),
                    tool_calls=sum(tools.values()), interrupts=state["interrupts"],
                    api_equivalent_usd=round(total, 2), usd_per_prompt=round(total / max(1, len(human)), 3)),
        time=dict(by_hour={str(h): hours[h] for h in range(24)}, by_day={d: days[d] for d in DAYS}, grid=grid,
                  evening_8pm_midnight_pct=share(sum(hours[h] for h in range(20, 24)), len(human)),
                  weekend_pct=share(days["Sat"] + days["Sun"], len(human))),
        models=models, context=dict(
            median_tokens=int(statistics.median(c["prompt"] for c in calls)),
            bands={k: dict(calls=v[0], cost_share_pct=share(v[1], total)) for k, v in bands.items()},
            cache_read_pct_of_input=share(sum(c["read"] for c in calls), sum(c["prompt"] for c in calls)),
            cache_read_cost_pct=share(sum(_read_cost(c, prices) for c in calls), total),
            top3_sessions_cost_pct=share(sum(s["usd"] for _, s in ranked[:3]), total),
            sessions_over_30_prompts=sum(s["prompts"] > 30 for s in main)),
        started_by={k: share(v, total) for k, v in trig.most_common()},
        activities={k: dict(turns=v[0], cost_share_pct=share(v[1], total))
                    for k, v in sorted(acts.items(), key=lambda kv: -kv[1][1])},
        effort={k: share(v, total) for k, v in effort.most_common()},
        prompts=dict(median_words=words[len(words) // 2] if words else 0, short=len(short),
                     short_pct=share(len(short), len(human)), approvals_pct=share(len(approvals), len(human)),
                     corrections=len(fixes), corrections_pct=share(len(fixes), len(human)),
                     over_300_words=sum(w > 300 for w in words), repeated_requests=len(repeats)),
        tools=dict(top={pretty_tool(k): v for k, v in tools.most_common(12)}, errors=sum(state["tool_errors"].values()),
                   error_pct=share(sum(state["tool_errors"].values()), sum(tools.values())),
                   largest_outputs_tokens_est={pretty_tool(k): v // 4 for k, v in state["tool_chars"].most_common(8)}),
        top_sessions=[dict(title=state["titles"].get(k, "untitled"), project=v["project"], prompts=v["prompts"],
                           cost_share_pct=share(v["usd"], total), peak_context=v["peak"])
                      for k, v in ranked if not v["sub"]][:8],
        heaviest_windows=limit_windows(calls, state["titles"]),
        opportunities=dict(
            light_turns_on_premium=dict(count=light_n, cost_share_pct=share(light_usd, total),
                                        max_saving_pct=share(max(0, light_usd - light_alt), total)),
            long_context=dict(calls=len(long_calls), max_saving_pct=share(long_excess, total)),
            cold_cache=dict(restarts=cold[0], cost_share_pct=share(cold[1], total)),
            model_switches=dict(count=switches, cost_share_pct=share(switch_usd, total)),
            long_prompt_surcharge_pct=share(surcharge, total)),
        notes=dict(estimated_prices_for=sorted(inexact), long_prompt_models=sorted(tiered), prices_checked=prices["checked"], unreadable_lines=state["bad_lines"]),
    )
    out["level"] = level(out, calls)
    out["style"], out["roast"] = style(out), roast(out)
    if only_sid:
        out["session"] = session_block(out, calls, turns, state, [u[1:] for u in state["uses"]], only_sid)
    out["_samples"] = dict(short=[t["text"] for t in short], corrections=[t["text"] for t in fixes],
                           repeated=[f"{n}x {p}" for p, n in repeats], recent=[t["text"] for t in human[-400:]])
    return out


def current_session(root):
    """The most recently used chat in the logs, skipping subagent files."""
    tops = [f for f in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True)
            if "/subagents/" not in f.replace(os.sep, "/")]
    return os.path.basename(max(tops, key=os.path.getmtime))[:-6] if tops else None


def session_block(out, calls, turns, state, uses, sid):
    """What one chat cost, and what it produced."""
    starts = [t["ts"] for t in turns] or [c["ts"] for c in calls]
    return dict(id=sid, title=next((t for k, t in state["titles"].items() if k.startswith(sid)), "untitled"),
                minutes=round((max(c["ts"] for c in calls) - min(starts)).total_seconds() / 60),
                prompts=out["totals"]["prompts"], usd=out["totals"]["api_equivalent_usd"],
                peak_tokens=max(c["prompt"] for c in calls), outcomes=tally(uses))


OUTCOMES = [("files_changed", "files changed"), ("steps_done", "plan steps finished"), ("commits", "git commits"),
            ("drafts_created", "drafts written"), ("uploads", "files uploaded"), ("web_lookups", "web lookups"),
            ("scheduled_changes", "schedule changes"), ("published", "published by a connector"), ("messages_sent", "sent by a connector")]
OUTCOME_NOTE = ("Counts what the logs record directly. Files written by shell commands, and anything sent or posted by "
                "clicking in a browser, are not included.")


def tally(uses):
    """What the tool calls produced. Plans are replayed, since most steps are ticked off one at a time."""
    names = collections.Counter(n for n, _, _ in uses)

    def count(pattern):
        return sum(v for k, v in names.items() if re.search(pattern, k))

    paths = {i["file_path"] for n, i, _ in uses if n in ("Write", "Edit", "MultiEdit", "NotebookEdit") and i.get("file_path")}
    steps, plans, commits = set(), {}, 0
    for n, i, f in uses:
        if n == "Bash" and re.search(r"\bgit\b[^|;&\n]*\scommit\b", str(i.get("command", ""))):
            commits += 1
        elif n == "TaskUpdate" and i.get("status") == "completed":
            steps.add((f, i.get("taskId")))
        elif n == "TodoWrite" or n.endswith("update_plan"):
            items = i.get("todos") or i.get("items")
            if isinstance(items, list):
                plans[f] = [dict(x) for x in items if isinstance(x, dict)]
            else:
                plan = plans.get(f, [])
                done = {k for k in i.get("done") or [] if isinstance(k, int)}
                for k, x in enumerate(plan, 1):
                    if k in done or (i.get("advance") and x.get("status") == "in_progress"):
                        x["status"] = "completed"
                if i.get("advance"):
                    following = next((x for x in plan if x.get("status") == "pending"), None)
                    if following:
                        following["status"] = "in_progress"
            steps |= {(f, x.get("content")) for x in plans.get(f, []) if x.get("status") == "completed"}
    return dict(files_changed=len(paths), steps_done=len(steps), commits=commits, drafts_created=count(r"create_\w*draft"),
                uploads=count(r"file_upload|upload_file"), web_lookups=count(r"^Web(Search|Fetch)$"),
                scheduled_changes=count(r"(create|update)_scheduled_task"), published=count(r"__publish"),
                messages_sent=count(r"send_(mail|message|draft)$|__(reply|forward)$"))


def outcome_line(oc):
    return ", ".join(f"{oc[k]} {label}" for k, label in OUTCOMES if oc[k]) or "nothing the logs record directly"


def pretty_tool(name):
    """Connector tools carry long ids; show only the readable part."""
    return name.split("__", 2)[2] if name.startswith("mcp__") and name.count("__") >= 2 else name


def last_day(state, until, prices):
    """What happened in the last 24 hours, across all chats."""
    since = until - dt.timedelta(hours=24)
    day = summarize(state, since, until, prices)
    t = day["totals"] if day else {}
    return dict(prompts=t.get("prompts", 0), chats=t.get("sessions", 0), usd=t.get("api_equivalent_usd", 0.0),
                outcomes=tally([u[1:] for u in state["uses"] if u[0] >= since]),
                top=[dict(title=x["title"], prompts=x["prompts"], cost_share_pct=x["cost_share_pct"])
                     for x in (day["top_sessions"][:3] if day else [])])


def _read_cost(call, prices):
    rate, _ = price_for(call["model"], call["prompt"], prices)
    return call["read"] * rate["cache_read"] / 1e6 if rate else 0.0


def _cold_cache(calls, prices):
    """Calls that rebuilt a big cache after a pause long enough for it to expire."""
    count, usd, last = 0, 0.0, {}
    for c in sorted(calls, key=lambda c: c["ts"]):
        prev = last.get(c["sid"])
        last[c["sid"]] = c
        written = c["write5m"] + c["write1h"]
        if prev is None or c["sub"] or written < 20_000 or written < 0.5 * c["prompt"]:
            continue
        limit = 3600 if prev["write1h"] or c["write1h"] else 300
        if (c["ts"] - prev["ts"]).total_seconds() > limit:
            rate, _ = price_for(c["model"], c["prompt"], prices)
            if rate:
                count += 1
                usd += (c["write5m"] * rate["cache_write_5m"] + c["write1h"] * rate["cache_write_1h"]) / 1e6
    return count, usd


def level(r, calls):
    """A transparent rule of thumb: which features are used, and how efficiently."""
    def item(name, value, one, two, detail, low_is_good=False):
        pts = (2 if value <= two else 1 if value <= one else 0) if low_is_good else (2 if value >= two else 1 if value >= one else 0)
        return dict(name=name, points=pts, detail=detail)

    skills = {c["skill"] for c in calls if c["skill"]}
    servers = {x.split("__")[1] for c in calls for x in c["tools"] if x.startswith("mcp__") and x.count("__") >= 2}
    used = [m for m, v in r["models"].items() if v["cost_share_pct"] >= 2]
    sub, sched = r["started_by"].get("subagents", 0), r["started_by"].get("scheduled", 0)
    o, big = r["opportunities"], sum(r["context"]["bands"][b]["cost_share_pct"] for b in ("200-500K", "over 500K"))
    breadth = [item("Skills", len(skills), 1, 4, f"{len(skills)} used"),
               item("Connectors and tool servers", len(servers), 1, 4, f"{len(servers)} used"),
               item("Subagents", sub, 0.1, 3, f"{sub}% of usage"), item("Scheduled tasks", sched, 0.1, 3, f"{sched}% of usage"),
               item("More than one model", len(used), 2, 3, f"{len(used)} in regular use")]
    efficiency = [item("Chat length", big, 45, 20, f"{big:.0f}% of usage in chats over 200K tokens", True),
                  item("Breaks", o["cold_cache"]["cost_share_pct"], 18, 8, f"{o['cold_cache']['cost_share_pct']}% spent reloading chats", True),
                  item("Model fit", o["light_turns_on_premium"]["cost_share_pct"], 12, 5, f"{o['light_turns_on_premium']['cost_share_pct']}% on quick premium requests", True),
                  item("Few redos", r["prompts"]["corrections_pct"], 8, 3, f"{r['prompts']['corrections_pct']}% corrections", True),
                  item("Clean tool runs", r["tools"]["error_pct"], 8, 4, f"{r['tools']['error_pct']}% errors", True)]
    b, f = sum(i["points"] for i in breadth), sum(i["points"] for i in efficiency)
    name = "Getting started" if b <= 2 else "Regular" if b <= 5 else "Expert" if b >= 9 and f >= 9 else "Advanced"
    habit = "efficient habits" if f >= 8 else "habits with room to improve" if f >= 5 else "habits that waste a lot of usage"
    return dict(name=name, summary=f"{name} user, with {habit}.", breadth=dict(score=b, max=10, items=breadth),
                efficiency=dict(score=f, max=10, items=efficiency))


def limit_windows(calls, titles, hours=5):
    """Approximate plan windows: each starts at the first call after the previous one ended."""
    windows = []
    for c in sorted(calls, key=lambda c: c["ts"]):
        if not windows or c["ts"] >= windows[-1]["start"] + dt.timedelta(hours=hours):
            windows.append(dict(start=c["ts"], usd=0.0, chats=collections.Counter()))
        windows[-1]["usd"] += c["usd"]
        windows[-1]["chats"][c["sid"]] += c["usd"]
    if not windows:
        return []
    typical = statistics.median(w["usd"] for w in windows) or 1e-9
    top = sorted(windows, key=lambda w: -w["usd"])[:3]
    return [dict(start=w["start"].strftime("%a %b %d %H:%M"), times_typical=round(w["usd"] / typical, 1),
                 chats=len(w["chats"]), top_chat=titles.get(w["chats"].most_common(1)[0][0], "untitled"),
                 top_chat_pct=share(w["chats"].most_common(1)[0][1], w["usd"])) for w in top]


def _model_switches(calls, prices):
    """Big cache rebuilds right after the model changed mid-chat (each model keeps its own cache)."""
    count, usd, last = 0, 0.0, {}
    for c in sorted(calls, key=lambda c: c["ts"]):
        prev = last.get(c["sid"])
        last[c["sid"]] = c
        written = c["write5m"] + c["write1h"]
        if prev and not c["sub"] and prev["model"] != c["model"] and written >= 20_000 and written >= 0.5 * c["prompt"]:
            limit = 3600 if prev["write1h"] or c["write1h"] else 300
            rate, _ = price_for(c["model"], c["prompt"], prices)
            if rate and (c["ts"] - prev["ts"]).total_seconds() <= limit:
                count += 1
                usd += (c["write5m"] * rate["cache_write_5m"] + c["write1h"] * rate["cache_write_1h"]) / 1e6
    return count, usd


def _base_tier_cost(call, prices):
    """What the call would cost without a long-prompt price tier."""
    rate, _ = price_for(call["model"], 0, prices)
    if not rate:
        return call["usd"]
    return (call["input"] * rate["input"] + call["output"] * rate["output"] + call["read"] * rate["cache_read"]
            + call["write5m"] * rate["cache_write_5m"] + call["write1h"] * rate["cache_write_1h"]) / 1e6


def bar(n, top, width=24):
    return "#" * round(width * n / top) if top else ""


def render(r):
    t, c, p, o = r["totals"], r["context"], r["prompts"], r["opportunities"]
    L = [f"# Roast My Prompts: {r['period']['start']} to {r['period']['end']}", "",
         f"{t['prompts']} prompts in {t['sessions']} sessions on {r['period']['active_days']} active days. "
         f"{t['model_calls']:,} model calls, {t['tool_calls']:,} tool calls, {t['interrupts']} interruptions.",
         f"API-equivalent value: ${t['api_equivalent_usd']:,.2f} (${t['usd_per_prompt']} per prompt). "
         "On a subscription this is a yardstick for comparing work, not your bill.", ""]
    L += ["## The roast"] + [f"- {x['line']} Fix: {x['fix']}" for x in r["roast"]] + ([f"- Parting shot: {r['parting_shot']}"] if r.get("parting_shot") else []) + [""]
    lv = r["level"]
    L += [f"## Level: {lv['name']}", f"Features {lv['breadth']['score']}/10, efficiency {lv['efficiency']['score']}/10 (a rule of thumb). "
          + "; ".join(f"{i['name']} {i['points']}/2 ({i['detail']})" for i in lv["breadth"]["items"] + lv["efficiency"]["items"]), ""]
    L += ["## Opportunities (upper limits; they overlap, so do not add them)",
          f"- Long chats: {o['long_context']['calls']:,} calls ran above 200K tokens. Keeping them near 100K could save up to {o['long_context']['max_saving_pct']}%.",
          f"- Model choice: {o['light_turns_on_premium']['count']} light requests used a premium model ({o['light_turns_on_premium']['cost_share_pct']}% of cost). A mid-tier model could save up to {o['light_turns_on_premium']['max_saving_pct']}%.",
          f"- Long pauses: {o['cold_cache']['restarts']} times a big chat was resumed after its cache expired ({o['cold_cache']['cost_share_pct']}% of cost).",
          f"- Switching model mid-chat: {o['model_switches']['count']} big rebuilds ({o['model_switches']['cost_share_pct']}% of cost).",
          f"- Long-prompt pricing: {o['long_prompt_surcharge_pct']}% of cost was the higher rate for long prompts" + (f" on {', '.join(r['notes']['long_prompt_models'])}." if r["notes"]["long_prompt_models"] else "."), ""]
    L += ["## When you work", f"8 PM to midnight: {r['time']['evening_8pm_midnight_pct']}% of prompts. Weekends: {r['time']['weekend_pct']}%.", "```"]
    top = max(r["time"]["by_hour"].values() or [0])
    L += [f"{int(h):02d}:00 {n:4d} {bar(n, top)}" for h, n in r["time"]["by_hour"].items() if n]
    top = max(r["time"]["by_day"].values() or [0])
    L += [""] + [f"{d}   {n:4d} {bar(n, top)}" for d, n in r["time"]["by_day"].items()] + ["```", ""]
    L += ["## Models", "| Model | Calls | Cost share | Output tokens |", "|---|---|---|---|"]
    L += [f"| {k} | {v['calls']:,} | {v['cost_share_pct']}% | {v['output_tokens']:,} |" for k, v in r["models"].items()]
    L += ["", "Effort: " + ", ".join(f"{k} {v}%" for k, v in r["effort"].items()), ""]
    L += ["## Where the cost goes", "| Activity | Requests | Cost share |", "|---|---|---|"]
    L += [f"| {k} | {v['turns']} | {v['cost_share_pct']}% |" for k, v in r["activities"].items()]
    L += ["", "Started by: " + ", ".join(f"{k} {v}%" for k, v in r["started_by"].items()), ""]
    L += ["## Chat size", f"Typical call: {c['median_tokens']:,} tokens. Re-reading earlier context is {c['cache_read_cost_pct']}% of cost. "
          f"The three biggest chats are {c['top3_sessions_cost_pct']}% of cost; {c['sessions_over_30_prompts']} chats passed 30 prompts.",
          "| Tokens per call | Calls | Cost share |", "|---|---|---|"]
    L += [f"| {k} | {v['calls']:,} | {v['cost_share_pct']}% |" for k, v in c["bands"].items()]
    L += ["", "| Biggest chats | Prompts | Peak tokens | Cost share |", "|---|---|---|---|"]
    L += [f"| {s['title'].replace('|', '/')} | {s['prompts']} | {s['peak_context']:,} | {s['cost_share_pct']}% |" for s in r["top_sessions"]]
    if r["heaviest_windows"]:
        L += ["", "| Heaviest 5-hour stretches (approximate) | Compared with typical | Chats and agents | Biggest one |", "|---|---|---|---|"]
        L += [f"| {w['start']} | {w['times_typical']}x | {w['chats']} | {w['top_chat'].replace('|', '/')} ({w['top_chat_pct']}%) |" for w in r["heaviest_windows"]]
    L += ["", "## Prompts", f"Median {p['median_words']} words. {p['short']} ({p['short_pct']}%) were five words or fewer with no file, link or number (often fine as follow-ups). "
          f"{p['corrections']} ({p['corrections_pct']}%) looked like corrections or retries. {p['approvals_pct']}% were quick approvals, which are fine. "
          f"{p['repeated_requests']} requests came up three or more times.", ""]
    L += ["## Tools", f"{r['tools']['errors']} errors ({r['tools']['error_pct']}% of calls).",
          "Largest outputs added to chats (estimated tokens): " + ", ".join(f"{k} {v:,}" for k, v in r["tools"]["largest_outputs_tokens_est"].items()), ""]
    if r.get("longest", {}).get("chats"):
        x = r["longest"]
        L += ["## Longest-running chats", f"Every chat still on this computer, not just this period. {x['over_30_days']} ran for more than 30 days, {x['over_90_days']} for more than 90 and "
              f"{x['over_180_days']} for more than 180. {x['still_going']} that have run for a week or more were used in the last two weeks."]
        for name, group in (("Still going", x["going"]), ("Longest ever", x["chats"] if x["chats"] != x["going"] else [])):
            if group:
                L += ["", f"| {name} | Days | Active days | Prompts | Last used | Suggestion |", "|---|---|---|---|---|---|"]
                L += [f"| {c['title'].replace('|', '/')} | {c['days']} | {c['active_days']} | {c['prompts']} | {c['last']} | {c['advice']} |" for c in group]
        L += [""]
    if r.get("achieved"):
        ach = r["achieved"]
        L += ["## Last 24 hours", f"{ach['prompts']} prompts in {ach['chats']} chats, ${ach['usd']:,.2f} API-equivalent.",
              f"Recorded results: {outcome_line(ach['outcomes'])}.", OUTCOME_NOTE, ""]
    if r.get("session"):
        x = r["session"]
        L += ["## This chat", f"{x['title']}: {x['prompts']} prompts over {x['minutes']} minutes, ${x['usd']:,.2f} API-equivalent, "
              f"largest step {x['peak_tokens']:,} tokens.", f"Recorded results: {outcome_line(x['outcomes'])}.", OUTCOME_NOTE, ""]
    n = r["notes"]
    L += [f"_Prices checked {n['prices_checked']}." + (f" Estimated from the same family for: {', '.join(n['estimated_prices_for'])}." if n["estimated_prices_for"] else "") + "_"]
    return "\n".join(L)


FLAT = [("Prompts per active day", lambda r: r["totals"]["prompts"] / max(1, r["period"]["active_days"])),
        ("API-equivalent $ per prompt", lambda r: r["totals"]["usd_per_prompt"]),
        ("Typical tokens per call", lambda r: r["context"]["median_tokens"]),
        ("Very short prompts %", lambda r: r["prompts"]["short_pct"]), ("Corrections %", lambda r: r["prompts"]["corrections_pct"]),
        ("Long-chat saving available %", lambda r: r["opportunities"]["long_context"]["max_saving_pct"]),
        ("Light requests on premium, % of cost", lambda r: r["opportunities"]["light_turns_on_premium"]["cost_share_pct"]),
        ("Tool error %", lambda r: r["tools"]["error_pct"]), ("8 PM to midnight %", lambda r: r["time"]["evening_8pm_midnight_pct"])]


def _measure(get, snap):
    """One number from a snapshot, or None when an older version did not save it."""
    try:
        v = get(snap)
    except (KeyError, TypeError, IndexError):
        return None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def compare(old, new):
    L = [f"## Change since {old['period']['end']}", "| Measure | Before | Now |", "|---|---|---|"]
    rows = []
    for label, get in FLAT:
        a, b = _measure(get, old), _measure(get, new)
        if a is not None and b is not None:
            rows.append(f"| {label} | {a:,.2f} | {b:,.2f} |")
    return "\n".join(L + rows)


def _long_share(s):
    return sum(s["context"]["bands"][b]["cost_share_pct"] for b in ("200-500K", "over 500K"))


# The rematch: label, how to read it from a snapshot, whether higher is better, and how to show it.
REMATCH = [
    ("Efficiency score", lambda s: s["level"]["efficiency"]["score"], True, "{:g} of 10"),
    ("Share of usage in chats over 200K tokens", _long_share, False, "{:.1f}%"),
    ("Share of usage spent reloading chats after breaks", lambda s: s["opportunities"]["cold_cache"]["cost_share_pct"], False, "{:.1f}%"),
    ("Share of very short prompts", lambda s: s["prompts"]["short_pct"], False, "{:.1f}%"),
    ("Share of corrections", lambda s: s["prompts"]["corrections_pct"], False, "{:.1f}%"),
]


def latest_snapshot(folder, period):
    """The newest snapshot that is fair to compare: same number of days, saved on an earlier date."""
    found = sorted(glob.glob(os.path.join(folder, "*.json")), reverse=True)
    for path in found:
        try:
            with open(path, encoding="utf-8") as f:
                old = json.load(f)["period"]
            if old["days"] == period["days"] and old["end"] < period["end"]:
                return path
        except (ValueError, KeyError, TypeError, OSError):
            continue
    return found[0] if found else None  # so the message can explain why it can't be compared


def rematch(old, new):
    """How the measures moved since an earlier snapshot of the same length. None when they can't be compared fairly."""
    try:
        if old["period"]["days"] != new["period"]["days"] or old["period"]["end"] == new["period"]["end"]:
            return None
        since = str(old["period"]["end"])
    except (KeyError, TypeError):
        return None
    rows = []
    for label, get, higher_better, fmt in REMATCH:
        before, now = _measure(get, old), _measure(get, new)
        if before is None or now is None:
            continue
        change = now - before
        if abs(change) < 1:
            word = "same"
        else:
            word = "better" if (change > 0) == higher_better else "worse"
        rows.append(dict(label=label, before=fmt.format(before), now=fmt.format(now), word=word))
    if len(rows) < 3:
        return None
    return dict(since=since, rows=rows, summary=_rematch_summary(rows, since))


def _rematch_summary(rows, since):
    better = sum(x["word"] == "better" for x in rows)
    worse = sum(x["word"] == "worse" for x in rows)
    n = len(rows)
    if not better and not worse:
        return f"Nothing has moved much since {since}: all {n} measures are about the same."
    if not worse:
        return f"Good news: {better} of {n} measures improved since {since}."
    if not better:
        return f"Not a clean win: {worse} of {n} measures got worse since {since}. The rows below show where."
    if better > worse:
        return f"Mostly good news: {better} of {n} measures improved since {since}, and {worse} got worse."
    if worse > better:
        return f"Mostly a step back: {worse} of {n} measures got worse since {since}, and {better} improved."
    return f"A mixed result since {since}: {better} improved and {worse} got worse."


def rematch_text(rm):
    L = [f"## The rematch (since {rm['since']})", rm["summary"], "", "| Measure | Before | Now | Result |", "|---|---|---|---|"]
    return "\n".join(L + [f"| {x['label']} | {x['before']} | {x['now']} | {x['word']} |" for x in rm["rows"]])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    base = os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude"))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--root", default=os.path.join(base, "projects"), help="folder of session logs")
    ap.add_argument("--project", help="only projects whose folder name contains this")
    ap.add_argument("--session", metavar="ID", help="deep analysis of one chat: its id (or the start of it). 'latest' means the most recently active chat, which may be a scheduled run")
    ap.add_argument("--json", metavar="FILE", help="also write the full numbers as JSON")
    ap.add_argument("--html", metavar="FILE", help="also write a visual report page")
    ap.add_argument("--advice", metavar="FILE", help="coaching notes (JSON) to include in the visual report")
    ap.add_argument("--save", action="store_true", help="keep a snapshot (numbers only) for later comparison")
    ap.add_argument("--compare", metavar="FILE", help="snapshot to compare with, or 'last'")
    ap.add_argument("--samples", type=int, default=0, metavar="N", help="print up to N of your own prompts per group (private)")
    ap.add_argument("--redact", action="store_true", help="hide chat titles and project names, for sharing")
    ap.add_argument("--prices", default=PRICES)
    ap.add_argument("--card", metavar="FILE", help="write a shareable results card (SVG) with no private details")
    ap.add_argument("--heat", choices=["mild", "medium", "crispy"], default="medium", help="how hard to roast: one joke, up to three, or up to five and a parting shot")
    ap.add_argument("--demo", action="store_true", help="use invented data, to see what a report looks like")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    demo_dir, earlier = None, None
    if a.demo:
        import demo
        demo_dir = tempfile.TemporaryDirectory()
        a.root, a.advice, a.save, a.compare = demo.write(demo_dir.name), a.advice or demo.ADVICE, False, None
        earlier = demo.earlier
    if a.days < 1:
        ap.error("--days must be at least 1")
    if not os.path.isdir(a.root):
        sys.exit(f"No session logs at {a.root}. Pass --root, or run this where you use Claude Code.")
    until = dt.datetime.now().astimezone()
    only = None
    if a.session:
        only = current_session(a.root) if a.session == "latest" else a.session
        if not only:
            sys.exit("No chats found in the logs.")
    window = (until - dt.timedelta(days=a.days), until)
    prices = load_prices(a.prices)
    state = load(a.root, *window, only)
    r = summarize(state, *window, prices, a.project, only)
    if r is None:
        sys.exit(f"No Claude activity found in the last {a.days} days" + (" for that chat." if only else "."))
    samples = r.pop("_samples")
    if only is None and not a.project:
        r["longest"] = longest(a.root, until)
    r["roast"] = roast(r, a.heat)
    if a.heat == "crispy" and r["roast"][0]["key"] != "none":
        r["parting_shot"] = parting_shot(r)
    if only is None:
        r["achieved"] = last_day(state, until, prices)
    snapshots = os.path.join(base, "roast-my-prompts")
    previous = earlier(r) if earlier else None
    if a.compare:
        path = a.compare
        if path == "last":
            path = latest_snapshot(snapshots, r["period"])
        if path:
            with open(path) as f:
                previous = json.load(f)
    safe = json.loads(json.dumps(r))
    for i, s in enumerate(safe["top_sessions"], 1):
        s["title"], s["project"] = f"Chat {i}", "hidden"
    for w in safe["heaviest_windows"]:
        w["top_chat"] = "hidden"
    if a.redact and "session" in safe:
        safe["session"].update(title="hidden", id="hidden")
    if a.redact and "achieved" in safe:
        for i, t in enumerate(safe["achieved"]["top"], 1):
            t["title"] = f"Chat {i}"
    names = {}
    for c in safe.get("longest", {}).get("chats", []) + safe.get("longest", {}).get("going", []):
        c.update(title=names.setdefault(c["id"], f"Chat {len(names) + 1}"), project="hidden")
        c["id"] = "hidden"
    print(render(safe if a.redact else r))
    rm = rematch(previous, r) if previous else None
    if previous and previous["period"]["end"] == r["period"]["end"]:
        print("\nThe last snapshot is from today, so there is nothing to compare yet.")
    elif previous and previous["period"]["days"] != r["period"]["days"]:
        print(f"\nThe last snapshot covers {previous['period']['days']} days, so it can't be compared fairly with {r['period']['days']}. Use --days {previous['period']['days']}.")
    elif previous:
        print("\n" + compare(previous, r))
        if rm:
            print("\n" + rematch_text(rm))
    elif a.compare:
        print("\nNo earlier snapshot to compare with yet. Run with --save to start one.")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(safe if a.redact else r, f, indent=2)
    if a.html:
        import report
        advice = None
        if a.advice and a.redact:
            print("\nCoaching notes were left out, because they can quote private prompts.")
        elif a.advice:
            with open(a.advice, encoding="utf-8") as f:
                advice = json.load(f)
        with open(a.html, "w", encoding="utf-8") as f:
            f.write(report.build(safe if a.redact else r, advice, rm))
        print(f"\nVisual report: {os.path.abspath(a.html)}")
    if a.card:
        import card
        with open(a.card, "w", encoding="utf-8") as f:
            f.write(card.build(r))
        print(f"\nShareable card: {os.path.abspath(a.card)}")
    if a.save:
        os.makedirs(snapshots, exist_ok=True)
        path = os.path.join(snapshots, until.strftime("%Y-%m-%d-%H%M%S") + ".json")
        with open(path, "w") as f:
            json.dump(safe, f, indent=2)
        print(f"\nSnapshot saved: {path}")
    if a.samples and not a.redact:
        print("\n## Private samples (do not share)")
        for name, items in samples.items():
            picked = items if name != "recent" else items[::max(1, len(items) // a.samples)]
            print(f"\n### {name}\n" + "\n".join("- " + s[:160] for s in picked[:a.samples]))


if __name__ == "__main__":
    main()
