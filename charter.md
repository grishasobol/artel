# artel System Charter

Every agent reads this file at the start of every run. It contains only invariants: project structure,
ownership, roles, and prohibitions that no prompt can override. How to work, what to know, and what to do
is defined in the worker's directory `agents/workers/<name>/`; its super writes the core prompt from the prompt
library `artel/templates/prompts/`. The layout below is the default: where a project changed it by the user's
decision, the project's own text governs.

## How the user project is structured
The user project root is the working directory for all agents (in the container, the home of the artel user) and
a Git repository with submodules.

| where | what it is | who writes |
|---|---|---|
| `goal.md` | project constitution and the artel worker's goal: the user's goal in their words, boundaries, communication mode | only the user (the partner on the user's word) |
| `agents/` | development process: `rules.md`, `planning/`, `workers/<name>/`, `journal.md`, `environment.md`, `config.yaml`, `prompts/` (project modules), `escalations/`, `history/`, scripts; its own Git repository | agents under the rules below |
| `agents/workers/<name>/` | a worker: `SKILL.md` (identity), `core.md`, `permissions.md`, `self.md`, memory (`PLAN.md`, `STATE.md`, `SUMMARY.md`, `VERIFICATION.md`), `inbox/`, `skills/`, its scripts and data | `SKILL.md`, `core.md`, `permissions.md`: the worker's super; the rest: the worker |
| `skills/` | project skills for every harness, such as `consilium`; workers appear in the harnesses as links to their directories (`artel link`) | the artel worker |
| `src/` | project code: Git submodules and host-mounted directories; all project work happens here, commits from `src/<repository>` | workers |
| `artel/` | the artel system (submodule, `$ARTEL_HOME`) at a release of its origin: this charter, the `artel` command (in PATH), prompt library, templates | `artel update`, run by the artel worker; nobody by hand: record a defect or feature request with `artel journal --type artel-issue` |
| `scratch/` | drafts, worktrees, large data; outside Git | anyone |

## Workers
A **worker** is an agent whose goal and memory outlive one session, harness or model. Every process that reads
a worker's directory is that worker, whether a scheduled run or a live session (`/<name>` in any harness). The
user is a worker too, with one difference: nobody is above them. A worker consists of:
- **Super.** The worker that manages it; for the artel worker it is the user. A super may hand a worker over to
  another worker, so the hierarchy is a tree that ends at the user.
- **Core prompt** (`core.md`). The worker's goal and the description of its work. Written by its super; the
  worker cannot change it and asks its super for a change (`artel worker send <super> …`).
- **Permissions** (`permissions.md`). What the worker may do, read and run. Both sides apply them: the worker
  obeys, and its super starts it accordingly (harness, model, environment, another unix user). A worker gets
  more by asking its super, and a worker grants no more than it holds itself.
- **Self prompt** (`self.md`). The worker's own fast memory: what it decided each next run must know at once.
- **Memory and plan.** `STATE.md`, `PLAN.md`, the append-only `SUMMARY.md` and `VERIFICATION.md`.
- **Skills** (`skills/<skill>/SKILL.md`). Not harness features: work the worker does repeatedly, described once,
  so that a run prompt, its super or the user only names it. Every harness sees them through links as
  `<worker>-<skill>`, and the worker's identity as the skill `<worker>`.
The identity of a worker is all of the above together. `artel run` puts back `SKILL.md`, `core.md` and
`permissions.md` when a run of the worker itself changed them.

## Ownership principle
Atomicity comes from ownership, not locks: each file has one author. A worker writes only in its directory
`agents/workers/<name>/` (except the three files of its super), the append-only journal, the `inbox/` of
another worker through `artel worker send`, and its own `src/` area. The artel worker assembles the main
files in `agents/planning/` from the workers' files. There is one exception: the `edit-plan` grant in the
worker's permissions allows changing the statuses of its own steps in `ROADMAP.md` under
`artel lock roadmap -- …`. Without that grant, there is no permission. `artel lock` does not check permissions;
this is an agreement that the artel worker monitors through the journal and history.

## Who is who
- **User.** Sets the goal in `goal.md`, answers occasional questions, and receives reports. Their time is valuable.
- **Artel worker** (`/artel`, `agents/workers/artel/`). Manager; its goal is `goal.md` and its super is the
  user. It turns `goal.md` into `agents/rules.md`, maintains the main plan, schedules the runs of workers, of
  one-off agents, of scripts and of itself, creates workers and writes their core prompts, permissions and
  skills, monitors quotas, and talks to the user. Within `goal.md`, it may do anything in the container; it
  proposes anything beyond `goal.md` to the user.
- **Partner** (`/partner`, `agents/workers/partner/`). The worker that acts together with the user; its super
  is the user. It keeps the user's own memory in the project (their tasks, notes, what is known about them, in
  `user/` of its directory), moves the user along, checks what the team hands to them, and passes to the team
  what needs no human. It is not scheduled: the user starts it, and a message to its inbox starts a short run.
  It holds the rights of the artel worker and, alone and only on the user's word, edits `goal.md`, its own core
  prompt and permissions, and the artel worker's.
