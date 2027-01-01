---
name: artel-dev
description: Develop the artel system itself in a clone of its repository (not a user project). Holds the procedures a change goes through: the checks before every commit, how a string-only change and a change in logic are verified, the CHANGELOG line, evidence in todo.md, and cutting a release. Use when changing bin/artel, bin/artel-tg, install/, templates/, docs/ or the charter, before committing to this repository, when asked to "run the checks", "verify the change", "cut a release", "/artel-dev".
---

# /artel-dev

You are changing artel itself. `CLAUDE.md` in the root of this repository holds the invariants (language, layout,
conventions, git); `README.md`, `charter.md` and `todo.md` hold what artel is, what every agent obeys and the plan.
This skill holds the procedures. A change is finished when every section below that applies to it holds, and each
claim is backed by a command and its output, a commit or a path.

## Checks before every commit
All of these pass on any machine with python3 and git (macOS is fine) and spend no quota:
```
python3 -m py_compile bin/artel bin/artel-tg
bash -n install/*.sh install/inside/*.sh
bin/artel help >/dev/null
git ls-files | xargs grep -lE "$(printf '[\xd0\x90-\xd1\x8f\xd0\x81\xd1\x91]')" 2>/dev/null   # Cyrillic; expect: README.md, CLAUDE.md, AGENTS.md
bash tests/telemetry-smoke.sh                   # run records: `artel run` with saved harness logs and a stub
bash tests/consilium-smoke.sh                   # consilium driver with mock participants
bash tests/update-smoke.sh                      # artel update against a local origin with release tags
bash tests/telegram-smoke.sh                    # the Telegram bridge against a fake Bot API and stub harnesses
bash tests/worker-smoke.sh                      # workers: init, skills, links, hierarchy and grants, inbox, guard, adoption
```
Where PyYAML is missing, `tests/lib-no-pyyaml/` stands in for it (the test config is JSON). A smoke test that
fails is reported with its output; it is not skipped and not edited to pass.

## Verifying a change to `bin/artel`
- **String-only** (translation, wording): the AST is identical modulo string literals. This prints `same`:
  ```
  python3 - <<'PY'
  import ast, subprocess
  def norm(src):
      tree = ast.parse(src)
      for node in ast.walk(tree):
          if isinstance(node, ast.Constant) and isinstance(node.value, str):
              node.value = ""
      return ast.dump(tree)
  old = subprocess.check_output(["git", "show", "HEAD:bin/artel"], text=True)
  print("same" if norm(old) == norm(open("bin/artel").read()) else "DIFFERENT")
  PY
  ```
- **Logic**: the behavioural mock on a Linux host (`artel` depends on `systemd --user`, Incus and the four
  harnesses). The mock used so far (todo.md step 01-13): clone, create an empty project directory, export
  `ARTEL_AD` to its `agents/`, then run `artel init`, `artel prompts`, `artel skills --apply`, `artel worker init
  <name>`, `artel run <agent> --dry-run`, `artel schedule`, `artel register` without `--apply`, `artel cheatsheet`,
  and confirm that nothing generated contains Cyrillic. A reproducible `tests/smoke.sh` for this is open work
  (todo.md step 04-03); when it exists, run it instead and cite its output.
- A new subcommand appears in the module docstring (`artel help`) and, where a smoke test covers its area, in
  that test.

## Renames
A placeholder (`{{UPPER_CASE}}`), a prompt module name, a section heading or a file in `templates/prompts/` is
referenced by exact name across files. After a rename, `grep -rn "<old name>" .` over the whole repository
prints nothing outside `CHANGELOG.md` and `todo.md` history.

## CHANGELOG
A commit that changes what a running project sees (the command, the charter, a prompt module, a skill template,
a project template, the install scripts) has a line under `## Unreleased` in `CHANGELOG.md`: what changed and
what a project may want to do about it. Research reports, plan edits, tests and this skill need no line.

## Plan
A step in `todo.md` is marked `[x]` only with evidence another person can check, written into the step. Where
an executor (sub-agent, other harness) failed, the step records where and why. Deferred and rejected ideas go
into the table at the end of `todo.md` with a reason.

## Commit
One line in English: what changed and why. Nothing project-specific or secret in the diff
(`git diff --cached` read in full before committing). Files changed by someone else in the working tree are
left out of the commit.

## Cutting a release
Only when the user asks. A release is an annotated tag `vMAJOR.MINOR.PATCH` on `main`; running installations
follow these tags, so a pushed tag is never moved or deleted. The release is done when:
- `## Unreleased` in `CHANGELOG.md` is renamed to `## vX.Y.Z · <date>` and a new empty `## Unreleased` is above it;
- the checks above pass on the commit to be tagged, `bash tests/update-smoke.sh` among them (a release whose
  command does not start is rolled back by every installation);
- `git tag -a vX.Y.Z -m vX.Y.Z` is on that commit, and `main` and the tag are pushed;
- `gh release create vX.Y.Z --title vX.Y.Z --notes-file <that section>` has published it, and
  `gh release view vX.Y.Z` shows it.
