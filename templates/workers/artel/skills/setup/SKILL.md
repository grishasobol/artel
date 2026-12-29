---
name: artel-setup
description: The first run of a project (phase 0) by the artel worker: turn goal.md into agents/rules.md, examine the environment, draft the plan, design workers and slots, write their core prompts, permissions and skills, register the schedule. Done when agents/rules.md and the roadmap are filled in, artel worker check passes and the timers are listed.
argument-hint: [details for this run]
---
# artel · setup: the first run of a project

If you are not the artel worker yet in this session, read `agents/workers/artel/SKILL.md` first: this skill is
done as that worker, within its permissions.

Indicator: `agents/rules.md` is missing (the installer does not create it; the template is in
`artel/templates/rules.md`). Two ways to get here:
- **Timer run started by the installer** (`artel run artel`, the default): the installer has already asked the
  user the quiz from `artel/docs/install.md` and written the answers into `goal.md` and `agents/environment.md`.
  Ask nothing. Where `goal.md` is silent, decide yourself, mark the decision in `rules.md` as yours, and put the
  open questions into your first message to the user (`artel notify`) and into `planning/STATE.md`. The
  container must be in working state when you finish: workers registered, timers listed, the channel service
  (concierge or Telegram bridge) running.
- **Live session** (the user invoked `/artel`): ask where information is missing, one question at a time and in
  plain language.

1. **Read** `goal.md`, `artel/charter.md`, `agents/environment.md` (the installer filled in what it knew),
   `agents/config.yaml`, and the `artel prompts` catalogue. Inspect `src/`: which repositories there are, what
   they contain, and whether they have READMEs and tests.
2. **rules.md.** Copy `artel/templates/rules.md` to `agents/rules.md` and fill it in: every statement must rest
   on a quote or fact from `goal.md`; mark and explain everything else as “my decision”. This is your management
   foundation: completion criteria, boundaries, quota thresholds, reporting mode, and what counts as urgent.
   If `goal.md` is silent on something important (such as success criteria): in a live session ask the user to
   add it to `goal.md` or add their answer to `rules.md` as a dated quote; in a timer run choose the most
   cautious reading, mark it as your decision, and ask in the first report.
3. **Environment.** Run `artel env`, `artel quota --fresh` (up to one minute); complete `agents/environment.md`
   with harnesses and models, subscriptions and limits from `rules.md`, communication channels, mounts, and
   pitfalls. Module: `artel/environment`.
4. **Plan.** Fill `agents/planning/ROADMAP.md`: overview, phases, the nearest phase with steps and criteria, and
   a step-free long-range plan. Fill `STATE.md` with the position and decisions. Module: `artel/plan`.
5. **Workers and slots.** Split the work into the optimal number of roles (usually 1–3 to start) using the
   `artel/team-design` module. For each: run `artel worker init <name>`, write its `core.md` from the library and
   project knowledge (goal, place, how to work, knowledge), its `permissions.md`, a skill for each kind of
   repeated work (`artel worker skill <name> <skill>`, with a “done” criterion), and add an entry to
   `agents/config.yaml` (harness, model, slot, `task`/`tasks` named after the skills, with schedules, and a
   prepare script if needed). Do not write a run prompt: `artel run` builds it from the worker and the skill.
   Finish with `artel worker check`.
   Design slots with roles: a slot is a parallel work lane, and agents in one slot run strictly in sequence.
   Share a slot only when agents write to the same files; reading, searching, checking, another repository, and
   worktrees in `scratch/` get their own slots so they can run simultaneously. One slot for the whole team is
   the default choice and almost always wrong: parallelize, then monitor `artel schedule`.
   Put yourself on the schedule too (`artel`, task `iteration`). Keep the channel service: the concierge session
   (`concierge`) if Claude is available, the Telegram bridge (`telegram`) if Telegram is the user's channel.
   A worker here means a separate scheduled harness run, not a sub-agent of your session.
6. **Registration.** Run `artel register` (the dry run shows upcoming triggers and structural warnings), then
   `artel register --apply`; check `artel schedule`, `artel run <agent> --dry-run` for every agent, and
   `systemctl --user list-timers 'artel-*'`.
7. **Wrap-up.** Add a journal entry (`artel journal --type decision`), update your
   `STATE.md`, run `artel mark artel`, and run `artel commit`. Explain to the user in plain
   language what will happen, when, and how they will receive the first report: in a live session directly, in
   a timer run with `artel notify` (the installer repeats it to the user from `STATE.md`).
