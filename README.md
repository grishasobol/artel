# artel

A system for long-lived teams of LLM agents. The user describes a goal, the installer builds a container,
and from then on a artel worker runs the project on its own: it writes the plan, assembles a team of agents,
runs them on a schedule, watches subscription quotas and reports back to the user. The charter every agent
reads is `charter.md`; the work plan of this repository is `todo.md`.

The name is the Russian word *артель* (pronounced ar-TEL): a self-governing crew of workers that takes a
contract on agreed terms, divides the work among themselves and answers for it through an elder. Here the elder
is the artel worker, the contract is `goal.md`, and the agreed terms are your subscription limits.

## The idea
Work that takes weeks, or has no end at all, cannot be done in one chat session. artel splits it into two phases.

**Phase 0.** The installer starts the artel worker's first run in the container. The artel worker turns the goal
into testable rules, writes a roadmap with a detailed near horizon, studies the environment (which harnesses
and models are available, their quotas and limits) and designs a team of workers: not sub-agents of one session, but
agents with a lasting goal and memory, each with its own directory, permissions, skills and timer. The artel
worker is a member of that team itself: it schedules its own management iteration.

**Phase 1.** Workers wake up by timer, take tasks from their part of the plan, do them, record evidence
and deviations, and hand off. Every few hours the artel worker wakes up, reads what changed (plans, summaries,
quotas, failures, escalations, the environment) and corrects what needs correcting: core prompts and skills of workers, the team,
the schedule, the plan, the distribution of work across subscriptions. Questions only a human can answer go
to the user through a channel. The user becomes a rare but important participant.

## Terms
- **User project.** Everything that belongs to one user goal: the container `artel-<name>` and its home
  directory `/home/artel` with `goal.md`, `agents/`, `skills/`, `src/`, `artel/`, `scratch/`. One user
  project, one container.
- **Harness.** The agent program that executes a prompt: `claude` (Claude Code), `codex` (OpenAI Codex CLI),
  `agy` (Google Antigravity CLI), `opencode`. artel supports all four both as the installer's harness and as
  agents inside the container.
- **Worker.** An agent whose goal and memory outlive one session, harness or model: a directory
  `agents/workers/<name>/` with a core prompt and permissions (written by its super, not changeable by the
  worker), a self prompt (its own fast memory), memory and plan, and skills (work it repeats, described once).
  Its identity is all of these together; every harness sees it as the skill `/<name>` and its skills as
  `/<name>-<skill>`. Workers form a tree by their supers that ends at the user. A run of a worker is a separate
  harness process on a schedule, not a sub-agent.
- **Artel worker.** The worker `artel` (`/artel`), formerly called the super agent: the manager. Its goal is
  `goal.md` and its super is the user. It schedules the runs of workers, of one-off agents, of scripts and of
  itself, creates workers and tunes their core prompts, permissions and skills.
- **Partner.** The worker `partner` (`/partner`): a worker together with the user. It keeps the user's own
  memory in the project (tasks, notes, what is known about them), talks to the user, checks what the team hands
  to them, and on the user's word may change `goal.md` and the core prompts of itself and of the artel worker.
  It has no schedule: the user starts it, and a message of a worker to its inbox starts a short run.
- **Concierge session.** A permanent Claude Code session in remote-control mode inside the container: the
  channel between the agents and the user.
- **Telegram bridge.** Optional service (`artel tg bridge`): the only reader of the project's bot. The user
  writes to the bot and an agent answers in a session; reports and questions of the agents arrive there too.

## What it looks like for the user
1. Clone this repository on a Linux machine that stays on.
2. Open your harness (any of the four) in the clone and call `/artel-create`. The installer asks about the
   goal, the code, the limits and the subscriptions in quiz mode, installs Incus if needed, builds the image,
   creates the container, transfers harness credentials (without reading your keys) and writes `goal.md` in
   your own words.
3. The installer starts the artel worker's first run inside: it writes `agents/rules.md` and the plan,
   assembles the team and enables the schedule. The installation ends with a working container and a
   one-screen cheat sheet of how to manage it (`artel cheatsheet`). Every step is a default the user can change,
   including installing from inside a container they created themselves (`docs/install.md`, section 8).
