#!/bin/bash
# merge_branches.sh <branch>...: joins finished branches into the branch you stand on, one after the other, and stops at the first conflict and says where.
# Afterwards every changed module of the game is checked for syntax.  Run the tests after each branch, not only at the end: then you know whose change broke what.
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"; before=$(git rev-parse HEAD)
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "there are changes that are not committed"; exit 1; }
for b in "$@"; do
  n=$(git rev-list --count "HEAD..$b"); [ "$n" = 0 ] && { echo "$b: nothing new"; continue; }
  git log --format='  %h %ad %s' --date=format:%H:%M "HEAD..$b" | cut -c1-150
  git merge --no-ff -m "Merge $b" "$b" > /dev/null || { echo "$b CONFLICT in:"; git diff --name-only --diff-filter=U | sed 's/^/  /'; echo "repair, git add, git commit --no-edit, then go on with the rest"; exit 1; }
  echo "$b merged ($n commits)"
done
for f in $(git diff --name-only --diff-filter=d "$before" | grep 'web/src/.*\.js$'); do node --input-type=module --check < "$f" || echo "BROKEN $f"; done
