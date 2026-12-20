#!/usr/bin/env bash
# The test command — run by the Owner after approving a feature spec.
#
# Usage:   ./scripts/write-acceptance-tests.sh <feature-name>
# Example: ./scripts/write-acceptance-tests.sh refrigeration-filter
#
# What it does:
#   1. Safety checks (right branch, approved spec, Antigravity installed)
#   2. Asks Gemini (Antigravity CLI) to write acceptance tests per TEST_AUTHOR.md
#   3. Refuses to save if Gemini touched anything outside tests/acceptance/
#   4. Saves the tests with the [test-author] label the automatic checks look for

set -euo pipefail

feature="${1:-}"
spec="docs/specs/${feature}.md"

stop() { echo ""; echo "STOPPED: $1"; exit 1; }

# ---- 1. Safety checks ----------------------------------------------------
[ -n "$feature" ] || stop "Give the feature name, e.g.: ./scripts/write-acceptance-tests.sh refrigeration-filter"

branch=$(git rev-parse --abbrev-ref HEAD)
[ "$branch" = "feature/${feature}" ] || stop "You're on '$branch'. Switch to feature/${feature} first (Claude Code creates it after the spec pull request is merged)."

[ -f "$spec" ] || stop "No spec found at $spec"
grep -qE "^- Status: Approved by Founder" "$spec" || stop "The spec isn't marked 'Approved by Founder' yet. Approve it first (Gate 1)."

[ -f "TEST_AUTHOR.md" ] || stop "TEST_AUTHOR.md is missing from this project."

# Level 3 and 4 features need their sign-offs before any tests are written.
level=$(grep -oE '^- Risk level: *[1-4]' "$spec" | grep -oE '[1-4]$' | head -1 || true)
[ -n "$level" ] || stop "The spec has no '- Risk level: <1-4>' line."
golden="docs/clinical/golden_sets/${feature}.csv"
if [ "$level" -ge 3 ]; then
  grep -qE '^- Compliance answer: *[^ ]' "docs/regulatory/${feature}.md" 2>/dev/null \
    || stop "Risk level $level: record the compliance team's answer in docs/regulatory/${feature}.md first (the '- Compliance answer:' line)."
fi
if [ "$level" -eq 3 ]; then
  [ -f "$golden" ] || stop "Risk level 3 needs a golden set at $golden."
  python3 - "$golden" <<'PY' || stop "Risk level 3: a second pharmacist must verify every golden-set row (second_verified_by) first."
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1], newline="")))
ok = rows and all((r.get("second_verified_by") or "").strip() for r in rows)
sys.exit(0 if ok else 1)
PY
fi
if [ -f "$golden" ]; then
  unverified=$(python3 - "$golden" <<'PY'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1], newline="")))
print(sum(1 for r in rows if not (r.get("verified_by") or "").strip()))
PY
)
  if [ "$unverified" != "0" ]; then
    echo "Note: $unverified golden-set row(s) aren't verified yet. Gemini will skip them,"
    echo "and the feature can't be released until you verify or remove them."
    echo ""
  fi
fi

[ -z "$(git status --porcelain)" ] || stop "There are unsaved changes. Ask Claude Code to commit them first, so Gemini's work can be checked on its own."

command -v agy >/dev/null 2>&1 || stop "Antigravity CLI (agy) isn't installed or isn't on your PATH."

# ---- 2. Ask Gemini to write the tests -----------------------------------
echo "Gemini is writing acceptance tests for: $feature"
echo "This usually takes a few minutes..."
echo ""

# Options confirmed with `agy --help` (agy 1.6.1, Dec 2026):
#   --print-timeout  time limit for non-interactive mode
#   --mode accept-edits  write test files without stopping to ask
#   --sandbox        run with terminal restrictions
#   -p               run one prompt non-interactively
agy --print-timeout 20m --mode accept-edits --sandbox -p "You are the Test Author. Follow TEST_AUTHOR.md exactly.
Write the acceptance tests for the approved feature spec at ${spec}.
Read only the files TEST_AUTHOR.md allows. Write only inside tests/acceptance/.
Update tests/acceptance/TRACEABILITY.md, and tests/acceptance/QUESTIONS.md if anything is unclear.
Tag every question [OWNER] or [ARCHITECT], as TEST_AUTHOR.md explains.
Finish with the plain-English summary TEST_AUTHOR.md asks for."

# ---- 3. Check Gemini stayed inside its folder ---------------------------
# Remove cache folders the test check may have created (also ignored by .gitignore)
find tests -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf .pytest_cache

outside=$(git status --porcelain | awk '{print $2}' | grep -v '^tests/acceptance/' || true)
if [ -n "$outside" ]; then
  echo ""
  echo "Gemini changed files outside tests/acceptance/:"
  echo "$outside"
  stop "Nothing was saved. Review these changes (or undo them with: git checkout -- . && git clean -fd) and run the command again."
fi

[ -n "$(git status --porcelain tests/acceptance)" ] || stop "Gemini didn't write or change any tests."

# ---- 4. Save with the [test-author] label --------------------------------
gemini_version=$(agy --version 2>/dev/null | head -1 || true)
[ -n "$gemini_version" ] || gemini_version="unknown (agy --version gave no answer)"

git add tests/acceptance
git commit -q -m "[test-author] Acceptance tests for ${feature}" -m "Written by: Gemini via Antigravity CLI, ${gemini_version}"

echo ""
echo "Done. Acceptance tests saved for: $feature"
if [ -s tests/acceptance/QUESTIONS.md ]; then
  owner=$(grep -c '\[OWNER\]' tests/acceptance/QUESTIONS.md || true)
  architect=$(grep -c '\[ARCHITECT\]' tests/acceptance/QUESTIONS.md || true)
  echo ""
  echo "Gemini raised questions — see tests/acceptance/QUESTIONS.md."
  echo "  For you:            $owner"
  echo "  For the Architect:  $architect"
  echo "Next step: tell Claude Code \"Gemini has questions\"."
else
  echo ""
  echo "Next step: tell Claude Code \"tests are ready\"."
fi
