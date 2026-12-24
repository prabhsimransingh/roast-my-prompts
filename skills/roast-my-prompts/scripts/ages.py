"""How many days each chat has been going, across every log still on this computer. Reads only, and keeps no message text."""
import datetime as dt
import glob
import json
import os
import re

STAMP = re.compile(r'"timestamp":\s?"(\d{4}-\d\d-\d\dT[^"]+)"')
WRAPPED = re.compile(r"(?s)<(system-reminder|local-command-\w+|command-\w+)>.*?</\1>")
QUIET_DAYS = 14
BIG = 200_000


def _is_prompt(o):
    """True when a person typed this. Older logs do not say who did, so fall back on the shape of the text."""
    if o.get("isMeta") or o.get("isCompactSummary"):
        return False
    origin = o.get("origin")
    if isinstance(origin, dict) and origin.get("kind") not in (None, "human"):
        return False
    content = (o.get("message") or {}).get("content")
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return False
        content = " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    text = WRAPPED.sub(" ", content or "").strip() if isinstance(content, str) else ""
    return bool(text) and not text.startswith(("<", "[Request interrupted", "[SCHEDULED TASK", "[SYSTEM NOTIFICATION", "Caveat:"))


def _read(path):
    """One chat's message times, which of them were prompts, its title, folder and size now."""
    sid = os.path.basename(path)[:-6]
    chat = dict(id=sid, title=None, folder="", times=[], prompts=set(), copied=0, size=0)
    last_reply, named = None, False
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            user, reply = '"type":"user"' in line or '"type": "user"' in line, '"type":"assistant"' in line or '"type": "assistant"' in line
            if not user and not reply:
                if 'itle"' in line:
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    if o.get("customTitle"):
                        chat["title"], named = o["customTitle"], True
                    elif o.get("aiTitle") and not named:
                        chat["title"] = o["aiTitle"]
                continue
            stamps = STAMP.findall(line)
            o = None
            if len(stamps) != 1 or (user and '"tool_result"' not in line):
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") not in ("user", "assistant") or not o.get("timestamp"):
                    continue
                stamps = [o["timestamp"]]
            chat["times"].append(stamps[0])
            if '"sessionId"' in line and sid not in line:
                chat["copied"] += 1
            if o and o.get("type") == "user" and _is_prompt(o):
                chat["prompts"].add(stamps[0])
                chat["folder"] = os.path.basename((o.get("cwd") or "").rstrip("/\\")) or chat["folder"]
            if reply and '"usage"' in line and "<synthetic>" not in line:
                last_reply = line
    if last_reply:
        try:
            u = (json.loads(last_reply).get("message") or {}).get("usage") or {}
            chat["size"] = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        except ValueError:
            pass
    return chat


def _advice(c):
    if c["quiet_days"] >= QUIET_DAYS:
        return f"Quiet for {c['quiet_days']} days. If you need it again, get a handoff note and use a new chat."
    if c["tokens_now"] >= BIG:
        return f"It now carries about {round(c['tokens_now'] / 1000)}K tokens into each step. Get a handoff note and start fresh."
    if c["active_days"] * 4 <= c["days"]:
        return "You drop in now and then. A new chat with a short note each time would be lighter."
    return "Still busy. Start fresh from a handoff note at the next milestone."


def longest(root, now=None, minimum=7, top=5):
    """Chats that ran for at least `minimum` days and were used on three or more of them, longest first: the longest ever, and those still in use."""
    now = now or dt.datetime.now().astimezone()
    chats = [_read(p) for p in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True) if "/subagents/" not in p.replace(os.sep, "/")]
    # A side chat starts with a copy of its parent's history. Read originals first and count each message once.
    chats = sorted((c for c in chats if c["times"]), key=lambda c: (c["copied"] > 0, min(c["times"]), c["id"]))
    seen, out = set(), []
    for c in chats:
        own = [t for t in c["times"] if t not in seen]
        seen.update(own)
        days = set()
        for t in own:
            try:
                days.add(dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone().date())
            except ValueError:
                continue
        if not days:
            continue
        first, last = min(days), max(days)
        row = dict(id=c["id"], title=c["title"] or "untitled", project=c["folder"] or "unknown", days=(last - first).days + 1, active_days=len(days),
                   prompts=len(c["prompts"].intersection(own)), first=first.isoformat(), last=last.isoformat(),
                   quiet_days=max(0, (now.date() - last).days), tokens_now=c["size"])
        if row["days"] >= minimum and len(days) >= 3 and row["prompts"]:
            out.append(dict(row, advice=_advice(row)))
    out.sort(key=lambda c: (-c["days"], -c["prompts"]))
    going = [c for c in out if c["quiet_days"] < QUIET_DAYS]
    return dict(count=len(out), over_30_days=sum(c["days"] > 30 for c in out),
                over_90_days=sum(c["days"] > 90 for c in out), over_180_days=sum(c["days"] > 180 for c in out),
                still_going=len(going), chats=out[:top], going=going[:top])
