#!/bin/bash
# Alle Renderschritte nacheinander: ./run.sh /tmp/bs  (Ergebnis: /tmp/bs/v, /tmp/bs/h)
OUT=${1:-/tmp/bs}; cd "$(dirname "$0")"
for step in "passes v" "empty v" "masks v" "trails v" "passes h" "empty h" "masks h" "trails h" "layers v" "layers h"; do
  set -- $step
  [ -f "$OUT/$2/.done_$1" ] && continue
  python3 scene.py $1 $2 "$OUT/$2" > "$OUT/log_$1_$2.txt" 2>&1 && touch "$OUT/$2/.done_$1"
  echo "$(date +%H:%M) $step $?" >> "$OUT/progress.txt"
done
