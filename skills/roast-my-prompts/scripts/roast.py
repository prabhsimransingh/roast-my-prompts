"""The jokes and playing styles. Each joke needs a real number that triggers it and a fix that works.

Every joke is a Rule: a key, the number it reads, the threshold that fires it, and three or four
alternative (line, fix) pairs. One alternative is picked from the ISO week of the report, so a card
and a report made in the same week agree, and next week's jokes differ. Severity is the number
divided by its threshold; the three most severe firing rules are shown.
"""
import datetime as dt


def style(r):
    """A light-hearted label for the shareable card, chosen by fixed rules."""
    b, t, by = r["context"]["bands"], r["time"], r["started_by"]
    rules = [(by.get("scheduled", 0) >= 20, "The Scheduler", "Lets the clock do some of the work."),
             (by.get("subagents", 0) + by.get("scheduled", 0) >= 20, "The Conductor", "Keeps a whole team of agents playing."),
             (b["200-500K"]["cost_share_pct"] + b["over 500K"]["cost_share_pct"] >= 50, "The Marathoner", "Keeps one chat running for miles."),
             (r["opportunities"]["cold_cache"]["cost_share_pct"] >= 20, "The Comeback Kid", "Always returns to the old chat."),
             (t["evening_8pm_midnight_pct"] >= 40, "The Night Owl", "Does the best work after 8 PM."),
             (t["weekend_pct"] >= 40, "The Weekend Builder", "Saves the big plays for Saturday."),
             (r["prompts"]["median_words"] >= 60, "The Playwriter", "Draws up the whole play before it starts."),
             (b["under 50K"]["cost_share_pct"] + b["50-100K"]["cost_share_pct"] >= 60, "The Sprinter", "Short chats, quick finishes."),
             (r["prompts"]["short_pct"] >= 35, "The Quick Draw", "Fires off short messages and lets the chat fill in the gaps."),
             (r["level"]["breadth"]["score"] >= 8, "The Collector", "Has a tool for nearly everything, and uses most of them."),
             (r["prompts"]["corrections_pct"] >= 15, "The Second Drafter", "Often needs a second pass, and gets there anyway.")]
    return next((dict(name=n, line=line) for ok, n, line in rules if ok), dict(name="The All-Rounder", line="A balanced game, with no obvious weak side."))


def _week(r):
    """A number that is the same for every day of an ISO week and grows by one or two each week."""
    year, week, _ = dt.datetime.fromisoformat(r["generated"]).date().isocalendar()
    return year * 53 + week


class Rule:
    def __init__(self, key, value, threshold, variants=(), extra=None, gate=None):
        self.key, self.value, self.threshold, self.variants = key, value, threshold, list(variants)
        self.extra = extra or (lambda r: {})
        self.gate = gate or (lambda r: True)

    def fires(self, r):
        return self.gate(r) and self.value(r) >= self.threshold

    def severity(self, r):
        return self.value(r) / self.threshold

    def item(self, r, index):
        line, fix = self.variants[index]
        fields = dict(self.extra(r), v=self.value(r))
        return dict(key=self.key, line=line.format(**fields), fix=fix.format(**fields))


def _plural(n, one, many):
    return one if n == 1 else many


def _limo_words(r):
    n = r["opportunities"]["light_turns_on_premium"]["count"]
    return dict(n=n, q=_plural(n, "question", "questions"), e=_plural(n, "errand", "errands"))


def _enough(r):
    """Time-of-day and prompt-type shares need a real sample before they say anything about a person."""
    return r["totals"]["prompts"] >= 10


def _breadth_gap(r):
    return r["level"]["breadth"]["score"] - r["level"]["efficiency"]["score"]


