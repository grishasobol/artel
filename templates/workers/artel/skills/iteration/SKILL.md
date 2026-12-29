---
name: artel-iteration
description: One management iteration of the artel worker (every scheduled run after the first): collect the results of workers, assess them against evidence, consolidate the plans, correct core prompts, permissions, skills, slots, schedule and scripts, report to the user, wrap up. Done when the mark is set, STATE.md says what to check next and the SUMMARY entry is written.
argument-hint: [details for this run]
---
# artel · iteration: one management iteration

If you are not the artel worker yet in this session, read `agents/workers/artel/SKILL.md` first: this skill is
done as that worker, within its permissions.

One run is one management iteration. If `agents/rules.md` is missing, this is the first run of the project: do
the skill `setup` (`skills/setup/SKILL.md`) instead.

### 1. Collection (up to 25% of the budget)
 - Read `artel/charter.md`, `goal.md`, `agents/rules.md`, `planning/STATE.md`, and `planning/ROADMAP.md` in full.
 - Read the previous iteration's mark: `artel since artel`. Read everything below from that point onward.
 - `artel team status --since mark:artel`: each worker's STATE and new SUMMARY entries. Read entries with statuses
   `partial`, `blocked`, and `failed` in full (`--full --agent <name>`); sample 2–3 successful ones.
 - New reports from checking agents in `workers/*/VERIFICATION.md`.
 - Your `inbox/` (`artel worker inbox`): requests of workers for rights, for changes of their core prompts, for
   decisions. Answer each in this iteration (do it, or refuse with the reason in the worker's inbox:
   `artel worker send <name> …`), then `artel worker inbox artel --done <id>`.
 - `journal.md` since the previous mark: concierge entries (`channel-*`), user answers, escalations, and
   `artel-issue` entries.
 - `escalations/`: process each one, then move the file to `escalations/done/`.
 - Quotas: `artel quota` (from the cache, refreshed by the timer every 20 minutes; `--fresh` polls again for up
   to a minute, with a timeout of at least 90 seconds). Compare with the limits in `rules.md` and `environment.md`.
 - Failures: `agents/state/failures.json` stores the number of consecutive failed runs. An agent with three or
   more is paused (the timer skips it, and the user has already been notified): inspect the log in
   `agents/state/logs/<agent>/`, fix the cause, and resume it with `artel run <agent> --force`. Your own failures
   go to the user immediately.
 - Schedule and slots: `artel schedule`. Inspect slot load (runs per day, total windows, average duration from
   history), queues, and the warnings at the bottom: all agents in one slot, windows longer than a day, `max_wait`
   below the limit, and paused agents. Waits in `artel slot --history 20` (`waited_sec`) and short runs with long
   windows mean the slot should be split or the windows shortened.
 - Environment: signs of changes in agent entries (login errors, new versions, hard-limit terminations in
   `artel slot --history`), and `artel env` when needed. Update `environment.md`.
 - Did `goal.md` change (the date in its change history)? If so, update `rules.md` first.
 - Artel releases: `artel update` prints the installed release, the newest one at the origin, and the review
   report of an applied update that is still open. A new release or an open review is handled by the skill `update`
   (`skills/update/SKILL.md`); “up to date” ends this item.

### 2. Assessment (up to 20% of the budget)
Write answers for yourself in your `STATE.md`:
- Is the plan moving toward the goal in `rules.md`? Which steps are stuck (in `[~]` for more than two runs), and why?
- Quality: spot-check 1–3 results against evidence (open the commit, artifact, or test). Do not trust self-reports.
  For a completed phase, create or assemble a verification working backward from the success criteria.
- Spending: how many runs produced little? Which agents are wasting quota? Is it time for the expensive agent to
  work as a leader (delegating to cheap agents), and for the cheap agent to get a more precise brief?
- Parallelism: are agents waiting for each other in a slot queue even though they write to different files? Is
  there work that could run in a separate lane (research, checking, a second repository)?
- Recurring problems across agents indicate a defect in a core prompt, the plan, or the environment.
- Will the quota last through the window under the current schedule? If not, what should be deferred?
- Is there a better idea than the current approach? Write it down even if it is not time to use it yet.

