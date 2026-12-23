<div align="center">

# gametape

**Athletes watch game tape to get better. Now you can do it with Claude Code.**

Gametape reviews your past sessions and shows you where your usage goes, what to change next, and how to prompt better. Everything it reads stays on your computer until you ask Claude about it.

[![tests](https://github.com/prabhsimransingh/gametape/actions/workflows/test.yml/badge.svg)](https://github.com/prabhsimransingh/gametape/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-2f62d9.svg)](LICENSE)

<img src="docs/card.png" width="720" alt="A results card that reads The Comeback Kid, with feature and efficiency scores and a chart of busy hours">

</div>

## Try it in 30 seconds

See a full report made from invented data. No setup, and none of your logs are read:

```bash
git clone https://github.com/prabhsimransingh/gametape.git && cd gametape
python3 skills/gametape/scripts/analyze_usage.py --demo --html demo.html
```

Open `demo.html` in your browser.

## Install

In Claude Code:

```
/plugin marketplace add prabhsimransingh/gametape
/plugin install gametape@gametape
```

Start a new session and ask:

> How can I use Claude better?

Other things to ask: *"Why do I keep hitting my limit?"*, *"What did I get done in the last 24 hours?"*, *"Which model should I use for what?"*

## What you get

- **Your last 24 hours.** Files changed, plan steps finished, commits and more, across every chat.
- **Up to three things to change**, based on your own numbers.
- **Your prompts, rewritten.** What you typed next to a stronger version, ready to copy.
- **Which model for which job**, using the kinds of work you actually do.
- **What to automate**, and what to leave as a normal chat.
- **A card to share**, with your playing style and scores. It has no chat names or prompts on it.

<img src="docs/report.png" alt="The visual report: scores, results from the last 24 hours, next steps and prompt rewrites">

## How it differs from a cost tracker

Cost trackers tell you how much you used. Gametape is about what to do next. It looks for habits that burn usage without helping you:

| Habit | Why it costs you |
|---|---|
| Very long chats | Claude re-reads the whole chat at every step |
| Returning to a big chat hours later | The cache has expired, so everything loads again |
| Quick questions on the largest model | A smaller one usually handles them |
| Typing the same request every day | It could be a skill or a scheduled task |

If you want live spending totals, use a cost tracker as well. They work well together.

## Privacy

- The script uses only the Python standard library, makes no network calls and never changes your logs.
- By default it prints numbers and chat titles, not your messages. When Claude runs it, that output becomes part of your Claude chat, like anything else in a session.
- To suggest prompt rewrites, the skill asks for samples of your own prompts, which also enter that chat.
- `--redact` hides chat titles and project names and leaves out coaching notes. Still look a report over before you share it.

## Use it without Claude

```bash
cd skills/gametape/scripts
python3 analyze_usage.py                              # last 30 days, as text
python3 analyze_usage.py --html report.html           # visual report
python3 analyze_usage.py --card card.svg              # shareable card
python3 analyze_usage.py --save                       # keep a snapshot
python3 analyze_usage.py --compare last               # see what changed
```

Needs Python 3.9 or later.

## What the numbers can't tell you

- They cover Claude Code on this computer, not claude.ai or the mobile app.
- Dollar figures use public API prices as a yardstick. On a subscription they are not your bill.
- Possible savings are upper limits and overlap, so don't add them up.
- Scores follow simple published rules in [`analyze_usage.py`](skills/gametape/scripts/analyze_usage.py). They don't compare you with other people.
- Claude Code's log format isn't an official interface, so an update could break something. Please open an issue if it does, without attaching your logs.

## Help make it better

Good first contributions:

- **A new playing style** for the card. The rules are in `style()`.
- **Support for another tool's logs**
- **Updated prices** in `skills/gametape/assets/prices.json`

Run the tests with `python3 -m unittest discover tests`. Please use invented logs only.

If gametape taught you something about how you work, a star helps other people find it.

## License

[MIT](LICENSE). An independent project, not affiliated with Anthropic.
