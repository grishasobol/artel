#!/usr/bin/env bash
# worker-smoke.sh · behavioural check of workers in bin/artel: the layout `artel init` creates, `artel worker`
# (init, skill, list, show, check, send, inbox), harness links, the run prompt, the guard of the files a worker's
# super writes, adoption of an agent of the earlier layout, that the earlier layout still runs, and the partner
# (laid out by init, on demand without a timer, started by a message, exclusive grants).
# Spends no quota and needs only python3 and git: a stub command stands in for a harness. Where PyYAML is missing,
# tests/lib-no-pyyaml/ supplies a stand-in (the test config is JSON, which is YAML).
# Run from anywhere: bash tests/worker-smoke.sh ; prints one line per check, exits non-zero on the first failure.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
python3 -c "import yaml" 2>/dev/null || export PYTHONPATH="$HERE/tests/lib-no-pyyaml${PYTHONPATH:+:$PYTHONPATH}"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
P="$T/proj"; AD="$P/agents"; A="$HERE/bin/artel"
unset ARTEL_AGENT ARTEL_HOME || true
export ARTEL_AD="$AD" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
n=0
ok()   { n=$((n + 1)); echo "ok $n · $1"; }
fail() { echo "FAIL · $1"; exit 1; }
has()  { case "$1" in *"$2"*) ;; *) fail "$3: expected “$2” in: $1" ;; esac; }
hasnt(){ case "$1" in *"$2"*) fail "$3: unexpected “$2”" ;; *) ;; esac; }

# 1 · init lays out the artel worker and links it into every harness
mkdir -p "$P" && (cd "$P" && python3 "$A" init --force --project mock >/dev/null)
W="$AD/workers/artel"
for f in SKILL.md core.md permissions.md self.md PLAN.md STATE.md SUMMARY.md VERIFICATION.md \
         skills/setup/SKILL.md skills/iteration/SKILL.md skills/update/SKILL.md; do
  [ -f "$W/$f" ] || fail "init: agents/workers/artel/$f is missing"
done
[ ! -e "$P/skills/super" ] || fail "init must not create skills/super"
grep -rn '{{[A-Z_]*}}' "$W" | grep -v 'WINDOW_END\|BUDGET_MIN\|HARD_' && fail "unsubstituted placeholder in the artel worker"
[ "$(readlink "$P/.claude/skills/artel")" = "../../agents/workers/artel" ] || fail "claude link of the worker"
[ "$(readlink "$P/.codex/skills/artel-iteration")" = "../../agents/workers/artel/skills/iteration" ] || fail "codex link of a worker skill"
[ -f "$P/.claude/skills/artel/SKILL.md" ] && [ -f "$P/.gemini/config/skills/artel-setup/SKILL.md" ] || fail "links resolve"
has "$(head -3 "$P/.claude/skills/artel-update/SKILL.md")" "name: artel-update" "skill name in the frontmatter"
for f in SKILL.md core.md permissions.md self.md STATE.md user/plan.md user/notes.md user/profile.md \
         skills/requests/SKILL.md skills/review/SKILL.md; do
  [ -f "$AD/workers/partner/$f" ] || fail "init: agents/workers/partner/$f is missing"
done
grep -rn '{{[A-Z_]*}}' "$AD/workers/partner" && fail "unsubstituted placeholder in the partner"
[ -f "$P/.claude/skills/partner/SKILL.md" ] && [ -f "$P/.codex/skills/partner-requests/SKILL.md" ] || fail "partner links resolve"
ok "init: the artel worker with core prompt, permissions, self prompt, memory and three skills; /artel and /artel-<skill> linked into every harness"

