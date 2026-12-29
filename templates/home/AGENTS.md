# User project {{PROJECT}} (artel system)

This is the user project root and the `artel` user's home directory in the container. The artel team of workers works
here: `artel run` starts agents on schedule, and the user and artel worker can open a live session for any harness
(claude, codex, agy, opencode). All four harnesses read this file: Claude sees it as `CLAUDE.md`, while codex and
opencode see it as `AGENTS.md` (symlinks are created by `artel link`).

## What is where
- `goal.md` contains the project goal in the user's words. Do not edit it without their direct permission.
- `agents/` contains the development process: `rules.md` (the artel worker's interpretation of the goal),
  `planning/` (ROADMAP, STATE, SUMMARY, VERIFICATION), `workers/<name>/` (a worker: identity, core prompt, permissions, self
  prompt, memory, skills), `journal.md`, `environment.md`, `config.yaml`, project prompt modules `prompts/`,
  `escalations/`, `history/`, and work-management scripts. Its own Git repository.
- `skills/` contains project skills such as `consilium` (`/consilium [deep] <request>`: a council of models that
  returns one agreed answer), linked into all harnesses. Workers are linked there too: `/<worker> [message]`
  brings a worker's identity into the session (`/artel` is the manager, `/partner` is the user's own worker: it keeps the user's tasks and notes and is the
  one to talk to), `/<worker>-<skill>` is one of its skills.
- `src/` contains project code: submodules and host-mounted directories. All project work happens here; commits
  to project repositories are made only from here.
- `artel/` is the artel system (submodule, kept at a release of its origin by `artel update`): charter
  `artel/charter.md`, `artel` command (`artel/bin`, in PATH), prompt library `artel/templates/prompts/`
  (catalogue: `artel prompts`), and templates. Do not edit it by hand; record defects and feature requests with
  `artel journal --type artel-issue`.
- `scratch/` contains drafts and large data; it is outside Git.

## Rules for any session here
- Before working, read `artel/charter.md` (the short charter) and `agents/rules.md`.
- Work on the project only in `src/`. Manage plans, journal, and state only in `agents/` through the `artel`
  command (`artel help`). Do not touch the directory of a worker you are not
  (`agents/workers/<name>/`).
- Harness sub-agents may use only cheap models (sonnet, codex luna, gemini flash) with effort no higher than high.
  A strong model on a subtask is a separate harness run (the prompt library's `harness/*` modules).
- Do not bypass subscription limits. Do not perform destructive operations on project data without permission.
- Artel worker: `/artel` (`agents/workers/artel/`); `artel worker list` shows every worker. The first run (started by the installer) fills
  `agents/rules.md`, the plan, the team of workers, and the schedule; each later run is one management iteration.
  `artel cheatsheet` prints one screen of commands for managing this project.
