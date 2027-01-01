# Changelog

Release notes of artel, written for the super agent of a running project. `artel update --apply` prints the
sections between the release a project had and the one it moved to. Every line says what changed and, after
"In a running project:", what such a project may want to do about it. Nothing here is an order: a project adopts
what suits its goal and its own tuning, and records the decision with `artel update --done`.

## Unreleased
- Messages to the user in Telegram (module `artel/telegram`, the bridge's limit message and the responder's prompt):
  every item that holds a task or a question for the user starts with ⚠️; an urgent and very important one starts
  with ‼️ and stands at the very start of the message; the two signs mean nothing else (a problem the team handles
  is now 🚧), and a message no longer says that nothing is needed from the user. A project whose identities or
  `bridge.strings` copy the old format (⚠️ as a block title, "Nothing is needed from you") may want to update them.

- Workers. An agent with a lasting goal and memory is now a worker: a directory `agents/workers/<name>/` with
  `SKILL.md` (the identity entry), `core.md` (CORE PROMPT: goal and way of working) and `permissions.md`
  (PERMISSIONS, with a `grants` list), all three written by the worker's super and not changeable by the worker;
  `self.md` (SELF PROMPT: the worker's own fast memory); `PLAN.md`, `STATE.md`, `SUMMARY.md`, `VERIFICATION.md`;
  `inbox/`; and `skills/<skill>/SKILL.md`, work the worker repeats, named by `task:` in `config.yaml`. Every
  harness sees a worker as the skill `/<name>` and its skills as `/<name>-<skill>`, through links to the worker's
  files (`artel link`). Workers form a tree by `super:` that ends at the user; a worker grants no more than it
  holds. The super agent is renamed the **elder** (`agents/workers/elder/`, `/elder`, `artel run elder`):
  its goal is `goal.md`, its super is the user, and its former skill text is split into a core prompt and the
  skills `setup`, `iteration` and `update`. New command `artel worker init | skill | list | show | check | send |
  inbox`; `artel team init` creates a worker. `artel run` builds the prompt from the worker's directory and the
  skill, announces unprocessed inbox messages, puts back `SKILL.md`, `core.md` and `permissions.md` when the
  worker's own run changed them (journal entry `core-restored`), and with `run_as:` starts the run as another
  unix user. The Telegram bridge answers as the elder by default. Removed templates: `skills/super`,
  `sphere/`, `agent-prompt.md`; the charter, `artel/elder`, `artel/team-design`, `artel/plan` and `artel/config`
  are rewritten in these terms (`edit` permission on the plan is now the grant `edit-plan`).
  In a running project: the earlier layout keeps working unchanged (`agents/agent-<name>.md`, `team/<name>/`,
  `skills/super`, the `super` entry in `config.yaml`; `artel skills --apply` does not remove `skills/super` while
  there is no `agents/workers/elder/`), so moving is the project's decision and can go one agent at a time.
  To move an agent: `artel worker init <name> --adopt` moves its memory and puts the text of its identity into
  `core.md` unchanged; then split that text (rights into `permissions.md`, repeated tasks into skills with
  `artel worker skill`), and fix paths in it. To move the manager: `artel worker init elder --adopt super`,
  compare the adopted `core.md` with `artel/templates/workers/elder/`; if the project did not reshape its
  iteration, run `artel worker init elder` once more to add the template skills and cut their text from `core.md`; rename the `super` entry in `config.yaml` to `elder` with
  `task: iteration` and no `prompt`, `artel register --apply`, then remove `skills/super`. Finish with
  `artel worker check`. The user should know that `/super` becomes `/elder`, and that the elder no longer
  edits its own core prompt: that file is the user's.
- The partner: a second worker laid out by `artel init` (`agents/workers/partner/`, `/partner`), a worker together
  with the user. It keeps the user's own memory in the project (`user/plan.md` with the user's tasks, `user/notes.md`,
  `user/profile.md`), talks to the user (the Telegram bridge answers as the partner where it exists), checks what
  the team hands to the user and passes to the team what needs no human; skills `requests` and `review`. It has no
  schedule: its entry in `config.yaml` has the new `schedule: none` (a unit without a timer) and the new
  `wake_on_message: true`, so `artel worker send partner …` starts one short run. It holds the rights of the
  elder plus three that `all` does not include and that it uses only on the user's word: `edit-goal` (`goal.md`),
  `own-core` (its own core prompt and permissions) and `manager-core` (the elder's). `artel run` reports in
  the journal (`goal-changed`) a run of a worker without `edit-goal` during which `goal.md` changed, and keeps in
  `agents/history/` the text it replaced when it put a worker's guarded files back. Workers are told to send what
  concerns the user's own tasks to the partner (`artel/channel`, `artel/elder`).
  In a running project: nothing appears by itself. To have a partner: `artel worker init partner`, copy the
  `partner` entry from `artel/templates/agents/config.yaml`, `artel register --apply`, `artel worker check`; tell
  the user that `/partner` is whom they talk to, and move what the manager kept about the user's own tasks into
  `agents/workers/partner/user/`. With the Telegram bridge, the partner becomes the responder unless
  `bridge.responder.role` names another worker. A project that does not want it changes nothing.
- Fixed: `artel run` could end with a traceback when the scope of a short run vanished between two reads.

- Telegram becomes a two-way channel: `artel tg bridge` (new file `bin/artel-tg`, service agent `telegram` in the
  config template) alone reads the project's bot. A message of the user starts a responder, a harness process
  with an agent identity (the super agent's by default), and its answer goes back; sessions are reply chains with
  a resumed model session; the first words of a session choose the model and effort; attachments are saved for
  the responder; a subscription limit is reported to the user with the quota windows. `artel notify` and
  `artel ask` are delivered through the bridge while it runs (`--via telegram` included), and the user's reply
  returns to the waiting agent. New commands `artel tg send | sessions | show | inbox | restart`, new prompt
  module `artel/telegram` (format of a message the user reads in Telegram), new `stop_timeout` of a service
  agent, `docs/telegram.md`. Before this, nothing read what the user wrote to the bot outside the minutes an
  `artel ask` was waiting.
  In a running project: nothing changes until the project enables it. If Telegram is the user's channel, copy the
  `telegram` agent and the commented `bridge:` block from `artel/templates/agents/config.yaml` into
  `agents/config.yaml`, set `dedicated_bot: true` and `enabled: true`, run `artel register --apply`, and check
  `agents/state/logs/telegram-bridge.log` for `poll-result`; add `channel/tg/` to `agents/.gitignore`; consider
  the module `artel/telegram` for identities of agents that write to the user. The user's language of the
  bridge's own notices is set in `bridge.strings`.

- `install/provision-base.sh` builds the image again: `install/inside/provision.sh` exited silently with code 2 when
  the project user did not exist yet, which is always the case in a fresh image build.
  In a running project: nothing to do; only new image builds were affected.

## v0.1.0 · 2026-11-13

- First tagged release: from here on `artel/` in a user project sits at a release (a tag `vMAJOR.MINOR.PATCH`) and
  `artel update` keeps it there. `artel update` reports the installed and the available release, `--apply` moves
  `artel/` with a self-check and a rollback and prints a review report, `--done "<decisions>"` closes the review;
  `artel.update` in `agents/config.yaml` selects `release` (default), `branch:<name>` or `off`.
  In a running project: an installation made before this release has `artel/` on a branch and updated it with
  `git pull`; its first `artel update --apply` moves it to the release. Its `skills/super/SKILL.md` predates the
  section "Artel releases": `artel skills --apply` refreshes an untouched copy, an edited copy needs that section
  and the changed "Collection" item merged by hand. `artel.update` may be added to `config.yaml`; without it the
  project follows releases.
- The super skill states that everything artel lays out is a default the user may change, and that a user's
  decision recorded in `goal.md` or `rules.md` outranks the skill, the prompt library and release notes.
  In a running project: move decisions the user made in conversation into `rules.md` as dated quotes, so later
  updates are judged against them.
- `artel run` appends one record per run to `agents/state/runs.jsonl`: outcome (`advanced`, `noop`, `blocked`,
  `failed`, `killed`), plan steps touched, tokens normalised across harnesses, spend per model including
  sub-agents. Module `artel/config`, section "Run records".
  In a running project: nothing to change; the file is there to answer which agents and tasks spend quota
  without advancing a step.
- Resuming a Codex session (`session: continue`) no longer fails: `codex exec resume` rejects `-C`, and the flag
  is not passed on a resumed run.
  In a running project: a Codex agent with `session: continue` that failed on every second run can be resumed
  with `artel run <agent> --force`.
- Every Claude process started by `artel run`, by the consilium driver and by the commands in `harness/claude`
  gets `--strict-mcp-config`, so account-level MCP connectors no longer add tens of thousands of tokens to each
  request.
  In a running project: identities or scripts that start `claude -p` themselves should pass the flag too; an
  agent that relies on an account connector needs it configured explicitly.
- The `consilium` skill is an operator-run discussion: a driver script (`skills/consilium/consilium.py`) runs the
  participants, and the convener pays for events instead of the whole discussion. Module `procedures/consilium`.
  In a running project: `artel skills --apply` installs the driver next to the skill; an identity that quotes the
  old consilium procedure needs recompiling.