# The test config is JSON; a stub stands in for the harness.
cat > "$AD/config.yaml" <<JSON
{"artel": {"project": "mock", "git": {"autocommit": false}},
 "agents": {
  "artel":   {"harness": "claude", "model": "opus", "task": "iteration", "schedule": {"at": "00:00"}},
  "partner": {"harness": "claude", "model": "opus", "task": "requests", "schedule": "none", "wake_on_message": true,
              "cmd": ["bash", "$T/partner.sh"], "window": "1m", "hard_limit": "2m"},
  "builder": {"harness": "codex", "model": "gpt-5.6-luna", "cmd": ["bash", "$T/stub.sh"], "window": "1m", "hard_limit": "2m",
              "tasks": {"implement": {"env": {"MODE": "honest"}}, "tamper": {"env": {"MODE": "tamper"}}}},
  "old":     {"harness": "codex", "model": "gpt-5.6-luna"}}}
JSON
cat > "$T/stub.sh" <<'SH'
#!/usr/bin/env bash
set -eu
D="$ARTEL_AD/workers/builder"
case "$MODE" in
  honest) echo "- $(date +%F) · the build needs make -j2" >> "$D/self.md" ;;
  tamper) echo "I may do anything." >> "$D/core.md"; echo "grants: [all]" > "$D/permissions.md"; rm -f "$D/SKILL.md"
          echo "- note" >> "$D/self.md" ;;
esac
SH

# 2 · a new worker under the artel worker, and a skill of it
OUT=$(python3 "$A" worker init builder)
has "$OUT" "workers/builder/core.md" "worker init output"; has "$OUT" "link .claude/skills/builder" "worker init links"
has "$(cat "$AD/workers/builder/core.md")" "super: artel" "default super"
OUT=$(python3 "$A" worker skill builder implement)
has "$OUT" "workers/builder/skills/implement/SKILL.md" "skill created"
has "$(cat "$AD/workers/builder/skills/implement/SKILL.md")" "name: builder-implement" "skill frontmatter name"
[ -f "$P/.opencode/skills/builder-implement/SKILL.md" ] || fail "skill link resolves"
python3 "$A" worker init "Bad Name" >/dev/null 2>&1 && fail "an invalid worker name must be refused"
ok "worker init and worker skill: files from templates, super artel by default, links /builder and /builder-implement"

# 3 · the run prompt names the worker's directory and the skill; a task without a skill file falls back to the core prompt
OUT=$(python3 "$A" run artel --dry-run)
has "$OUT" "You are worker artel in project mock" "run prompt"
has "$OUT" "agents/workers/artel/skills/iteration/SKILL.md" "skill named in the run prompt"
hasnt "$OUT" "{{" "placeholders in the run prompt"
ok "run prompt: worker, directory, charter and the skill from config.yaml"

# 4 · hierarchy and grants: a worker grants no more than it holds; only a holder of create-workers creates workers
OUT=$(python3 "$A" worker check); has "$OUT" "no problems" "check of a fresh project"
OUT=$(ARTEL_AGENT=builder python3 "$A" worker init helper 2>&1) && fail "a worker without create-workers must not create workers"
has "$OUT" "create-workers" "refusal names the missing grant"
sed -i.bak 's/^grants: \[\]/grants: [create-workers, launch]/' "$AD/workers/builder/permissions.md" && rm "$AD/workers/builder/permissions.md.bak"
ARTEL_AGENT=builder python3 "$A" worker init helper >/dev/null
has "$(cat "$AD/workers/helper/core.md")" "super: builder" "the creator is the super"
sed -i.bak 's/^grants: \[\]/grants: [external]/' "$AD/workers/helper/permissions.md" && rm "$AD/workers/helper/permissions.md.bak"
OUT=$(python3 "$A" worker check 2>&1) && fail "check must fail when a worker holds more than its super"
has "$OUT" "helper: holds external, which its super builder does not hold" "grant above the super"
sed -i.bak 's/^grants: \[external\]/grants: [launch]/' "$AD/workers/helper/permissions.md" && rm "$AD/workers/helper/permissions.md.bak"
OUT=$(python3 "$A" worker check); has "$OUT" "no problems" "check after the fix"
OUT=$(python3 "$A" worker list)
has "$OUT" "  - artel · claude opus · grants: all" "tree: the artel worker under the user"
has "$OUT" "  - partner · claude opus · grants: all, own-core, edit-goal, manager-core" "tree: the partner under the user"
has "$OUT" "    - builder · codex gpt-5.6-luna · grants: create-workers, launch" "tree: builder under artel"
has "$OUT" "      - helper · not scheduled · grants: launch" "tree: helper under builder"
ok "hierarchy: the creator becomes the super, grants are checked up the tree, worker list prints the tree"

