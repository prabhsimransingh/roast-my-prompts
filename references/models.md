# Choosing a model

Model names and prices change. Check `assets/prices.json` and the models the person can actually select, then map them to these three roles.

| Role | Good for | Watch out for |
|---|---|---|
| **Small** (Haiku class) | Lookups, sorting, short summaries, simple edits, routine scheduled checks | Long multi-step work, and long chats: it may charge more for long prompts |
| **Middle** (Sonnet class) | Most work: everyday coding, writing, research, browser tasks. The default. | Tasks where a subtle mistake is expensive |
| **Large** (Opus class) | Hard design and debugging, important writing, high-stakes review, long independent work | Using it for quick questions |

## Rules that hold up
- **Default to the middle, and move up on evidence.** Two failed attempts on the middle model is a good reason to switch.
- **Compare the cost of a finished job, not of a token.** A small model that needs three tries, or leaves mistakes to clean up, is the expensive one.
- **Stakes beat size.** A one-paragraph legal or career-critical email can deserve the large model. A 500-line mechanical rename does not.
- **Plan large, execute middle.** Let the large model write the plan, then carry it out in a fresh chat on the middle one.
- **Effort is a second dial.** High effort suits hard reasoning. For routine work, medium or low is faster and uses less.
- **Set the model per scheduled task.** A daily check does not need the model chosen for deep work.

## Giving the advice
Build the table from the person's own themes, not generic ones. If "light requests on premium" is under about 5% of cost, say their model choice is already fine and spend the advice elsewhere.
