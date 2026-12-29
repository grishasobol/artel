---
name: artel/team-design
description: How a super (first of all the artel worker) designs workers and writes them from the prompt library: what a worker consists of (core prompt, permissions, self prompt, memory, skills), roles and slots, harness and model selection, compiling a core prompt (sources, distillation, invariants, provenance), granting permissions, and tuning. For the artel worker and for any worker that holds create-workers.
requires: [artel/config]
---

# Workers and how to write them

## A worker is a directory
A worker is an agent whose goal and memory outlive one session, harness or model: `agents/workers/<name>/`
(`artel worker init <name> [--super <worker>]`). You, its super, write three files it cannot change; the rest
is its own.

| file | content | author |
|---|---|---|
| `SKILL.md` | the identity entry: which files make the worker, live session and run | super (from the template; rarely edited) |
| `core.md` | CORE PROMPT: goal, place in the project, how to work, role, project knowledge | super |
| `permissions.md` | PERMISSIONS: allowed, forbidden, reading, programs, plan, quotas, questions; `grants` | super |
| `self.md` | SELF PROMPT: what the worker decided every next run must know at once | worker |
| `PLAN.md`, `STATE.md`, `SUMMARY.md`, `VERIFICATION.md` | memory and plan | worker |
| `skills/<skill>/SKILL.md` | work it repeats, with a done criterion; `<worker>-<skill>` in every harness | worker or super |
| `inbox/` | messages from other workers (`artel worker send`) | others |

The core prompt is compiled once from the prompt library and your own project knowledge, removing everything
unnecessary and making the parameters specific. The worker then runs dozens of times from this text, so every
unnecessary line is multiplied by the number of runs, while every missing line produces a bad run.

The run prompt assembled by `artel run` is short: the worker, its directory, the charter, the skill or task
named in `config.yaml`, and the window. It is not written or edited; all substantive content belongs in the
worker's directory, and editing it does not require re-registering timers. `artel worker show <name>` prints
what a run reads; `artel worker check` verifies the structure, the hierarchy, the grants and the size of the
files read at every start.

## Prompt library
It lives in `artel/templates/prompts/`, is read directly, and is neither copied nor edited (it is updated with artel).
The catalog with descriptions is `artel prompts`; the module text is `artel prompts show <name>`.

| group | modules | purpose |
|---|---|---|
| `artel/` | `worker`, `plan`, `channel`, `telegram`, `config`, `environment`, `delegation`, `team-design` | artel system mechanics |
| `roles/` | `leader`, `developer` | how to act in a role, without artel-specific details |
| `harness/` | `claude`, `codex`, `agy`, `opencode` | how to run a harness headlessly: commands, flags, models, accounting, pitfalls |
| `procedures/` | `consilium` | multi-step procedures assembled from harness modules; `consilium` points to the skill of the same name |

A module has frontmatter with `name`, `description`, and `requires` (modules without which it is unclear). Store
project knowledge that you write yourself and reuse in several core prompts (builds, tests, data, your security rules)
in `agents/prompts/<name>.md` with the same frontmatter: `artel prompts` shows it alongside the library.

## Compiling a core prompt
1. **Define the worker**: its goal (a lasting result with a check, not a task list), role, area (roadmap steps,
   folders, and files), harness and model, slot, and the skills it will be run for.
2. **Choose sources.** Usually: `artel/worker` (for everyone), the role module, the harness module the worker
   uses (its tool details), `artel/delegation` and executor harness modules if the worker delegates, and project
   modules from `agents/prompts/`. Expand `requires`.
3. **Distil.** From each source, take only what this worker needs. From `artel/worker`, a worker without the
   `edit-plan` grant does not need `lock roadmap`, and a worker without `ask-user` does not need `ask`. From a
   harness module, a worker does not need session sections if it does not manage sessions. Make it specific:
   instead of "thresholds in the permissions", write the thresholds; instead of "default executor", write the
   model and fallback for this project.
4. **Do not shorten invariants**: the run protocol and evidence rule (`artel/worker`) and charter prohibitions
   (`artel/charter.md` is read by the worker itself, but repeat the rules about sub-agents and other workers'
   directories as they apply to its tools).
5. **Record provenance** in the frontmatter of `core.md`: `worker`, `super`, `sources` (module list), `artel`
   (the commit shown by `artel env`), and `compiled` (date). `artel prompts status` then reports which sources
   changed since that point.
6. **Check length.** Aim for 60–120 lines. More means the role should be split, repeated work belongs in a
   skill, or you pasted a whole module instead of a distillation. Under 40 usually means the project knowledge
   is insufficient.
7. **Dry run**: `artel run <worker> --task <skill> --dry-run` shows the command and run prompt.

Sections of `core.md` (the skeleton is `artel/templates/worker/core.md`):
1. **Goal**: the lasting result the worker exists for, with a check another agent can run.
2. **Place in the project**: role, area, neighbours, harness and model with tool-specific details.
3. **How to work**: a distillation of the run protocol and commands from `artel/worker`.
4. **Role**: a distillation of the role module with project parameters (who to delegate to, which models).
5. **What to know about the project**: facts needed to do the work correctly: data locations, build and
   verification commands, terms, and accepted decisions. A link to a project file is better than a retelling.

