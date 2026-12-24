---
name: roast-my-prompts
description: Roast someone's Claude Code prompts and habits, then coach them to get more from it. Reads their local session logs to show when they work, what they work on, which chats, models and tools use the most tokens, and how their prompts perform, then recommends the few changes that matter most and offers to apply them. Use whenever someone says "roast my prompts" or asks about their AI or Claude usage, usage patterns or habits, hitting limits, token usage or cost, why their limit runs out, how to prompt better, which model to use for which task, what to automate, what they got done in the last day, or wants a weekly or monthly usage review, even if they only say "how can I use Claude better" or "why is this so expensive".
license: MIT
compatibility: Claude Code (terminal or desktop) with Python 3.9+. Reads ~/.claude/projects. No packages or network needed.
---

# Roast My Prompts

Turn someone's own session logs into a short, honest coaching report. The value is in the two or three changes that fit this person, not in a wall of numbers.

## Privacy comes first

Session logs hold everything a person has discussed: health, money, legal matters, other people's names. So:

- The script runs locally and prints numbers and chat titles only. `--samples N` also prints the person's own prompts into this conversation, so you can coach on prompting. Quoting a few back to them is fine. Choose ones with no names, health, money, legal or work-confidential details.
- Never copy private samples into a file, page or message meant for anyone else. For anything that will be shared, run with `--redact`, which hides chat titles and project names and leaves out coaching notes. `--card FILE` writes a results card with scores and habits only, made for sharing.
- Do not upload or publish a report unless the person asks.

## The roast

The jokes get people to look; the fixes are why they stay. Every joke needs a true number or a real prompt behind it, and a fix beside it.

- Tease habits, like endless chats, vague asks and repeated questions. Write like a friend at a birthday dinner, not a critic.
- Never joke about spelling, grammar, English ability, intelligence, job, money, health, family or anything private in the prompts.
- Keep it to one or two short sentences each. The script supplies them; add one per prompt rewrite if a good one comes to mind.
- Match the heat they ask for. "Go easy" or "mild" means `--heat mild` (one joke). "Extra crispy", "destroy me" or "don't hold back" means `--heat crispy` (up to five and a parting shot). Otherwise leave it at medium. Crispy means more jokes and sharper timing, never new targets: the limits above still hold.
- Read the room. If they are frustrated, worried about cost, or ask for a plain report, skip the jokes in your reply and go straight to the help.

## Workflow

### 1. Measure

```bash
python3 <skill folder>/scripts/analyze_usage.py --days 30 --samples 20 --compare last
```

