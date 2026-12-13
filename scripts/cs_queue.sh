#!/bin/bash
# Run a list of tasks x variants x repeats, N in parallel.
# Usage: [REPS=3] cs_queue.sh PREFIX "task1 task2" "A D" [PARALLEL]
# Run names are PREFIX-rK-TASK-VARIANT; repeats are interleaved so a stopped queue leaves balanced cells.
P=$1; TASKS=$2; VARS=${3:-"A D"}; N=${4:-2}; REPS=${REPS:-1}
D=$(dirname "$0")
. "$D/cs_env.sh"; bash "$D/cs_proxy.sh"
for r in $(seq 1 "$REPS"); do for t in $TASKS; do for v in $VARS; do echo "$t $v $r"; done; done; done \
  | xargs -P "$N" -L1 sh -c 'bash '"$D"'/cs_run.sh '"$P"'-r$2-$0 $1 $0'
echo "$(date -u +%H:%M) queue $P done" >> $HOME/ple/logs/summary.txt