RULES = [
    Rule("short", lambda r: r["prompts"]["short_pct"], 20, [
        ("{v:.0f}% of your prompts are five words or fewer, with no file or link. Claude is a language model, not a mind reader.",
         "In a new chat, name the exact thing you want and what done looks like."),
        ("{v:.0f}% of your prompts are five words or fewer. A detective has been assigned to each one.",
         "Put the file or the goal in the first message of every new chat."),
        ("{v:.0f}% of your prompts are five words or fewer. Fortune cookies give more context.",
         "Keep it short mid-chat, and add one line of context to every new one."),
    ]),
    Rule("novel", lambda r: (r["context"]["bands"]["200-500K"]["cost_share_pct"] + r["context"]["bands"]["over 500K"]["cost_share_pct"]), 45, [
        ("{v:.0f}% of your usage is in chats longer than most novels. No refunds on the sequel.",
         "Start a new chat for each job, or at each milestone."),
        ("{v:.0f}% of your usage is in chats past 200,000 tokens. Somewhere in there is your original question.",
         "Start a new chat at each milestone, and carry over a short summary."),
        ("{v:.0f}% of your usage is in chats so long they need a table of contents.",
         "Start a fresh chat for each new job, with a two-line summary of what came before."),
    ]),
    Rule("comeback", lambda r: r["opportunities"]["cold_cache"]["cost_share_pct"], 15, [
        ("You went back to an old chat {n} {times}. Claude had to re-read the whole relationship.",
         "Before a break, ask for a handoff note and start fresh with it."),
        ("You reopened a cold chat {n} {times}. Claude had to binge the whole series to catch up.",
         "Before you walk away, ask for a short summary, and restart from it."),
        ("You left and came back {n} {times}. Claude started again from chapter one.",
         "Ask for a handoff note before a break, and open the next session from it."),
    ], extra=lambda r: dict(n=r["opportunities"]["cold_cache"]["restarts"], times=_plural(r["opportunities"]["cold_cache"]["restarts"], "time", "times"))),
    Rule("limo", lambda r: r["opportunities"]["light_turns_on_premium"]["cost_share_pct"], 8, [
        ("You sent {n} quick {q} to a premium model. That is a limo to the mailbox.",
         "Make a mid-size model your default, and move up for hard problems."),
        ("{n} quick {q} went to a premium model. You hired an architect to hang a picture.",
         "Ask quick questions of a mid-size model, and keep premium for the hard problems."),
        ("You put {n} short {e} on a premium model. First class, for a trip across the street.",
         "Use a mid-size model for quick lookups, and save premium for the big builds."),
    ], extra=_limo_words),
    Rule("corrections", lambda r: r["prompts"]["corrections_pct"], 5, [
        ("{v:.0f}% of your prompts are corrections. Next time, agree on a sketch before building the house.",
         "Show one example of what you want before asking for the rest."),
        ("{v:.0f}% of your prompts are corrections. You two are playing a very long game of hot and cold.",
         "Name the file, the goal and what must stay the same before the first request."),
        ("{v:.0f}% of your prompts are do-overs. Even golf only gives you one mulligan.",
         "Describe the finished result in the first message, so the first try lands."),
    ]),
    Rule("repeat", lambda r: r["prompts"]["repeated_requests"], 5, [
        ("You have {v} requests on repeat. That is not a workflow, it is a playlist.",
         "Turn the most common one into a skill or a scheduled task."),
        ("{v} requests keep coming back. At this point they should have their own theme music.",
         "Save the one you repeat most as a skill, so you type it once."),
        ("You asked for {v} things three or more times each. Claude can finish your sentences now.",
         "Move the most repeated request into a scheduled task."),
    ]),
    Rule("bargain", lambda r: r["opportunities"]["long_prompt_surcharge_pct"], 5, [
        ("{v:.0f}% of your usage is a surcharge for very long prompts. It is bulk buying, but backwards.",
         "Use small models in short, new chats."),
        ("Long-prompt surcharges are {v:.0f}% of your usage. The budget airline found your suitcase.",
         "Start a new chat once a session gets that long, with a short summary to carry over."),
        ("{v:.0f}% of your usage is extra charges for long prompts. The cheap seats now bill for legroom.",
         "Split big jobs across fresh chats before the chat gets that long."),
    ]),
    Rule("errors", lambda r: r["tools"]["error_pct"], 10, [
        ("{v:.0f}% of tool runs failed. Claude is walking into a glass door on your behalf.",
         "Find the most common error and fix its cause once."),
        ("{v:.0f}% of tool runs failed. That is a lot of confident walking in the wrong direction.",
         "Find the most common error in the logs and fix its cause once, not once per run."),
        ("{v:.0f}% of tool runs failed. The sign on the door did say pull.",
         "Find the most common error, and fix the cause before running the job again."),
    ]),
    Rule("evening", lambda r: r["time"]["evening_8pm_midnight_pct"], 35, gate=_enough, variants=[
        ("{v:.0f}% of your prompts land between 8 PM and midnight. Dinner was just the intermission.",
         "Queue long jobs before you log off, so the results are waiting in the morning."),
        ("{v:.0f}% of your prompts come between 8 PM and midnight. Claude is your late show.",
         "Start the big jobs before you wind down, and review the results in daylight."),
        ("{v:.0f}% of your prompts arrive between 8 PM and midnight. Your ideas keep restaurant hours.",
         "Kick off the long runs before 8 PM, so they finish while you can still review them."),
    ]),
    Rule("weekend", lambda r: r["time"]["weekend_pct"], 35, gate=_enough, variants=[
        ("{v:.0f}% of your prompts land on a weekend. Claude did not get brunch either.",
         "Save non-urgent jobs for a weekday, or set them as a scheduled task."),
        ("{v:.0f}% of your prompts land on a weekend. Nobody told your ideas it was Saturday.",
         "Plan weekend work as one session with a clear goal, so it ends in one piece."),
        ("{v:.0f}% of your prompts land on a weekend. Monday is starting to feel left out.",
         "Batch weekend jobs into one planned session, and check the weekly total before you start."),
    ]),
    Rule("approvals", lambda r: r["prompts"]["approvals_pct"], 30, gate=_enough, variants=[
        ("{v:.0f}% of your prompts are just a yes or a go-ahead. You have become a very polite button.",
         "Say the next step in the same message, like 'yes, now write the test for it'."),
        ("{v:.0f}% of your prompts are just a yes or a go-ahead. You are a premium Enter key.",
         "Put the next step in the same message as the yes."),
        ("{v:.0f}% of your prompts are just a yes or a go-ahead. You and Claude have reached the nodding stage.",
         "Name the next step in the same message, so the yes carries the work forward."),
    ]),
    Rule("interrupts", lambda r: r["totals"]["interrupts"], 5, [
        ("You stopped Claude mid-task {v} times. It never got to the good part.",
         "Say what to change in one message, rather than stopping and starting again."),
        ("You hit stop {v} times. That is {v} sentences still waiting for their ending.",
         "When something looks off, say the fix in one message and let the run finish."),
        ("You pulled the plug {v} times. Impressive reflexes, questionable timing.",
         "Let a run finish, then ask for the one change, so you see the whole result first."),
    ]),
    Rule("long_prompts", lambda r: r["prompts"]["over_300_words"], 5, [
        ("{v} of your prompts run past 300 words. Claude asked for a task and got a memoir.",
         "Save the background as a file and point to it, so each prompt states the ask."),
        ("{v} of your prompts run past 300 words. That is not a prompt, it is a podcast.",
         "Start with the ask in one line, then attach the details as a file."),
        ("{v} of your prompts run past 300 words. They should come with chapters.",
         "Put the background in a file, and keep the prompt to the ask and the done check."),
    ]),
    Rule("windows", lambda r: r["heaviest_windows"][0]["times_typical"] if r["heaviest_windows"] else 0, 3, [
        ("Your busiest 5 hours used {v:.0f} times a typical stretch. That was not a session, it was a festival.",
         "Spread the big job across two windows, so no single stretch carries it all."),
        ("One 5-hour stretch used {v:.0f} times your usual. Your limit still talks about it.",
         "Start the second half of a big job after the first window resets."),
        ("Your heaviest 5 hours ran {v:.0f} times normal. You did not visit the buffet, you closed it.",
         "Before a big job, check the limit window first, and start early in a fresh one."),
    ]),
    Rule("breadth", _breadth_gap, 3, [
        ("Features {b} of 10, efficiency {f} of 10. Your toolbox is bigger than your habits.",
         "Pick the costliest habit, usually chat length, and fix that one this week."),
        ("Features {b} of 10, efficiency {f} of 10. You own every gadget and open tins with a shoe.",
         "Fix one efficiency item first, since chat length is usually the biggest lever."),
        ("Features {b} of 10, efficiency {f} of 10. Great gym membership, average attendance.",
         "Start a new chat for each job, then add the other tools once that habit sticks."),
    ], extra=lambda r: dict(b=r["level"]["breadth"]["score"], f=r["level"]["efficiency"]["score"]),
       gate=lambda r: r["level"]["breadth"]["score"] >= 5),
    Rule("median_words", lambda r: r["prompts"]["median_words"], 60, [
        ("Your typical prompt is {v} words. Claude is on page two, still looking for the question.",
         "Keep the plan, but move reference text into a file so each prompt reads at a glance."),
        ("Half your prompts run {v} words or more. You do not prompt, you publish.",
         "Put background and specs in a file, and keep the prompt to the ask and the done check."),
        ("Half your prompts run {v} words or more. The curtain rises before you finish the program notes.",
         "Keep the plan, but link to reference material instead of pasting it in."),
    ]),
    Rule("top3", lambda r: r["context"]["top3_sessions_cost_pct"], 60, gate=lambda r: len(r["top_sessions"]) >= 4, variants=[
        ("Three chats make up {v:.0f}% of your usage. The rest are extras.",
         "When a chat finishes its job, close it out and start the next one fresh."),
        ("{v:.0f}% of your usage sits in three chats. That is not a history, it is a trilogy.",
         "At each chat's next milestone, start a fresh one with a short summary carried over."),
        ("Your top three chats take {v:.0f}% of your usage. They should be paying rent.",
         "Start with those three: trim their length, and the rest of the report gets easier."),
    ]),
    Rule("oldest", lambda r: ((r.get("longest") or {}).get("chats") or [{}])[0].get("days", 0), 60, [
        ("One of your chats ran for {v} days. That is not a conversation, it is a lease.",
         "Close a chat when its job is done, and open the next one from a handoff note."),
        ("Your longest chat lasted {v} days. Some gym memberships got less commitment.",
         "Give each job its own chat, and let it end when the job does."),
        ("One chat went on for {v} days. By the end it was mostly reminiscing.",
         "Ask for a handoff note at each milestone, and start fresh with it."),
    ]),
]

