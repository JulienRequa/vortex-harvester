#!/bin/bash
# Run validation cases one after another, each followed by its analysis.
# Safe to re-run: finished runs resume instantly from their final checkpoint,
# unfinished ones continue from their last checkpoint.
#
#   bash src/run_validation.sh re100_D40:100:40 re200_D20:200:20 re200_D40:200:40
#
# Progress: runs/<name>/progress.log   Summary: runs/validation_queue.log
cd "$(dirname "$0")/.."
for spec in "$@"; do
  IFS=: read name re D <<< "$spec"
  echo "[$(date '+%F %T')] start $name" >> runs/validation_queue.log
  if python src/run_fixed.py --re "$re" --D "$D" --name "$name" > "runs/$name.out" 2>&1 \
     && python src/analyze.py "$name" > "runs/${name}_analysis.out" 2>&1; then
    echo "[$(date '+%F %T')] done  $name" >> runs/validation_queue.log
  else
    echo "[$(date '+%F %T')] FAILED $name (see runs/$name.out)" >> runs/validation_queue.log
  fi
done
echo "[$(date '+%F %T')] queue finished" >> runs/validation_queue.log
