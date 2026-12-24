"""Invented logs for a fictional user, so anyone can see a report without sharing their own."""
import copy
import datetime as dt
import json
import os
import random

CHATS = [("Checkout redesign", "shop-web", 52), ("Fix flaky payment tests", "shop-api", 28), ("Launch blog post", "marketing", 24),
         ("Search ranking experiment", "shop-api", 36), ("Customer interview notes", "research", 18), ("Quarterly planning", "docs", 16),
         ("Image upload service", "shop-api", 32), ("Onboarding emails", "marketing", 22)]
PROMPTS = ["what is the status", "run the tests again", "make it better", "Add a loading state to src/cart.tsx and keep the current layout", "yes",
           "Summarize the interviews into five themes, with one quote each", "Why does the refund test fail on CI but pass locally?", "looks good, next step"]
ADVICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "demo-advice.json")


def write(folder):
    rng, now, n = random.Random(7), dt.datetime.now().astimezone(), 0
    for number, (title, project, prompts) in enumerate(CHATS):
        rows, size = [dict(type="custom-title", customTitle=title)], 25_000
        # People work in sittings: a run of prompts a few minutes apart, then a break.
        times, sittings = [], max(2, prompts // 7)
        for sitting in range(sittings):
            start = now - dt.timedelta(hours=3 + number * 2) if sitting == 0 and number < 4 else (
                now.replace(hour=rng.choice([9, 10, 10, 11, 14, 15, 16, 20, 21]), minute=rng.randrange(50)) - dt.timedelta(days=1 + sitting * 2 + number))
            times += [start + dt.timedelta(minutes=4 * k) for k in range(prompts // sittings)]
        times.sort()
        if number == 0:  # one chat that began long before the report period
            rows.append(dict(type="user", timestamp=(now - dt.timedelta(days=112)).isoformat(), cwd=f"/demo/{project}", origin=dict(kind="human"), message=dict(role="user", content="Let's redesign the checkout page")))
        previous = None
        for ts in times:
            rows.append(dict(type="user", timestamp=ts.isoformat(), cwd=f"/demo/{project}", origin=dict(kind="human"), message=dict(role="user", content=rng.choice(PROMPTS))))
            for step in range(rng.randint(1, 5)):
                n += 1
                ts += dt.timedelta(seconds=30)
                cold = previous is None or (ts - previous).total_seconds() > 3600
                previous, size = ts, min(620_000, size + rng.randint(1_000, 5_000))
                tool, args = rng.choice([("Edit", dict(file_path=f"/demo/{project}/file{rng.randrange(12)}.ts")), ("Bash", dict(command="npm test")),
                                         ("Read", {}), ("WebSearch", {}), ("Bash", dict(command="git commit -m 'Update'")),
                                         ("TodoWrite", dict(todos=[dict(content=f"step {n}", status="completed")]))])
                model = "claude-opus-5-6" if number % 3 == 0 else "claude-haiku-5-5" if number % 3 == 2 else "claude-sonnet-5-6"
                fresh = size if cold else 3_000
                rows.append(dict(type="assistant", timestamp=ts.isoformat(), cwd=f"/demo/{project}", attributionSkill="demo-skill" if step == 2 else None, message=dict(
                    id=f"demo{n}", model=model, content=[dict(type="tool_use", id=f"tool{n}", name=tool, input=args)],
                    usage=dict(input_tokens=3, output_tokens=rng.randint(200, 1800), cache_read_input_tokens=size - fresh, cache_creation_input_tokens=fresh,
                               cache_creation=dict(ephemeral_1h_input_tokens=fresh, ephemeral_5m_input_tokens=0)))))
        path = os.path.join(folder, project)
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, f"demo-{number}.jsonl"), "w") as f:
            f.write("\n".join(json.dumps(x) for x in rows))
    return folder


def earlier(now):
    """An invented snapshot from about 30 days before the demo. Most measures were worse then,
    so most have improved. Very short prompts crept up since, so the rematch shows one 'worse'."""
    old = copy.deepcopy(now)
    end = dt.date.fromisoformat(now["period"]["end"]) - dt.timedelta(days=30)
    start = dt.date.fromisoformat(now["period"]["start"]) - dt.timedelta(days=30)
    old["period"].update(start=start.isoformat(), end=end.isoformat())
    old["level"]["efficiency"]["score"] = max(0, now["level"]["efficiency"]["score"] - 1)
    old["context"]["bands"]["over 500K"]["cost_share_pct"] = round(now["context"]["bands"]["over 500K"]["cost_share_pct"] + 8, 1)
    old["opportunities"]["cold_cache"]["cost_share_pct"] = round(now["opportunities"]["cold_cache"]["cost_share_pct"] + 5, 1)
    old["prompts"]["short_pct"] = round(max(0, now["prompts"]["short_pct"] - 3), 1)
    old["prompts"]["corrections_pct"] = round(now["prompts"]["corrections_pct"] + 2, 1)
    return old