STYLE_JOKE = {"The Marathoner": "novel", "The Comeback Kid": "comeback", "The Night Owl": "evening", "The Weekend Builder": "weekend",
              "The Playwriter": "median_words", "The Quick Draw": "short", "The Second Drafter": "corrections"}

FALLBACK = dict(key="none", line="We tried to roast you, but your habits are annoyingly good.", fix="Post your card and be insufferable about it.")


HEAT = {"mild": 1, "medium": 3, "crispy": 5}

PARTING_SHOT = {
    "The Scheduler": "You automated the work so you could spend more time asking how it's going.",
    "The Conductor": "You have a whole orchestra of agents. Somebody should check what they're playing.",
    "The Marathoner": "Your chats don't end. They get renewed for another season.",
    "The Comeback Kid": "You never say goodbye to a chat. You say 'previously on'.",
    "The Night Owl": "Claude doesn't sleep. That was never meant as a challenge.",
    "The Weekend Builder": "Monday's you would love a note about whatever Saturday's you just started.",
    "The Playwriter": "Your prompts have a second act. The answer was in the first.",
    "The Sprinter": "Quick in, quick out. Claude is still holding the door.",
    "The Quick Draw": "You draw fast. The target would like to know it's the target.",
    "The Collector": "You own every tool in the shop. The shelf still isn't up.",
    "The Second Drafter": "Your first prompt is a rumor. The second one is the brief.",
}


def parting_shot(r):
    """One last line for the crispy setting, matched to the playing style."""
    return PARTING_SHOT.get(style(r)["name"], "Good at everything, suspicious at nothing. We'll keep looking.")


def roast(r, heat="medium"):
    """The most striking jokes: one when mild, up to three at medium, up to five when crispy. Each has a key, a line and a fix.

    Tease habits only. Nothing here may poke at spelling, language, intelligence, health or private topics.
    """
    week = _week(r)
    fired = [(rule.severity(r), pos, rule) for pos, rule in enumerate(RULES) if rule.fires(r)]
    # Lead with the joke that matches the playing style, so the card tells one story, then the most striking.
    lead = STYLE_JOKE.get(style(r)["name"])
    fired.sort(key=lambda x: (x[2].key != lead, -x[0], x[1]))
    found = [rule.item(r, (week + pos) % len(rule.variants)) for _, pos, rule in fired[:HEAT[heat]]]
    return found or [dict(FALLBACK)]
