---
name: artel-update
description: A new artel release handled by the artel worker inside a scheduled run: move artel/ with artel update --apply, judge every change of the release against the evidence of this project (adopt, adapt, decline, defer), close the review with artel update --done. Done when artel update prints "up to date" without an open review.
argument-hint: [details for this run]
---
# artel · update: a new artel release

If you are not the artel worker yet in this session, read `agents/workers/artel/SKILL.md` first: this skill is
done as that worker, within its permissions.

By default `artel/` follows the releases of its origin (`artel.update` in `config.yaml`: `release`,
`branch:<name>` or `off`). If the user set another rule (no updates, a pinned version, ask first), that rule
governs and this section applies only as far as it allows. An update has two parts with different owners.

**Moving `artel/` belongs to the command.** When `artel update` reports a newer release, run `artel update
--apply` in the same iteration. It moves `artel/` to the release, checks that the new `artel` command starts and
still reads this project, returns to the previous release when it does not, records the move in the journal and
in `agents/state/artel-update.json`, and prints the review report: release notes, changed files by area,
core prompts whose sources changed, skill copies that differ from their templates. From then on the command, the
charter and the prompt library are the new ones, and nothing in `agents/` or `skills/` has changed. A refusal
names its reason (local changes or commits in `artel/`, an unreachable origin, a failed self-check): remove the
cause when it is yours to remove, otherwise the installed release stays and the user reads about it in your report.

**What this project takes from the release is your decision.** A release is written for every project; this one
has its own goal, team, pipelines and a history of tuning that the release authors never saw. Judge each change
in the report against the evidence of this project, not against the release notes:
- **adopt** what repairs a problem seen here (journal, `artel-issue` entries, SUMMARY files) or makes the current
  process cheaper or more reliable without changing what it is for;
- **adapt** what fits in idea but lands on something the project reshaped (an edited skill copy, a rebuilt
  pipeline, a split role): carry the idea over by hand and keep the project's shape;
- **decline** what serves a kind of work this project does not do, contradicts `goal.md`, `rules.md` or a user's
  decision, or would undo tuning that this project's results support;
- **defer** what cannot be told apart from another change made in the same iteration.

Where a change lands: skill copies in `skills/` (`artel skills --apply` refreshes copies nobody edited; an edited
copy is merged by hand through `artel snapshot`); core prompts of workers (`artel prompts status` names them; read the module
diff and recompile under “Tuning” in `artel/team-design`); `config.yaml`, timers and services (new keys are
described in `artel/config`; the `artel register` dry run shows unit changes); project modules, scripts and
pipelines of your own that depend on changed commands or formats; the container, when the install scripts now
set up something this one lacks. A charter change already binds every agent on its next run: check that no
core prompt contradicts it. Adopted changes are ordinary corrections under step 4 of the skill `iteration`: snapshot, journal entry, and the
limit of 2–3 significant changes per iteration, where refreshing an untouched copy does not count and a change
in how agents work does.

Close the review with `artel update --done "<adopted; adapted; declined and why; deferred>"`; until then every
`artel update` repeats the report, so a review may span iterations and a deferred item is not lost. Done when
`artel update` prints “up to date” without an open review, every line of `artel prompts status` and `artel
skills` is either clean or explained in the closing note, and `artel schedule` runs without an error. The user's
next report names the release, what was adopted and what was declined.
