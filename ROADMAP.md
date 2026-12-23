# Roadmap

The goal: people laugh, share their card, and actually prompt better a week later.

## Done in 0.4
- [x] Roast intensity: mild, medium, extra crispy

## Done in 0.3
- [x] Read the logs once, so large histories load faster
- [x] More jokes, and variety from week to week
- [x] A rematch: see what improved since your last roast
- [x] One-click caption to go with your card
- [x] An easy way to send a joke or say a roast was unfair

## Next
- [ ] Logs from other coding agents, starting with Codex CLI ([help wanted](#help-wanted-codex-cli))
- [ ] Team roast: combine several redacted snapshots
- [ ] Jokes in other languages

## Not planned
- Telemetry. The script makes no network calls, and that stays true. Feedback comes from issues, discussions and public numbers like stars.
- Jokes about people. Habits only.

## Help wanted: Codex CLI
If you use Codex, you can help more than we can. Its log records are defined in [`protocol.rs`](https://github.com/openai/codex/blob/main/codex-rs/protocol/src/protocol.rs): `SessionMeta` has the folder and start time, `TurnContextItem` has the model, `UserMessageEvent` has the prompt, and `TokenCountEvent` has token use. What we still need:

1. An invented sample log with the same shape as a real one. Never send your own.
2. Official prices for the models it uses, with a link. Scores depend on cost shares, so we won't guess.
3. A check that long chats and breaks cost extra there in the same way before those jokes are used.

Have an idea? [Open an issue](https://github.com/prabhsimransingh/roast-my-prompts/issues).