## Permissions
`permissions.md` is read by the worker and applied by you. In its text: what is allowed and forbidden, what the
worker may read (for example nothing above its repository and its own directory), which programs it may run,
its right over the main plan, quota thresholds, and whether it may ask the user. In its frontmatter, `grants`:
short names of the rights that matter for the hierarchy (`create-workers`, `edit-plan`, `ask-user`, `launch`,
`external`, `own-core`, `all`, and names of your own). Rules:
- You grant no more than you hold: `artel worker check` compares the `grants` of every worker with its super's.
- Apply a restriction from your side where the harness allows it, because a prompt alone is a request: the
  worker's entry in `config.yaml` sets the harness and model, `env`, `mcp_config`, the slot and `run_as` (the run
  belongs to another unix user with its own home, login and file rights).
- A worker asks for a right with `artel worker send <you> …`; grant it by editing `permissions.md` with a
  `prompt-change` journal entry, or refuse with the reason in the worker's inbox.
- With `create-workers` a worker becomes the super of what it creates. You may also hand one of your workers
  over to another worker by changing `super:` in its `core.md`; the tree still ends at the user.

## Skills
A skill is not a harness feature: it is work the worker does again and again, described once
(`artel worker skill <worker> <skill>`): what to do, the done criterion (checkable by command or file), artifacts
and commit, what to do if there is no work. Skill names match the `task`/`tasks` keys in `config.yaml`, so a
schedule line, you or the user only name the skill; `artel link` exposes it in every harness as
`<worker>-<skill>` through a link to the worker's file, and the worker itself as `<worker>`. A prompt written
anew for each run is the exception, for one-off parameters. A worker writes skills for itself when it sees
repetition; you write one when you want the work done in a particular way.

## Designing the team of workers
- Start with the smallest team: one executor and one reviewer plus you are often enough; work that needs no lasting goal or memory is a one-off agent
  (an entry of `config.yaml` with a `prompt:`) or a script (`cmd:`), not a worker. Add a role when recurring
  work of another type or a conflict of areas becomes visible.
- A role is a plan area plus an operation type plus a set of project files. Write areas must not overlap.
- Production and acceptance are different roles or different skills of one worker. The acceptor checks evidence and may
  return a step to `[~]` with comments in the journal.
- Search and information gathering are a separate cheap role (Gemini Flash, luna); decisions and code use a strong model.
- As an expensive-model leader, a worker on fable or sol writes little itself: it delegates subtasks and sub-agents to
  cheap executors, then checks and finishes them (modules `roles/leader`, `artel/delegation`). This combines strong
  judgment with cheap execution.
- Keep names short and Latin: workers `builder`, `reviewer`, `scout`; skills `implement`, `review`, `research`.
- **Slots.** Agents in one slot run strictly one at a time, so one slot for the whole team makes the whole team a
  queue. Share a slot only for agents writing to the same files; reading, searching, checking, another repository,
  and worktrees in `scratch/` get their own slots. Agents in different slots that commit to one repository use
  `artel lock <repo> -- git …`. `artel schedule` shows load and warns when everyone is in one slot.
- Creation: `artel worker init <name>` makes `workers/<name>/` from the templates; write `core.md` and
  `permissions.md`, add skills, then add the entry to `config.yaml` (harness, model, slot, and scheduled tasks)
  and run `artel worker check`.

## Harness and model selection (guidelines; check `environment.md`)
| work | harness / model | why |
|---|---|---|
| web search, candidate collection, summaries | agy Gemini Flash, codex luna | cheap, fast, separate quota |
| routine edits, tests, scripts | codex luna (`gpt-5.6-luna`, `gpt-6-luna`) | cheap, follows instructions well |
| complex code, architecture, debugging | codex `gpt-6.1-sol` (or `gpt-6-astra`, expensive), claude opus/fable, agy `gemini-4-argon` | solution quality |
| review, acceptance | claude sonnet/opus or codex sol, a different harness from the author | a second view from another model |
| management (you) | claude opus/fable | long context, file work |
Subscription quotas are independent: distribute work so no single window becomes the bottleneck. agy has two groups
with separate limits (Gemini; Claude and GPT-OSS); the second is a reserve pool for review when Claude's weekly window
is near its limit. Spend Claude more sparingly than the others: its window is shared with the user's interactive work.

## Tuning a worker
Triggers: a recurring problem in SUMMARY, STATE, or the journal (not a one-off); a request in your inbox;
`artel prompts status` shows that sources of a core prompt changed after an artel update; models or quotas
changed; a line the worker keeps in its `self.md` that belongs in its core prompt.
1. `artel snapshot agents/workers/<name>/core.md --note "why"` (or `permissions.md`, or the skill).
2. Make a minimal, targeted edit, one change at a time. New recurring work is a new skill and a `tasks` entry,
   not a paragraph in the core prompt. Update `artel`/`compiled` in the frontmatter.
3. Write a `prompt-change` journal entry: what changed, why, and which SUMMARY entries should be used to check the effect.
4. In your `STATE.md`, note that the next 1–2 runs of the worker must be checked.
5. If it got worse: restore the version from `history/` and record it.
Your own core prompt and permissions are your super's: the artel worker's belong to the user. Your own way of
working changes in your `self.md` and skills, with the same snapshot and journal entry.

## Run parameters in `config.yaml`
Usually `prompt` is unnecessary. Set it only for parameters of a particular run (mode, item-count limit, or special
handling of `{{PREPARE}}` data) and keep it short. Several tasks with different schedules are described in `tasks`
(module `artel/config`).