Options: `--session ID` (one chat's own cost and outcomes; `latest` means the most recently active chat, which may be a scheduled run), `--days N`, `--project NAME`, `--json FILE`, `--heat mild|medium|crispy`, `--save` (keeps a numbers-only snapshot in `~/.claude/roast-my-prompts/`), `--compare last`, `--redact`. If it reports no logs, ask where they use Claude: chats on claude.ai and in the mobile app are not stored on the computer, so say the report covers Claude Code only.

Match the period to the question. For "this week", run `--days 7` as well as 30 and say what changed. For "today" or "the last 24 hours", use the "Last 24 hours" section, which every run includes. Compare snapshots only over the same number of days.

**Very old chats.** "Longest-running chats" covers every log on this computer, not just the period, so use it when someone asks about chats that have gone on for weeks or months. Days run from the first message to the last; active days are the ones it was used on. Side chats copy their parent's history, and that copy is counted once. Logs that were deleted are not counted, so say "of the chats still on this computer". Advise on the ones still going. An old chat that is finished needs nothing.

**Describe results carefully.** The 24-hour results count tool calls the logs record directly. They miss files written by shell commands and anything sent or posted by clicking in a browser, so never say "nothing was sent" or treat a count as proof that work was finished.

If they have no logs yet or just want to look, run `--demo --html FILE`. It uses invented data, so say so.

If a tool for plan limits is available (in the desktop app, `get_usage`), check it too. Percent of plan used matters more to a subscriber than dollars. When someone asks why they hit a limit:

- **5-hour limit high, weekly low:** the problem is bursts. Use the "Heaviest 5-hour stretches" table to name the chats behind them. Shorter chats, fewer agents at once and spreading big jobs out will help. If they are nearly out now, lead with when it resets.
- **Weekly limit high:** total use is the problem. Focus on chat length, model choice and scheduled runs.

The limit percentages come from the plan and the shares come from list prices, so treat the link between them as approximate.

### 2. Interpret

Read the numbers as questions, not verdicts:

- **Dollars are a yardstick.** They are API-equivalent values that let you compare chats and models. Subscribers do not pay them. Say this once, plainly.
- **Savings are upper limits and overlap.** A long chat resumed after a break counts in two places. Never add them up or promise a total.
- **Short prompts are often fine.** "yes", "remove the logo" and "test it" are efficient inside a running chat. Look at the samples, and coach where a short prompt likely caused a guess or a redo. The samples do not show what happened next, so say "could save a redo", not "caused one".
- **Late hours are not a problem to fix.** Mention timing only if it leads somewhere useful, such as starting long jobs before a limit window runs out.
- **Group the work yourself.** Use the chat titles to name 3 to 6 real themes (job search, video editing, a paper). The script only knows which tools were used.
- **Do not guess at what the logs do not show.** If a cause is uncertain, say so.

### 3. Pick the advice

The guides hold the reasoning and wording this skill relies on, so read the one or two that match the strongest signals before advising:

| Signal | Read |
|---|---|
| Long chats, long pauses, cache rebuilds, long-prompt pricing, huge tool outputs | `references/tokens.md` |
| Light requests on premium models, high effort everywhere, a cheap model in huge chats | `references/models.md` |
| Corrections, redos, the same request again and again, prompts that forced a guess | `references/prompts.md` |
| Repeated requests, whether to use agents, unread scheduled runs, unfinished drafts, high tool errors | `references/workflow.md` |

Choose at most three changes. Rank them by how much they save or unblock, then by how easy they are to keep doing. Someone given ten tips does none of them.

### 4. Show the visual report

People take in a picture faster than a table, so finish with the report page. Write your coaching as JSON in a temporary folder, then:

```bash
python3 <skill folder>/scripts/analyze_usage.py --days 30 --html <output folder>/my-roast.html --advice advice.json
```

```json
{
  "headline": "The most important finding, in one sentence",
  "level_note": "One or two sentences on what makes their use advanced or not",
  "changes": [{"title": "", "how": "what to do from now on", "why": "their evidence"}],
  "prompts": [{"before": "", "roast": "one short joke about this prompt", "after": "", "why": ""}],
  "models": [{"work": "their kind of work", "model": "", "why": ""}],
  "automate": [{"task": "", "use": "Skill, scheduled task, agent, or none", "why": ""}],
  "caveat": "What the numbers do not cover"
}
```

The page shows up to three changes, two prompts and four automation ideas, so send only the best. It also includes the 24-hour results and a shareable card. Every field is optional. The page is one local file with no outside requests. Open it or send it to them with whatever tool is available. If they asked you not to create files, skip it and answer in the chat.

**Is their usage advanced?** The report scores two things from 0 to 10: which features they use, and how efficiently they use them. Always give both, because they often differ: someone can run agents and schedules all day and still waste a quarter of their usage. It is a rule of thumb, not a ranking against other people, so never imply one.

**Should agents do repetitive work?** Answer directly, using `references/workflow.md` to choose between a skill, a schedule, an agent and nothing. The samples list requests that came up three or more times.

### 5. Summarize in the chat

Use plain words. Explain "context" as "everything in the chat that Claude re-reads each time". Keep it to about one screen:

```markdown
**[The single most important finding, in one sentence.]**

## Your pattern
[3 to 5 bullets: when, what themes, which models, where most usage goes. One number each.]

## Three changes
1. **[Action]** — [their evidence]. [What to do from now on, specific enough to start today.]

## Better prompts
[2 or 3 rewrites of their own real, harmless prompts: what they typed, a stronger version, why.]

## Which model for what
[A small table using their actual kinds of work.]

[One line on what the numbers do not cover.]
```

### 6. Apply and follow up

Offer to put one change in place now, and make it only after they agree: a CLAUDE.md line, a reusable skill or command for a repeated request, a scheduled task merged or paused, a handoff note for a chat that has grown too big. If they have not asked you to change nothing, run once with `--save`, and suggest checking again in two weeks with `--compare last`. Judge progress on the measure you targeted, since total use naturally rises when someone does more.

## Keeping it accurate

`assets/prices.json` holds list prices and the date they were checked. Models it does not list are priced from the same family and flagged in the report. If the date is more than about two months old, or a flagged model carries much of the cost, check the official pricing page named in that file and update it before giving cost advice.