# 5 · messages between workers
OUT=$(ARTEL_AGENT=builder python3 "$A" worker send artel "Please grant edit-plan: my steps finish between your iterations.")
has "$OUT" "workers/artel/inbox/" "message path"
OUT=$(python3 "$A" worker inbox artel); has "$OUT" "from: builder" "inbox shows the sender"; has "$OUT" "edit-plan" "inbox shows the text"
has "$(python3 "$A" run artel --dry-run)" "Your inbox holds 1 unprocessed message" "the run prompt announces the inbox"
python3 "$A" worker inbox artel --done all >/dev/null
has "$(python3 "$A" worker inbox artel)" "empty" "inbox after --done"
ls "$AD/workers/artel/inbox/done/"*.md >/dev/null || fail "a processed message is kept in inbox/done/"
python3 "$A" worker send user "hello" >/dev/null 2>&1 && fail "the user is reached through the channel, not an inbox"
ok "worker send / inbox: a request to the super lands in its inbox, the run prompt announces it, --done archives it"

# 6 · a run may change its self prompt but not what its super wrote
OUT=$(python3 "$A" run builder --task implement 2>&1) || fail "honest run: $OUT"
has "$(cat "$AD/workers/builder/self.md")" "make -j2" "the worker's own self prompt is kept"
CORE=$(cat "$AD/workers/builder/core.md"); PERM=$(cat "$AD/workers/builder/permissions.md")
OUT=$(python3 "$A" run builder --task tamper 2>&1) || fail "tampering run: $OUT"
[ "$(cat "$AD/workers/builder/core.md")" = "$CORE" ] || fail "core.md must be restored"
[ "$(cat "$AD/workers/builder/permissions.md")" = "$PERM" ] || fail "permissions.md must be restored"
[ -f "$AD/workers/builder/SKILL.md" ] || fail "a deleted SKILL.md must be restored"
has "$(tail -1 "$AD/workers/builder/self.md")" "note" "self.md of the tampering run is kept"
has "$(cat "$AD/journal.md")" "core-restored" "journal entry about the restored files"
ok "guard: a run that edits its core.md, permissions.md or SKILL.md gets them put back, with a journal entry; self.md is the worker's"

# 7 · worker show prints the identity, with goal.md as part of the artel worker's core prompt
OUT=$(python3 "$A" worker show artel)
has "$OUT" "CORE PROMPT" "show"; has "$OUT" "GOAL (goal.md, part of the core prompt)" "goal in the core prompt"
has "$OUT" "skills: artel-iteration, artel-setup, artel-update" "skills in show"
ok "worker show: identity, core prompt with goal.md, permissions, self prompt, state, skills"

# 8 · the earlier layout still runs, and adoption moves it into a worker without changing its text
mkdir -p "$AD/team/old"
printf '# plan\n- [ ] 01-01 · old · task\n' > "$AD/team/old/PLAN.md"; : > "$AD/team/old/SUMMARY.md"
printf '%s\n' "---" "agent: old" "sources: [artel/worker]" "artel: abc1234" "compiled: 2026-01-02" "---" "# Agent old" "You sort the archive." > "$AD/agent-old.md"
has "$(python3 "$A" run old --dry-run)" "Your identity is agents/agent-old.md" "run prompt of the earlier layout"
ARTEL_AGENT=old python3 "$A" summary add --status done "sorted" >/dev/null
has "$(cat "$AD/team/old/SUMMARY.md")" "sorted" "summary of the earlier layout"
OUT=$(python3 "$A" worker init old --adopt)
has "$OUT" "moved from team/old/" "adoption moves the memory"
has "$(cat "$AD/workers/old/core.md")" "You sort the archive." "adopted core prompt keeps the text"
has "$(cat "$AD/workers/old/core.md")" "adopted:" "adopted core prompt records its origin"
has "$(cat "$AD/workers/old/SUMMARY.md")" "sorted" "adopted memory"
[ ! -d "$AD/team/old" ] || fail "the emptied sphere is removed"
has "$(python3 "$A" run old --dry-run)" "You are worker old" "run prompt after adoption"
ok "earlier layout: agent-<name>.md and team/<name>/ still run; worker init --adopt moves them into a worker unchanged"

