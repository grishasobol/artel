---
name: partner-requests
description: The partner processes what workers asked of the user or about the user's tasks (messages in agents/workers/partner/inbox/): checks the facts of each request, decides by the user's limits, updates the user's plan, answers the sender, and writes to the user only when something is theirs to do now. Done when the inbox is empty and every request has a decision in the journal.
argument-hint: [details for this run]
---
# partner · requests of workers

If you are not the partner yet in this session, read `agents/workers/partner/SKILL.md` first: this skill is done
as that worker, within its permissions.

For every message of `artel worker inbox partner`:
1. **Check the facts** in the sender's files (its SUMMARY, the artifact, the source it names) before anything
   becomes the user's task: a mistake of an agent must not become the user's work.
2. **Can the team do it?** The part that needs no human goes back: to the sender, or to the artel worker
   (`artel worker send artel …`). The user keeps only the decision, the signature, the sending, or what is
   theirs to learn.
3. **Decide by the user's limits** (`user/plan.md`, `user/profile.md`, `goal.md`, `agents/rules.md`): at most
   three things in “Now”, within the time the user gives, nothing during quiet hours unless it is urgent by the
   project's own definition.
4. **Record.** Accepted: the change in `user/plan.md` with a line in its history. Declined: the reason in one
   line. Either way the sender learns it (`artel worker send <sender> "<decision>"`), the journal gets
   `artel journal --agent partner --type decision "request of <sender>: <decision>"`, and the message goes to
   `inbox/done/` (`artel worker inbox partner --done <id>`).
5. **Tell the user** only if “Now” changed, the thing must be done today, or the request is a question for
   them: one message per run for all requests together, in the format of `artel/telegram` (`artel notify`;
   `artel ask` only when a run is blocked now). Otherwise the user sees the change in the next conversation.
   Do not repeat what a worker has already told the user in full.

Finish: a line in `STATE.md`, an `artel summary add` entry (which requests, which decisions). No work in the
inbox: `done "no requests"` and exit.