4. From then on the agents work by themselves. The user gets reports and questions through the concierge
   session or Telegram, and can enter the container at any time, read `agents/planning/STATE.md` or call
   `/artel` by hand.

The installer's instruction: `docs/install.md` (part 1 installation, part 2 what the artel worker does).

## Layout of a user project (`/home/artel` by default)
```
goal.md         the project's constitution: the goal in the user's words. Only the user changes it
AGENTS.md       introduction for any live harness session (CLAUDE.md is a symlink to it)
agents/         the development process, its own git repository: rules.md (the goal decoded by the artel
                worker), planning/ (ROADMAP, STATE, SUMMARY, VERIFICATION), workers/<name>/ (a worker: SKILL.md,
                core.md, permissions.md, self.md, PLAN, STATE, SUMMARY, VERIFICATION, inbox/, skills/),
                journal.md, environment.md, config.yaml, prompts/ (project modules), escalations/, history/,
                scripts
skills/         project skills such as consilium (/consilium: a council of models run by a driver script);
                symlinked, together with every worker (/artel, /<worker>, /<worker>-<skill>), into the skill directories of all harnesses
                (.claude, .codex, .agents, .gemini/config, .config/opencode, .opencode)
src/            the project's code: git submodules and directories mounted from the host. All work happens here
artel/          this repository as a submodule at its latest release: charter, the artel command (in PATH),
                templates, prompt library
scratch/        drafts, outside git
```
The root and `agents/` are git repositories without a remote: the history of every run is committed
automatically (`artel run`), container snapshots cover the rest. Nothing from `agents/` ends up in the
project's own repositories under `src/`.

## Structure of this repository
```
README.md, charter.md, todo.md        overview, the agents' charter, the work plan of artel itself
CHANGELOG.md                          release notes, read by the artel worker of a running project after an update
.agents/skills/artel-create/          the installer skill; .claude/.codex/.opencode/skills link to it
.agents/skills/artel-dev/             the skill for developing artel itself; .claude/skills links to it
docs/install.md                       installer instruction (quiz) and a description of the artel worker
docs/harness-auth-guide.md            how to log the four harnesses in automatically inside the container
docs/channel.md, docs/research/       the file protocol with the concierge session; a survey of comparable systems
docs/telegram.md                      the Telegram bridge: sessions, responder, commands, settings, diagnostics
bin/artel                             the CLI (python3 + PyYAML): init, link, run, register, quota, notify, ask, …
bin/artel-tg                          the Telegram bridge and its command line (python3 stdlib), run as `artel tg`
install/provision-base.sh             the artel-base image (inside: install/inside/provision.sh)
install/artel-up.sh                   the project container: mounts, GPU, noVNC, artel clone at the latest
                                      release, artel init
install/auth-transfer.sh              credential transfer into the container (codex/opencode/agy from the host,
                                      Claude only by a token from auth.json; keys are never read)
install/apply-auth.sh                 login setup inside the container from auth.json
templates/home/                       the root of a user project: AGENTS.md, goal.md, README, gitignore
templates/agents/                     contents of agents/: planning/, journal, environment, config, concierge
templates/skills/                     the consilium skill that artel init puts into the project's skills/;
                                      consilium/consilium.py is the driver of a consilium
templates/workers/artel/              the artel worker: identity, core prompt, permissions and its skills setup,
                                      iteration and update (artel init)
templates/workers/partner/            the partner: identity, core prompt, permissions, the user's memory
                                      (user/plan.md, notes.md, profile.md) and its skills requests and review
templates/worker/                     the files of a new worker and of a new skill (artel worker init, artel
                                      worker skill)
templates/prompts/                    the prompt library for the artel worker (artel/, roles/, harness/,
                                      procedures/), read in place
templates/rules.md                    the agents/rules.md template the artel worker fills in during phase 0
templates/auth.json                   an example credentials file for auth-transfer.sh --auth-file
```

## The `artel` command
Lives in `artel/bin` of the submodule and is in the container's PATH. `artel help` prints the list; the main
ones: `init` (project layout), `link` (skill symlinks into every harness), `prompts` (prompt library catalog,
module text, provenance status of core prompts), `worker` (create a worker or a skill, list the tree, show
an identity, check structure and grants, send a message to a worker's inbox), `run <agent> [--task name]` (a run through a slot with a window
and a hard limit), `schedule` (slots and their load, agents with tasks and timers in one table), `register
--apply` (systemd --user timers from `config.yaml` plus the quota cache timer), `quota` (a snapshot of the
quotas of the four harnesses: from a cache younger than 10 minutes, or a full poll with `--fresh` taking up
to a minute), `notify` and `ask` (contact with the user), `team`, `summary`, `journal`, `lock`, `snapshot`,
`commit`, `env`, `update` (keeps `artel/` at the latest release of its origin, see “Releases and updating”).

