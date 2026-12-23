# tokenscope

**See how you actually use Claude, and get practical ways to use it better.**

`ai-usage` is a Claude Code skill. It reads your local session logs, then produces a short visual report:

- **What you got done**, across all your chats in the last 24 hours: files changed, drafts written, schedules changed, and tasks finished
- **Where your usage goes**: long chats, breaks that force a reload, and model choice
- **Three next steps**, ranked by how much they would save
- **Better prompts**, with copy-ready rewrites of your own requests
- **Which repeated work** belongs in a skill, a schedule, an agent, or a normal chat

## Privacy first

- Runs entirely on your computer, with the Python standard library only. It makes no network calls.
- Never changes your logs.
- Prints numbers and chat titles, not your messages, unless you ask for samples.
- `--redact` hides chat names and IDs, so a report is safe to share.

## Install

```bash
git clone https://github.com/prabhsimransingh/tokenscope.git ~/.claude/skills/tokenscope
```

Start a new Claude Code session and ask, for example, *"How can I use Claude better?"*

Requires Python 3.8 or later.

## Command line

```bash
python3 scripts/analyze_usage.py --days 30                      # text summary
python3 scripts/analyze_usage.py --html report.html             # visual report
python3 scripts/analyze_usage.py --redact --html share.html     # safe to share
python3 scripts/analyze_usage.py --session <chat-id>            # one chat's cost and output
python3 scripts/analyze_usage.py --save && python3 scripts/analyze_usage.py --compare last
```

## Reading the numbers

- **API-equivalent cost** uses public list prices to compare chats and models. On a subscription it is not your bill.
- **Savings are upper limits, and they overlap.** Don't add them together.
- It covers **Claude Code on this computer only**. Chats on claude.ai and the mobile app aren't in these logs.
- The log format isn't an official interface and may change. If numbers look wrong, open an issue, but don't attach your logs.

## Development

```bash
python3 -m unittest discover tests
```

The tests use made-up logs only. Never commit real logs or chat exports.

To update prices, edit `assets/prices.json` and its `checked` date.

## License

MIT. See [LICENSE](LICENSE).