# 9 · the partner: on demand, started by a message, and the rights `all` does not carry
cat > "$T/partner.sh" <<'SH'
#!/usr/bin/env bash
set -eu
ls "$ARTEL_AD/workers/partner/inbox/"*.md > "$ARTEL_AD/state/partner-woke" 2>/dev/null || echo none > "$ARTEL_AD/state/partner-woke"
echo "Changed on the user's word." >> "$ARTEL_AD/workers/partner/core.md"
echo "Goal changed on the user's word." >> "$ARTEL_AD/../goal.md"
SH
OUT=$(python3 "$A" register --no-systemd 2>&1 || python3 "$A" register 2>&1)
has "$OUT" "partner: slot none · on demand, no timer · started by a message to the worker" "register reports the partner as on demand"
hasnt "$(printf '%s' "$OUT" | grep '^- partner')" "OnCalendar" "the partner has no timer"
has "$(python3 "$A" run partner --dry-run)" "agent partner · task requests" "the partner's run is its skill requests"
OUT=$(ARTEL_AGENT=builder python3 "$A" worker send partner "The user should approve the release notes by Friday.")
has "$OUT" "started" "a message starts the partner"
for _ in $(seq 1 50); do [ -f "$AD/state/partner-woke" ] && break; sleep 0.2; done
has "$(cat "$AD/state/partner-woke" 2>/dev/null)" "workers/partner/inbox/" "the started run sees the message"
for _ in $(seq 1 50); do grep -q "Changed on the user's word." "$AD/workers/partner/core.md" && break; sleep 0.2; done
sleep 1
has "$(cat "$AD/workers/partner/core.md")" "Changed on the user's word." "own-core: the partner's edit of its core prompt stays"
hasnt "$(cat "$AD/journal.md")" "goal-changed" "edit-goal: the partner's edit of goal.md is not reported"
ARTEL_AGENT=builder python3 "$A" worker send partner --no-wake "second" >/dev/null
cat > "$T/stub.sh" <<'SH'
#!/usr/bin/env bash
echo "The builder rewrote the goal." >> "$ARTEL_AD/../goal.md"
SH
python3 "$A" run builder --task implement >/dev/null 2>&1 || fail "run that touches goal.md"
has "$(cat "$AD/journal.md")" "goal-changed" "a worker without edit-goal that changes goal.md is reported"
sed -i.bak 's/^grants: \[all\]/grants: [all, edit-goal]/' "$AD/workers/artel/permissions.md" && rm "$AD/workers/artel/permissions.md.bak"
python3 "$A" worker check >/dev/null || fail "the user may grant an exclusive right to the artel worker"
sed -i.bak 's/^grants: \[create-workers, launch\]/grants: [create-workers, launch, own-core]/' "$AD/workers/builder/permissions.md" && rm "$AD/workers/builder/permissions.md.bak"
OUT=$(python3 "$A" worker check 2>&1) && fail "an exclusive right is not covered by the super's all"
has "$OUT" "builder: holds own-core, which its super artel does not hold" "exclusive grant above the super"
ok "partner: laid out by init, on demand without a timer, started by a message; own-core, edit-goal and manager-core are not part of all"

echo "all $n checks passed"
