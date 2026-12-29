#!/usr/bin/env bash
# telegram-smoke.sh · behavioural check of bin/artel-tg with a fake Bot API and mock responder processes
# (tests/telegram/test_bridge.py). Spends no quota and needs only python3: nothing contacts Telegram or starts
# claude, codex or agy. Where PyYAML is missing, tests/lib-no-pyyaml/ supplies a stand-in.
# Run from anywhere: bash tests/telegram-smoke.sh ; prints one summary line, shows the unittest output and exits
# non-zero on failure.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
python3 -c "import yaml" 2>/dev/null || export PYTHONPATH="$HERE/tests/lib-no-pyyaml${PYTHONPATH:+:$PYTHONPATH}"
unset ARTEL_AD ARTEL_AGENT ARTEL_HOME || true
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

if ! (cd "$HERE/tests/telegram" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_bridge) > "$T/log" 2>&1; then
  cat "$T/log"
  echo "FAIL · tests/telegram/test_bridge.py"
  exit 1
fi
n=$(sed -n 's/^Ran \([0-9][0-9]*\) tests\{0,1\} in .*/\1/p' "$T/log")
echo "all $n checks passed"
