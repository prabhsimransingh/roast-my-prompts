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
    rules = [(by.get("subagents", 0) + by.get("scheduled", 0) >= 20, "The Conductor", "Keeps a whole team of agents playing."),
             (b["200-500K"]["cost_share_pct"] + b["over 500K"]["cost_share_pct"] >= 50, "The Marathoner", "Keeps one chat running for miles."),
             (r["opportunities"]["cold_cache"]["cost_share_pct"] >= 20, "The Comeback Kid", "Always returns to the old chat."),
             (t["evening_8pm_midnight_pct"] >= 40, "The Night Owl", "Does the best work after 8 PM."),
             (t["weekend_pct"] >= 40, "The Weekend Builder", "Saves the big plays for Saturday."),
             (r["prompts"]["median_words"] >= 60, "The Playwriter", "Draws up the whole play before it starts."),
             (b["under 50K"]["cost_share_pct"] + b["50-100K"]["cost_share_pct"] >= 60, "The Sprinter", "Short chats, quick finishes."),
             (r["prompts"]["short_pct"] >= 35, "The Quick Draw", "Fires off short messages and lets the chat fill in the gaps."),
             (r["level"]["breadth"]["score"] >= 8, "The Collector", "Has a tool for nearly everything, and uses most of them."),
             (by.get("scheduled", 0) >= 20, "The Scheduler", "Lets the clock do some of the work."),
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
        ("{v:.0f}% of your prompts are short and carry no file, link or number. Claude is a language model, not a mind reader.",
         "In a new chat, name the exact thing you want and what done looks like."),
        ("{v:.0f}% of your prompts are short and point at nothing. Short is fine mid-chat, but a fresh chat has nothing to go on.",
         "Put the file or the goal in the first message of every new chat."),
        ("{v:.0f}% of your prompts are short and point at nothing. Your future self will read them as riddles.",
         "Keep it short mid-chat, and add one line of context to every new one."),
    ]),
    Rule("novel", lambda r: (r["context"]["bands"]["200-500K"]["cost_share_pct"] + r["context"]["bands"]["over 500K"]["cost_share_pct"]), 45, [
        ("{v:.0f}% of your usage is in chats longer than most novels. No refunds on the sequel.",
         "Start a new chat for each job, or at each milestone."),
        ("{v:.0f}% of your usage happens in chats so big they could fill a bookshelf. Every reply rereads the whole thing.",
         "Start a new chat at each milestone, and carry over a short summary."),
        ("{v:.0f}% of your usage is spent in long chats, where each reply drags the whole history along. Chapter two deserves a fresh book.",
         "Start a fresh chat for each new job, with a two-line summary of what came before."),
    ]),
    Rule("comeback", lambda r: r["opportunities"]["cold_cache"]["cost_share_pct"], 15, [
        ("You went back to an old chat {n} {times}. Claude had to re-read the whole relationship.",
         "Before a break, ask for a handoff note and start fresh with it."),
        ("You came back to a paused chat {n} {times}, and Claude had to reload all of it each time.",
         "Before you walk away, ask for a short summary, and restart from it."),
        ("You picked up an old chat after it went cold {n} {times}. Claude started from the top, with a long reading list.",
         "Ask for a handoff note before a break, and open the next session from it."),
    ], extra=lambda r: dict(n=r["opportunities"]["cold_cache"]["restarts"], times=_plural(r["opportunities"]["cold_cache"]["restarts"], "time", "times"))),
    Rule("limo", lambda r: r["opportunities"]["light_turns_on_premium"]["cost_share_pct"], 8, [
        ("You sent {n} quick {q} to a premium model. That is a limo to the mailbox.",
         "Make a mid-size model your default, and move up for hard problems."),
        ("{n} quick {q} went to a premium model. The mailbox was two doors down, and the limo still showed up.",
         "Ask quick questions of a mid-size model, and keep premium for the hard problems."),
        ("You booked {n} short {e} on a premium model. Lovely service, though the errand was a stamp.",
         "Use a mid-size model for quick lookups, and save premium for the big builds."),
    ], extra=_limo_words),
    Rule("corrections", lambda r: r["prompts"]["corrections_pct"], 5, [
        ("{v:.0f}% of your prompts are corrections. You and Claude need a shared checklist, not a fresh guess each time.",
         "Show one example of what you want before asking for the rest."),
        ("{v:.0f}% of your prompts are corrections, like 'no, not that one' or 'try again'.",
         "Name the file, the goal and what must stay the same before the first request."),
        ("{v:.0f}% of your prompts are redos. Every redo is a second chance nobody asked for.",
         "Describe the finished result in the first message, so the first try lands."),
    ]),
    Rule("repeat", lambda r: r["prompts"]["repeated_requests"], 5, [
        ("You have {v} requests on repeat. That is not a workflow, it is a playlist.",
         "Turn the most common one into a skill or a scheduled task."),
        ("{v} requests keep coming back, like a song on loop. One of them deserves to be a skill.",
         "Save the one you repeat most as a skill, so you type it once."),
        ("You asked for {v} things at least three times each. Claude would happily do the same thing on a schedule.",
         "Move the most repeated request into a scheduled task."),
    ]),
    Rule("bargain", lambda r: r["opportunities"]["long_prompt_surcharge_pct"], 5, [
        ("{v:.0f}% of your list-price total is a surcharge on chats past 200K tokens.",
         "Use small models in short, new chats."),
        ("Chats past 200K tokens added {v:.0f}% to your list-price total, a surcharge for going long.",
         "Start a new chat once a session gets that long, with a short summary to carry over."),
        ("{v:.0f}% of your list-price total came from chats past 200K tokens, where each token costs more.",
         "Split big jobs across fresh chats before the chat gets that long."),
    ]),
    Rule("errors", lambda r: r["tools"]["error_pct"], 10, [
        ("{v:.0f}% of tool runs failed. Claude is walking into a glass door on your behalf.",
         "Find the most common error and fix its cause once."),
        ("{v:.0f}% of tool runs came back with an error. That is a lot of doors to walk into.",
         "Find the most common error in the logs and fix its cause once, not once per run."),
        ("{v:.0f}% of tool runs failed. Each failure is a detour, and the detours add up.",
         "Find the most common error, and fix the cause before running the job again."),
    ]),
    Rule("evening", lambda r: r["time"]["evening_8pm_midnight_pct"], 35, gate=_enough, variants=[
        ("{v:.0f}% of your prompts land between 8 PM and midnight. Dinner is clearly not the end of your workday.",
         "Queue long jobs before you log off, so the results are waiting in the morning."),
        ("{v:.0f}% of your prompts come in after 8 PM. Claude does not mind the hour, but your calendar might.",
         "Start the big jobs before you wind down, and review the results in daylight."),
        ("After 8 PM you send {v:.0f}% of your prompts. Late hours are fine, just make them count.",
         "Kick off the long runs before 8 PM, so they finish while you can still review them."),
    ]),
    Rule("weekend", lambda r: r["time"]["weekend_pct"], 35, gate=_enough, variants=[
        ("{v:.0f}% of your prompts land on a Saturday or Sunday. Claude is available, but is your plan?",
         "Save non-urgent jobs for a weekday, or set them as a scheduled task."),
        ("Weekends make up {v:.0f}% of your prompts. Clearly the work does not know what day it is.",
         "Plan weekend work as one session with a clear goal, so it ends in one piece."),
        ("{v:.0f}% of your prompts happen on the weekend. Your weekly limit has no idea it is Saturday.",
         "Batch weekend jobs into one planned session, and check the weekly total before you start."),
    ]),
    Rule("approvals", lambda r: r["prompts"]["approvals_pct"], 30, gate=_enough, variants=[
        ("{v:.0f}% of your prompts are a one-word yes or go-ahead. Claude is very good at yes, but it has to know what it agrees to.",
         "Say the next step in the same message, like 'yes, now write the test for it'."),
        ("{v:.0f}% of your prompts are approvals like 'ok' and 'go'. A yes with no next step is a pause.",
         "Put the next step in the same message as the yes."),
        ("{v:.0f}% of your messages are a bare 'yes' or 'continue'. Claude is a patient listener, but it cannot guess your next step.",
         "Name the next step in the same message, so the yes carries the work forward."),
    ]),
    Rule("interrupts", lambda r: r["totals"]["interrupts"], 5, [
        ("The logs show {v} times you stopped Claude mid-request. Each one is a clue that the first ask was not quite right.",
         "Say what to change in one message, rather than stopping and starting again."),
        ("You hit stop on Claude {v} times. Claude is patient, but it cannot see your finger on the button.",
         "When something looks off, say the fix in one message and let the run finish."),
        ("{v} times you pulled the plug on a request. Impressive reflexes, questionable timing.",
         "Let a run finish, then ask for the one change, so you see the whole result first."),
    ]),
    Rule("long_prompts", lambda r: r["prompts"]["over_300_words"], 5, [
        ("{v} of your prompts run past 300 words. Claude reads all of it, which is more attention than most briefings get.",
         "Save the background as a file and point to it, so each prompt states the ask."),
        ("{v} prompts ran past 300 words. Some of those could have been one sentence and a link.",
         "Start with the ask in one line, then attach the details as a file."),
        ("{v} of your prompts were longer than 300 words. A briefing document is a fine thing to write, just not as a chat message.",
         "Put the background in a file, and keep the prompt to the ask and the done check."),
    ]),
    Rule("windows", lambda r: r["heaviest_windows"][0]["times_typical"] if r["heaviest_windows"] else 0, 3, [
        ("Your busiest 5-hour stretch used {v:.1f} times a typical one. That is the kind of stretch that hits plan limits early.",
         "Spread the big job across two windows, so no single stretch carries it all."),
        ("One 5-hour stretch cost {v:.1f} times your typical one. Even the best chats cannot carry that alone.",
         "Start the second half of a big job after the first window resets."),
        ("Your heaviest 5-hour stretch cost {v:.1f} times a typical one.",
         "Before a big job, check the limit window first, and start early in a fresh one."),
    ]),
    Rule("breadth", _breadth_gap, 3, [
        ("Your features score is {b} of 10 and your efficiency is {f} of 10. Your toolbox is bigger than your habits.",
         "Pick the costliest habit, usually chat length, and fix that one this week."),
        ("You use {b} of 10 features, but only {f} of 10 on efficiency. You own the fancy tools; the habits are still from the bargain bin.",
         "Fix one efficiency item first, since chat length is usually the biggest lever."),
        ("{b} of 10 for range, {f} of 10 for efficiency. You have the whole toolkit and use it like a hammer.",
         "Start a new chat for each job, then add the other tools once that habit sticks."),
    ], extra=lambda r: dict(b=r["level"]["breadth"]["score"], f=r["level"]["efficiency"]["score"]),
       gate=lambda r: r["level"]["breadth"]["score"] >= 5),
    Rule("median_words", lambda r: r["prompts"]["median_words"], 60, [
        ("Your typical prompt is {v} words long. That is a screenplay, and Claude is still waiting for the plot.",
         "Keep the plan, but move reference text into a file so each prompt reads at a glance."),
        ("Your median prompt runs {v} words. Thorough, yes, but a lot of that could live in a file.",
         "Put background and specs in a file, and keep the prompt to the ask and the done check."),
        ("Half of your prompts are {v} words or more. You draw up the whole play before the curtain rises.",
         "Keep the plan, but link to reference material instead of pasting it in."),
    ]),
    Rule("top3", lambda r: r["context"]["top3_sessions_cost_pct"], 60, gate=lambda r: len(r["top_sessions"]) >= 4, variants=[
        ("Your three biggest chats make up {v:.0f}% of your usage. That is a small team doing most of the work.",
         "When a chat finishes its job, close it out and start the next one fresh."),
        ("{v:.0f}% of your usage sits in just three chats. Those chats have become very long-running colleagues.",
         "At each chat's next milestone, start a fresh one with a short summary carried over."),
        ("The top three chats account for {v:.0f}% of your usage. They are the place to look first.",
         "Start with those three: trim their length, and the rest of the report gets easier."),
    ]),
]

FALLBACK = dict(key="none", line="We tried to roast you, but your habits are annoyingly good.", fix="Post your card and be insufferable about it.")


def roast(r):
    """Up to three jokes, the most striking first. Each has a key, a line and a fix.

    Tease habits only. Nothing here may poke at spelling, language, intelligence, health or private topics.
    """
    week = _week(r)
    fired = [(rule.severity(r), pos, rule) for pos, rule in enumerate(RULES) if rule.fires(r)]
    fired.sort(key=lambda x: (-x[0], x[1]))
    found = [rule.item(r, (week + pos) % len(rule.variants)) for _, pos, rule in fired[:3]]
    return found or [dict(FALLBACK)]
