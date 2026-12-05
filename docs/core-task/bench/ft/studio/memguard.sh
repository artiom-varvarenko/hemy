#!/bin/bash
# Studio-side guard for the reader1 training run: every 15 s, read the system-wide free memory percentage;
# if it falls below 10%, stop the training process (its pid is the first argument). Also stops it after the time box
# (second argument, minutes). Logs to logs/reader1-memguard.log. Touches no other process.
PID=$1; BOX_MIN=${2:-70}
LOG=~/hemy-finetune/logs/reader1-memguard.log
START=$(date +%s)
echo "$(date '+%F %T') guard start pid=$PID box=${BOX_MIN}min" >> $LOG
while kill -0 $PID 2>/dev/null; do
  FREE=$(memory_pressure | tail -1 | sed -E 's/[^0-9]*([0-9]+)%.*/\1/')
  SW=$(vm_stat | awk '/Swapouts/ {gsub("\\.","",$2); print $2}')
  echo "$(date '+%F %T') free=${FREE}% swapouts=$SW" >> $LOG
  if [ -n "$FREE" ] && [ "$FREE" -lt 10 ]; then
    echo "$(date '+%F %T') FREE BELOW 10%: stopping pid $PID" >> $LOG; kill $PID; break
  fi
  if [ $(( $(date +%s) - START )) -gt $(( BOX_MIN * 60 )) ]; then
    echo "$(date '+%F %T') TIME BOX ${BOX_MIN} min reached: stopping pid $PID" >> $LOG; kill $PID; break
  fi
  sleep 15
done
echo "$(date '+%F %T') guard end" >> $LOG
