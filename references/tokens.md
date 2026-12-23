# Using fewer tokens

## Why long chats cost so much
Each step Claude takes re-reads the whole chat. A chat that has grown to 400K tokens re-reads 400K tokens to answer "ok, do it", and again for every tool it uses along the way. Cached re-reading is cheap per token, but it happens hundreds of times. This is usually the largest saving available.

## What to do, biggest effect first
1. **One topic per chat.** When the topic changes, start a new chat. Old context costs tokens and also distracts.
2. **Hand off instead of dragging on.** Around 100K to 200K tokens, or at the end of a milestone, ask: "Write a handoff note: goal, decisions, files, what is left." Start fresh with that note. `/compact` does something similar in place.
3. **Finish, or hand off, before a long break.** Claude's cache expires after a short pause (from 5 minutes to an hour, depending on setup). Coming back to a big chat the next morning rebuilds all of it at the highest input rate. If the chat is big and the break will be long, ask for a handoff note first and resume in a new chat.
4. **Keep the same model within a big chat.** Each model has its own cache, so switching rebuilds everything. Choose at the start, or switch when starting fresh.
5. **Batch small requests.** Five one-line edits sent separately re-read the chat five times or more. One message with five bullets does it once.
6. **Ask for less output from tools.** Point to the file and section, not "read everything". Ask for errors only, or the last 50 lines. Prefer page text over repeated screenshots when only the words matter.
7. **Send side quests elsewhere.** Broad searches and log digging can run in a subagent or a separate chat that returns a short answer. This helps when it keeps bulk out of a long chat. For small jobs it costs more than it saves.
8. **Trim what loads every time.** Unused connectors, plugins and a long CLAUDE.md are sent with every message.

## Reading the signals
- *Cost share over 200K tokens*: above about 30%, start with items 1 to 3.
- *Long pauses*: above about 10%, item 3 is the priority.
- *Long-prompt pricing*: some models charge more per token past a size limit, so a "cheap" model in a huge chat may not be cheap.
- *Largest tool outputs*: names the tools to use more narrowly.
