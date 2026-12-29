#!/usr/bin/env bash
# Saves a run of the forecast job, and says whether anything went public.
#
# The live folder goes in first and only this job writes to it, so catching up with main can't conflict. RESULTS.md can
# change on main in the meantime, so the live numbers in it are worked out again on top of whatever is there now.
set -u

python -m nbaengine verify --since HEAD || exit 1        # this run only added to the record
git checkout -q -- results RESULTS.md
git add live
git commit -qm "Forecasts and results, $(date -u '+%Y-%m-%d %H:%M') UTC" || exit 1

for attempt in 1 2 3 4; do
  if git pull -q --rebase origin main; then
    python -m nbaengine record || exit 1
    git add results/live.json RESULTS.md
    git commit -q --amend --no-edit
    # The clock is read again here. If a game has started since the forecasts were made, none of them go up.
    python -m nbaengine verify --since HEAD~1 --before-tip || exit 1
    if git push -q origin HEAD:main; then
      echo "commit=$(git rev-parse HEAD)" >> "${GITHUB_OUTPUT:-/dev/null}"
      exit 0
    fi
    git checkout -q HEAD~1 -- results/live.json RESULTS.md 2>/dev/null || git checkout -q HEAD~1 -- RESULTS.md
    git commit -q --amend --no-edit
  else
    git rebase --abort 2>/dev/null
  fi
  sleep "${PAUSE:-10}"
done
echo "The record couldn't be saved in four tries. The next run starts over." >&2
exit 1
