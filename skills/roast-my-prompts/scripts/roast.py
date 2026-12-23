"""The jokes and playing styles. Each joke needs a real number that triggers it and a fix that works."""


def style(r):
    """A light-hearted label for the shareable card, chosen by fixed rules."""
    b, t, by = r["context"]["bands"], r["time"], r["started_by"]
    rules = [(by.get("subagents", 0) + by.get("scheduled", 0) >= 20, "The Conductor", "Keeps a whole team of agents playing."),
             (b["200-500K"]["cost_share_pct"] + b["over 500K"]["cost_share_pct"] >= 50, "The Marathoner", "Keeps one chat running for miles."),
             (r["opportunities"]["cold_cache"]["cost_share_pct"] >= 20, "The Comeback Kid", "Always returns to the old chat."),
             (t["evening_8pm_midnight_pct"] >= 40, "The Night Owl", "Does the best work after 8 PM."),
             (t["weekend_pct"] >= 40, "The Weekend Builder", "Saves the big plays for Saturday."),
             (r["prompts"]["median_words"] >= 60, "The Playwriter", "Draws up the whole play before it starts."),
             (b["under 50K"]["cost_share_pct"] + b["50-100K"]["cost_share_pct"] >= 60, "The Sprinter", "Short chats, quick finishes.")]
    return next((dict(name=n, line=line) for ok, n, line in rules if ok), dict(name="The All-Rounder", line="A balanced game, with no obvious weak side."))


def roast(r):
    """Up to three jokes, each built from a real number and paired with a fix.

    Tease habits only. Nothing here may poke at spelling, language, intelligence, health or private topics.
    """
    p, o, b = r["prompts"], r["opportunities"], r["context"]["bands"]
    long_share = b["200-500K"]["cost_share_pct"] + b["over 500K"]["cost_share_pct"]
    light = o["light_turns_on_premium"]
    rules = [
        (p["short_pct"] >= 20, f"{p['short_pct']:.0f}% of your prompts are five words or fewer. Claude is a language model, not a mind reader.",
         "In a new chat, name the exact thing you want and what done looks like."),
        (long_share >= 45, f"{long_share:.0f}% of your usage is in chats longer than most novels. No refunds on the sequel.",
         "Start a new chat for each job, or at each milestone."),
        (o["cold_cache"]["cost_share_pct"] >= 15, f"You went back to an old chat {o['cold_cache']['restarts']} times. Claude had to re-read the whole relationship.",
         "Before a break, ask for a handoff note and start fresh with it."),
        (light["cost_share_pct"] >= 8, f"You sent {light['count']} quick questions to the biggest model. That is a limo to the mailbox.",
         "Make a mid-size model your default, and move up for hard problems."),
        (p["corrections_pct"] >= 5, f"{p['corrections_pct']:.0f}% of your prompts are corrections. You and Claude need a shared calendar and possibly a counselor.",
         "Show one example of what you want before asking for the rest."),
        (p["repeated_requests"] >= 5, f"You have {p['repeated_requests']} requests on repeat. That is not a workflow, it is a playlist.",
         "Turn the most common one into a skill or a scheduled task."),
        (o["long_prompt_surcharge_pct"] >= 5, "You picked the budget model, then gave it a chat so long the price went up.",
         "Use small models in short, new chats."),
        (r["tools"]["error_pct"] >= 10, f"{r['tools']['error_pct']:.0f}% of tool runs failed. Claude is walking into a glass door on your behalf.",
         "Find the most common error and fix its cause once."),
    ]
    found = [dict(line=line, fix=fix) for ok, line, fix in rules if ok][:3]
    return found or [dict(line="We tried to roast you, but your habits are annoyingly good.", fix="Post your card and be insufferable about it.")]
