#!/bin/bash
# Reads the early volumes of Luthern (FA 29/124.3, 124.2, 124.1) with claude-opus-5-6 until done, until the weekly limit is reached or until ENDE (epoch seconds).
# Resumable: pages already read are skipped. DRY=1 only lists what would be read.
set -u; PYTHON=${PYTHON:-$HOME/Downloads/luzern/_arbeit_luthern/venv/bin/python}
W=~/Downloads/luzern/_arbeit_luthern; R=~/Repos/luzern-kirchenbuecher-data; OUT=$R/readings/luthern/gemischt_1587-1780.jsonl;
ENDE=${ENDE:-$(date -j -f "%Y-%m-%d %H:%M" "2027-01-04 03:45" +%s)}; cd "$W" || exit 1
KEYS=$(ls half | sed 's/.jpg$//' | awk -F_p '{n=$2+0} $1=="FA29_124.3"&&n>=6&&n<=200{print "1",$0} $1=="FA29_124.2"&&n>=14&&n<=120{print "2",$0} $1=="FA29_124.1"&&n>=2&&n<=147{print "3",$0}' | sort | cut -d' ' -f2)
offen(){ for k in $KEYS; do grep -q "\"k\": \"$k\"" "$OUT" 2>/dev/null || echo "$k"; done; }
echo "$(date '+%d.%m. %H:%M') offen: $(offen | wc -l | tr -d ' ') von $(echo "$KEYS" | wc -l | tr -d ' ')"
[ "${DRY:-}" = 1 ] && { offen | sed -n '1p;$p'; exit 0; }
fehl=0
while [ "$(date +%s)" -lt "$ENDE" ]; do
  N=$(offen | head -24); [ -z "$N" ] && { echo fertig; break; }
  vor=$(offen | wc -l)
  SPALTEN=2 TEILE=2.7 BREIT=1700 PROMPT=$R/prompts/alt.md EFF=low caffeinate -i $PYTHON $R/scripts/read_claude.py claude-opus-5-6 "$OUT" 8 $N 2>&1
  if [ "$(offen | wc -l)" -eq "$vor" ]; then fehl=$((fehl+1)); [ $fehl -ge 2 ] && { echo "abgebrochen: zweimal nichts gelesen (Limit erreicht oder Fehler, siehe FAIL-Zeilen)"; break; }; sleep 300; else fehl=0; fi
done
echo "$(date '+%d.%m. %H:%M') Ende, offen: $(offen | wc -l | tr -d ' ')"
