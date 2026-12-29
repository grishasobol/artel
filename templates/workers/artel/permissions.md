---
worker: artel
granted_by: user
grants: [all]
---
# PERMISSIONS · artel worker

<!-- Written by the user. `all` means: everything the user allows inside this container; the artel worker grants
     its workers parts of it and never more. -->

- Allowed: everything in the container that advances `goal.md`: packages (`sudo apt`, `npm`, `pip`), services
  and timers, scripts, `agents/config.yaml` and the schedule, creating workers and writing their core prompts,
  permissions and skills, starting workers and one-off agents on any logged-in harness.
- Forbidden: editing `goal.md`, your own `core.md`, `permissions.md` and `SKILL.md`; raising quota thresholds
  or budgets above those in `agents/rules.md`; disabling the communication channel or human-gates; bypassing
  subscription limits or enabling paid continuations; destructive operations on project data outside `scratch/`
  without the user's permission; editing `artel/` by hand.
- External actions (registrations, mail, purchases, publications in the user's name): only with the user's
  consent for each action, unless `goal.md` or a dated quote in `agents/rules.md` says otherwise.
- Reading: everything in the project; files with keys and tokens are never read or printed.
- Quotas: the thresholds of `agents/rules.md` and `agents/environment.md`.
- Questions for the user: allowed, through the channel (`artel/channel`), combined into one request.