Running an agent: `artel run <agent> [--task name]` reads `agents/config.yaml`, runs the prepare script, takes
the slot, substitutes the window, the budget and the task name into the prompt, starts the harness, kills it
at the hard limit with a journal entry, appends one record to `agents/state/runs.jsonl` (outcome, steps
touched, tokens per model), and after completion commits `agents/` and the root (under an inter-process lock). The content of the work lives in the worker's directory `agents/workers/<name>/`: a task named in the schedule
is one of its skills. An agent may have
several tasks with different schedules (`tasks:`), each with its own timer `artel-<project>-<agent>.<task>`.

A slot is a lane of parallelism: agents of one slot run strictly one after another, agents of different slots
run concurrently. A timer firing on a busy slot queues up (by default for up to 4 hours) and starts seconds
after the holder exits, however long it ran; a repeated firing of the same run is coalesced. When an agent
finishes before its window ends, the next one in the queue takes the slot at once. A failure of the artel worker or a
failure at harness login goes to the user channel immediately; a worker is paused after three failures
in a row until `artel run <agent> --force` (counters in `agents/state/failures.json`). Harness login variables
from `~/.config/artel/auth.env` (written by `apply-auth.sh`) are passed to children.

## Releases and updating
A release is a tag `vMAJOR.MINOR.PATCH` in this repository, published as a GitHub release; `CHANGELOG.md` holds
its notes, written for the artel worker of a running project. The installation clones the repository into the
container and puts `artel/` at the latest release (`install/artel-up.sh --artel-ref` names another version).

From then on the project keeps itself current. In every timer run the artel worker calls `artel update`: it
fetches the origin and says which release is installed and whether a newer one exists. `artel update --apply`
moves `artel/` to the new release, checks that the new command starts and still reads the project, returns to the
previous release when it does not, and prints a review report: release notes, changed files by area, core prompts
whose sources changed, skill copies that differ from their templates. The command, the charter and the prompt
library are new at once (a run in progress picks the new code up at its next `artel` call); nothing in `agents/`
or `skills/` is touched. What the project takes from the release is the artel worker's decision, change by change:
a project has its own goal, pipelines and tuning, and not every change suits it. `artel update --done "<decisions>"`
closes the review, and the journal keeps what was adopted and what was declined.

The tools for carrying a change over: `artel skills --apply` refreshes the copies of the template skills
(`consilium`) that nobody edited (the previous version goes to `agents/history/`), removes copies of skills that
no longer exist in the templates, and leaves an edited copy alone with a diff command; `artel prompts status`
shows which core prompts have changed sources; a repeated `artel init` overwrites nothing and only adds what is
missing. `artel env` shows the installed release and commit.

All of this is the default, like everything else artel lays out. `artel.update` in `agents/config.yaml` switches
a project to a branch (`branch:<name>`) or stops updates (`off`); `artel update --apply --to <tag>` pins a version;
an `artel/` with local changes or commits of its own is never overwritten, the command refuses and says why. The
user may reshape the layout, the pipelines and the way the artel worker and the other agents work at installation
or at any later time; such decisions go into `goal.md` or `agents/rules.md` and no update reverts them.

## Status
The core (slot and timer runs, artel worker iterations, the concierge session as a service, the quota snapshot
of four harnesses, the channel through the concierge) has been used in production on one user project. The
current layout (artel and `agents/` as submodules, `skills/` with symlinks, `/artel-create` on the host,
`/artel`, `auth.json`) has been exercised on a live container. The Telegram bridge was ported from a bridge
that served one user project; the port is covered by offline tests only. Not yet verified: `ask` through
Telegram with a live bot; OpenRouter balance probes with a live key; DeepSeek, Moonshot and Copilot quota probes are written
from provider documentation. Open work and known defects: `todo.md`.

## License
MIT, see `LICENSE`.
