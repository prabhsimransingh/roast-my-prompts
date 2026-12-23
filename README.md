# ai-usage

A Claude Code skill that shows how you use Claude and coaches you to get more from it.

Ask **"How can I use Claude better?"** and it reads your local session logs, then tells you:

- **when and on what** you use Claude
- **where your tokens go**: long chats, long breaks, model choice, bulky tool output
- **which model** suits each kind of work you do
- **how to improve your prompts**, using your own as examples
- which repeated work should become a **skill, schedule or agent**, and which should not
- whether your usage is **advanced**, scored on both features and efficiency
- the **three changes** worth making first, which it can help you set up

It ends with a **visual report**: one web page saved on your computer.

## Private by design
- Runs on your computer with the Python standard library. The script makes no network calls and never changes your logs.
- Prints numbers and chat titles, not your messages, unless you ask for samples. As with anything in a Claude chat, what the script prints is sent to Claude.
- `--redact` hides chat titles and project names when you want to share a report.

## Install
```bash
git clone <repository-url> ~/.claude/skills/ai-usage
```
Start a new Claude Code session and ask about your usage. Needs Python 3.8 or later.

## Use the script on its own
```bash
python3 scripts/analyze_usage.py --days 30            # report
python3 scripts/analyze_usage.py --days 30 --save     # keep a snapshot
python3 scripts/analyze_usage.py --compare last       # what changed since
python3 scripts/analyze_usage.py --html report.html      # visual page
python3 scripts/analyze_usage.py --redact --html share.html  # hides chat names
```

## What the numbers mean
- **API-equivalent value** uses public list prices to compare chats and models. On a subscription it is not your bill.
- **Savings are upper limits, and they overlap.** Do not add them together.
- It covers Claude Code on this computer. Chats on claude.ai and in the mobile app are not included.
- The log format is not an official interface and may change. If numbers look wrong, please open an issue without attaching your logs.

## Contributing
Run `python3 -m unittest discover tests`. Tests use made-up logs only: never commit real ones. To update prices, edit `assets/prices.json` and its `checked` date.

MIT License. An independent project, not affiliated with Anthropic.
