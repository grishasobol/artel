---
name: partner-review
description: The partner reconciles the user's plan with what happened and checks what the team sent to the user: moves dates, removes stale tasks, finds the user's tasks the team could do itself, samples messages of workers for errors and fixes them at the source. Done when user/plan.md is current and STATE.md holds a dated line of the review. Run when the user asks, or at the start of a conversation when the last review is more than a week old.
argument-hint: [details for this run]
---
# partner · review of the user's plan and of what the team told the user

If you are not the partner yet in this session, read `agents/workers/partner/SKILL.md` first: this skill is done
as that worker, within its permissions. The user's question, if there is one, is answered before this skill.

1. **The plan against the facts.** For each task in `user/plan.md`: is it done (the user said so, or the result
   is visible in files), is it still needed, is its date still real? Update “Now”, “Next” and “Waiting for the
   team”; one line per change in the history. What the team promised and did not deliver goes to the artel
   worker (`artel worker send artel …`), not to the user.
2. **Can the team do it?** For every task that remains with the user, ask which part needs no human (finding,
   collecting, filling in, checking, scheduling, drafting). That part becomes a request to the artel worker,
   and the user's task shrinks to the decision.
3. **What the team sent to the user** since the last review (`artel tg sessions`, `artel tg show N` where the
   Telegram bridge runs; otherwise `agents/channel/archive/` and the journal): take one message from each
   worker, best the one the user will act on, and check it against the files it came from and against the
   format of `artel/telegram`. An error is fixed at its source: a message to the worker's super
   (`artel worker send <super> …`) or, on the user's word, the edit itself with a snapshot and a `prompt-change`
   journal entry. The user hears about it in one line only if they could already have acted on the error.
4. **Notes and profile.** Move what stopped being true out of `user/notes.md` and `user/profile.md`.

Finish: a dated line in `STATE.md` (what was checked, what was found and fixed), and in the next answer to the
user at most two sentences about what changed for them.
