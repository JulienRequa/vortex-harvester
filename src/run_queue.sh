#!/bin/bash
# Run a list of fixed-body cases one after another, each followed by analysis.
# Queue file: one run per line, "name  <run_fixed.py arguments>"; # = comment.
# Safe to re-run: finished runs resume instantly, unfinished ones continue
# from their last checkpoint.
#
#   bash src/run_queue.sh queues/v011.txt
#
# Progress: runs/<name>/progress.log   Summary: runs/queue.log
cd "$(dirname "$0")/.."
grep -vE '^\s*(#|$)' "$1" | while read -r name args; do
  echo "[$(date '+%F %T')] start $name" >> runs/queue.log
  if python src/run_fixed.py --name "$name" $args > "runs/$name.out" 2>&1 \
     && python src/analyze.py "$name" > "runs/${name}_analysis.out" 2>&1; then
    echo "[$(date '+%F %T')] done  $name" >> runs/queue.log
  else
    echo "[$(date '+%F %T')] FAILED $name (see runs/$name.out)" >> runs/queue.log
  fi
done
echo "[$(date '+%F %T')] queue finished: $1" >> runs/queue.log