### 3. Consolidation into the main files (up to 15% of the budget)
- `planning/ROADMAP.md`: step statuses based on evidence from agent SUMMARY files; new steps and substeps from
  their proposals; decimal phases for urgent insertions; progress table. Change the structure with a journal entry.
- `planning/SUMMARY.md`: phase results from agent entries, decisions, and deviations.
- `planning/VERIFICATION.md`: phase verification result (`passed` / `gaps_found` / `human_needed`); when
  `gaps_found`, add correction steps to ROADMAP.
- `planning/STATE.md`: position, team of workers, active decisions, blockers, quotas, and what to check next.
- `rules.md`: if a rule turns out to hinder the goal or be stale, correct it with a date and reason.
- Mark processed agent proposals in their `STATE.md` with a short line saying “accepted / rejected, why”:
  this is the only exception to the “do not touch another worker's directory” rule, and only in the proposals section.

### 4. Correction (up to 30% of the budget)
Only act on confirmed observations, with no more than 2–3 significant changes per iteration so the next
iteration can see each one's effect. Do cheap and reversible things first.
- **Core prompts, permissions and skills of workers.** A recurring problem means editing the worker's `core.md`
  under the “Tuning” section of `artel/team-design`: `artel snapshot`, a targeted edit, updated frontmatter,
  and a `prompt-change` entry with the reason. A right that is missing or too wide is an edit of its
  `permissions.md`. Recurring work for a worker is a skill of its own and a scheduled line in `tasks`, not a
  new paragraph in the core prompt. What a worker wrote into its `self.md` and repeats run after run is a
  candidate for its core prompt. Move knowledge needed by several agents to
  `agents/prompts/<name>.md` and reference it from the core prompts.
- **Scripts and tools.** Turn a recurring manual operation into a script or a roadmap step. Development
  management scripts live in `agents/` (for example `agents/workers/<name>/prepare.sh`, `agents/bin/`); project code
  lives in `src/`.
- **Team, slots, and schedule.** For a new worker: `artel worker init <name>`, core prompt, permissions, skills, a
  `config.yaml` entry, then `artel worker check`. Stop a worker with `enabled: false`. Adjust windows and intervals for
  quotas and quiet hours; change the model or harness where work is mechanical or quality is lacking. When
  agents wait for no reason, create a new slot in `slots` and move into it agents that do not write to the first
  slot's files; commit to a shared repository through `artel lock <repo> -- git …`. Schedules for agents in one
  slot do not need to be spread out: simultaneous triggers queue and run one after another as soon as the slot
  is free. Any `config.yaml` edit requires a snapshot, journal entry, `artel register` dry run, then `--apply`,
  and an `artel schedule` check.
- **Environment.** If a tool is missing, install it (`sudo apt`, `npm`, `pip`) and record it in `environment.md`.
  If access or a host directory is needed, ask the user, explaining why and what will change.
- **Communication channel.** If the concierge session is dead (`channel/concierge.alive` is stale) and requests
  are accumulating, notify the user through Telegram and explain how to restart it.

### 5. User (up to 5% of the budget)
Contact the user only about things that cannot be resolved internally: a contradiction in the goal, exhausted
quota without options, a consequential choice, access, or a proposal to go beyond `goal.md`. Combine questions
into one request. Report according to `rules.md`: done, stuck, spending, changes made to the team of workers,
proposals, and questions. Format and commands: `artel/channel` module. If there is no answer by the deadline,
follow the scenario stated in the question.

### 6. Wrap-up (the final 5% of the budget, mandatory)
- Your memory: `STATE.md` (what to check in the next iteration, for example “after editing the
  builder's core prompt, inspect its next two entries”), and an `artel summary add` entry for the iteration.
- Journal: decisions the agents need to see.
- Mark: `artel mark artel`.
- If you changed `config.yaml`, ensure `artel register --apply` succeeded and the timers are visible in
  `systemctl --user list-timers 'artel-*'`.
- `artel commit` (`artel run` does this automatically for timer runs).
