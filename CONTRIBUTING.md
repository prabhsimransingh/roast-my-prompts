# Contributing

Thanks for stopping by. This project roasts people's prompting habits, so the bar for a good contribution is simple: it should make someone laugh, then help them prompt better.

## The fastest way to help: add a joke

1. **Pick a habit.** Something people do often, like very long chats or asking the same thing again and again.
2. **Pick a real number.** A figure the report already shows, such as a share of usage or a count of repeats. Use invented numbers when you test.
3. **Write one or two short sentences.** They tease the habit, not the person.
4. **Write a fix that works.** One change the person can make today.
5. **Copy an existing rule.** The jokes live in `roast()` in [`skills/roast-my-prompts/scripts/roast.py`](skills/roast-my-prompts/scripts/roast.py). Each rule has a condition, a joke and a fix. Copy one that looks like yours and change the words and the number.
6. **Check it.** Run the tests, then the demo (below), and make sure your joke shows up when the number is high enough.
7. **Open a pull request.** The template will ask a few short questions.

Not sure yet? Use the [joke form](https://github.com/prabhsimransingh/roast-my-prompts/issues/new?template=joke.yml) and we can work it out together.

## Comedy rules

- **Habits only.** Tease what someone does, like long chats or vague asks.
- **Never** joke about spelling, grammar, English ability, intelligence, health, money, job or family.
- **Never** joke about anything a person typed in a prompt or anything private they were working on.
- Write like a friend at a birthday dinner, not a critic.
- Every joke needs a true number that triggers it and a fix that works.

## Run the tests

```bash
python3 -m unittest discover tests
```

The tests use made-up logs. Keep it that way: please don't add tests that read a real `~/.claude` folder.

## Try the demo

```bash
python3 skills/roast-my-prompts/scripts/analyze_usage.py --demo --html demo.html
```

Then open `demo.html`. The demo uses invented data, so it's safe to share screenshots of it.

## Privacy rules

- The script uses only the Python standard library and makes **no network calls**.
- It never changes anyone's logs.
- Samples, examples and screenshots in issues and pull requests must be invented.
- Never commit a real log, a snapshot or a report that came from your own chats. The `.gitignore` covers some of these, but check before you commit.
- If you find private data in shared output, treat it as a security problem. See [SECURITY.md](SECURITY.md).

## Python

The script supports Python 3.9 and later. Please avoid newer syntax and any third-party package.

## How reviews work

A maintainer reads each pull request and may ask for small changes. Reviews can take a while, so thanks for your patience. Keep each pull request to one idea, such as one joke or one fix, so it is easy to review.

Feedback on a roast is welcome too. If a joke landed badly or felt unfair, open an issue and say so.

## Other ideas

New playing styles, updated prices and support for other tools' logs are welcome. Open an [idea](https://github.com/prabhsimransingh/roast-my-prompts/issues/new?template=idea.yml) first if the change is big.

Please keep discussions kind, and remember that the people who read the roasts are real people.
