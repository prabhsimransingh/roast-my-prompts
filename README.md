<div align="center">

# 🔥 roast-my-prompts

**Claude has read every prompt you ever typed. It has some notes.**

A Claude Code skill that roasts your prompting habits, then shows you how to fix them.

[![tests](https://github.com/prabhsimransingh/roast-my-prompts/actions/workflows/test.yml/badge.svg)](https://github.com/prabhsimransingh/roast-my-prompts/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-2f62d9.svg)](LICENSE)

![A shareable card headed My prompts got roasted, with a playing style, a joke, two scores and a chart of busy hours](docs/card.png)

</div>

## Get roasted

In Claude Code:

```
/plugin marketplace add prabhsimransingh/roast-my-prompts
/plugin install roast-my-prompts@roast-my-prompts
```

Start a new session and say:

> Roast my prompts

**Pick your heat.** Say *"roast my prompts, go easy"* for one gentle joke, or *"extra crispy"* for up to five and a parting shot.

**Nervous?** Watch it roast an invented user first. This reads none of your logs:

```bash
git clone https://github.com/prabhsimransingh/roast-my-prompts.git && cd roast-my-prompts
python3 skills/roast-my-prompts/scripts/analyze_usage.py --demo --html demo.html
```

Then open `demo.html`.

## Some of the burns

> "Claude is a language model, not a mind reader."

> "73% of your usage is in chats longer than most novels. No refunds on the sequel."

> "You sent 22 quick questions to a premium model. That is a limo to the mailbox."

> "You have 7 requests on repeat. That is not a workflow, it is a playlist."

There are 17 kinds of burn and the lines change weekly. Every joke comes from a real number in your logs and arrives with a fix. It teases habits only, never your spelling, your English or what you were working on.

## Then it actually helps

- **Your prompts, rewritten.** What you typed next to a stronger version, ready to copy.
- **What's eating your usage.** Often it's very long chats, or returning to a big one hours later, when Claude has to load it all again.
- **Up to three things to change**, based on your own numbers.
- **Your longest-running chats.** How many days they've gone on, even past six months, and which to restart.
- **Your last 24 hours.** Files changed, plan steps finished and commits, across every chat.
- **Which model for which job**, and which repeated work to automate.
- **A rematch.** Save a snapshot today, come back later and see what got better.
- **A card to share.** It has your style, scores and top roast, with no chat names or prompts.

![The visual report: scores, the roast, and results from the last 24 hours](docs/report.png)

You can also ask plain questions, like *"Why do I keep hitting my limit?"* or *"What did I get done today?"*

## Privacy

- The script uses only the Python standard library, makes no network calls and never changes your logs.
- By default it prints numbers and chat titles, not your messages. When Claude runs it, that output becomes part of your Claude chat, like anything else in a session.
- To rewrite your prompts, the skill asks for samples of them, which also enter that chat.
- `--redact` hides chat titles and project names and leaves out coaching notes. Still look a report over before you share it.

## Use it without Claude

```bash
cd skills/roast-my-prompts/scripts
python3 analyze_usage.py                              # last 30 days, as text
python3 analyze_usage.py --html report.html           # visual report
python3 analyze_usage.py --card card.svg              # shareable card
python3 analyze_usage.py --heat crispy                # mild, medium or crispy
python3 analyze_usage.py --save                       # keep a snapshot
python3 analyze_usage.py --compare last               # see what changed
```

Needs Python 3.9 or later.

## The fine print

- It covers Claude Code on this computer, not claude.ai or the mobile app. A smaller [chat edition](directory/roast-my-prompts) roasts the prompts you paste in, without reading any logs.
- Dollar figures use public API prices as a yardstick. On a subscription they are not your bill.
- Possible savings are upper limits and overlap, so don't add them up.
- Scores follow simple rules you can read in [`analyze_usage.py`](skills/roast-my-prompts/scripts/analyze_usage.py). They don't compare you with other people.
- Claude Code's log format isn't an official interface, so an update could break something. If it does, please open an issue, without attaching your logs.

## Write a better burn

The best first contribution is a joke. Add one to [`roast.py`](skills/roast-my-prompts/scripts/roast.py), or just [send it to us](https://github.com/prabhsimransingh/roast-my-prompts/issues/new?template=joke.yml). It needs:

1. A real number that triggers it
2. One or two short sentences that tease a habit, not a person
3. A fix that works

New playing styles, updated prices and support for other tools' logs are welcome too. Run the tests with `python3 -m unittest discover tests`, and use invented logs only.

If you got burned fairly, leave a ⭐ and send this to the friend who only types "fix it".

## License

[MIT](LICENSE). An independent project, not affiliated with Anthropic.
