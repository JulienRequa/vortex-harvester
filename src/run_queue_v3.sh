#!/bin/bash
# Like run_queue_v2.sh, plus forced (prescribed-motion) runs -> analyze_forced.py.
# Spring-mounted runs
# (arguments contain --Ustar) use analyze_spring.py, fixed runs analyze.py.
#   caffeinate -i bash src/run_queue_v3.sh queues/<file>.txt
cd "$(dirname "$0")/.."
grep -vE '^\s*(#|$)' "$1" | while read -r name args; do
  echo "[$(date '+%F %T')] start $name" >> runs/queue.log
  if [[ "$args" == *--forced-A* ]]; then an="src/analyze_forced.py"
  elif [[ "$args" == *--Ustar* ]]; then an="src/analyze_spring.py"; else an="src/analyze.py"; fi
  if python src/run_fixed.py --name "$name" $args > "runs/$name.out" 2>&1 \
     && python "$an" "$name" > "runs/${name}_analysis.out" 2>&1; then
    echo "[$(date '+%F %T')] done  $name" >> runs/queue.log
  else
    echo "[$(date '+%F %T')] FAILED $name (see runs/$name.out)" >> runs/queue.log
  fi
done
echo "[$(date '+%F %T')] queue finished: $1" >> runs/queue.log