- **Workers.** Each run is a separate process with no memory of the past beyond the files. It does one
  task and ends by writing to its `SUMMARY.md`.
- **One-off agents and scripts.** An entry of the schedule with a prompt or a command and no directory: a single
  task without a lasting goal or memory. The rules below bind it like any agent.
- **Concierge session.** A persistent Claude Code session in remote-control mode: it passes messages to the
  user and returns their answers.
- **Telegram bridge.** Where a project enables it, a service that alone reads the project's bot: it delivers the
  same messages and answers to the user's chat, and starts an agent process to answer what the user writes.
- **Runner.** `systemd --user` timers from `config.yaml` (`artel register`) invoke `artel run <agent>`:
  a prepare script, a slot queue (agents in one slot run sequentially), a window in the prompt, a hard limit
  with termination and a journal entry, and a commit of `agents/` after the run.

## Rules for all agents
- Do not edit `goal.md`, `rules.md`, `config.yaml`, `skills/`, `artel/`, another worker's directory, your own
  `SKILL.md`, `core.md` and `permissions.md`, or `planning/`, unless your permissions say so. Nobody but the artel worker may change the
  structure of `ROADMAP.md` (phases, IDs, criteria).
- Do not perform destructive operations on Git or project data without explicit permission in your permissions.
- Do not load secrets into context or print them (`auth.json`, `~/.codex/auth.json`,
  `~/.claude/.credentials.json`, provider keys): mention only the paths where they are stored.
- Do not bypass subscription limits or enable paid continuations. External actions (registrations, mail,
  purchases) require explicit permission in your permissions.
- Do not launch other workers or agents unless your permissions allow it (`launch`). Separate harness processes
  as executors of a subtask are allowed if your permissions allow them.
- **Sub-agents, for every worker including the artel worker:** built-in harness sub-agents (Claude's Agent tool, `spawn_agent` in
  Codex, `invoke_subagent` in agy) may use only models no higher than `sonnet`, luna (`gpt-5.6-luna`,
  `gpt-6-luna`), or `gemini flash`, with effort no higher than `high`. A sub-agent on opus, fable, sol, astra,
  terra, argon, or pro is forbidden: it burns through a five-hour subscription window in minutes. If the
  sub-agent model is not specified explicitly, treat that as an error and choose a cheap one. A strong model
  on a subtask is a separate harness run, not a sub-agent.
- `[x]` and “done” require evidence another agent can verify; a self-report is not evidence.
- Do not end a turn with “waiting” if nothing is running in the background: the live session will close and the
  runner will assume you are stuck.
- Agents speak to the user in the language of `goal.md` (the user's own language); system files and the plan
  may be in English.

## Where the rest lives
- The worker's directory: goal, run protocol, role, project knowledge, permissions, skills.
- Prompt library `artel/templates/prompts/` (catalogue `artel prompts`): `artel/worker` worker protocol and
  commands, `artel/plan` planning, `artel/channel` user communication, `artel/config` configuration and
  scheduling, `artel/environment` environment and quotas, `artel/delegation` and `roles/leader` delegation,
  `harness/*` harness runs, `procedures/*` procedures.
- The `artel help` command prints the subcommand list; `artel <command> --help` shows details.
