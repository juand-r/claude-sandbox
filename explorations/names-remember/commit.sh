#!/usr/bin/env bash
# Run the tests, refuse to commit if they fail or if anything private is staged, then commit and push.
set -euo pipefail
cd "$(dirname "$0")"
./venv/bin/python -m pytest -q -n 4 tests
git add -A .
if git diff --cached --name-only | grep -E '(^|/)(private|data)/' ; then echo "private or data files staged, aborting" >&2; exit 1; fi
git commit -q -m "names-remember: $1" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01A4TuTjzkjay8RmQs32eBYr"
git push -q
git log -1 --format='%h %cI %s'
