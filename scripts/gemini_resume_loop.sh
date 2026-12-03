#!/usr/bin/env bash
# Keep running the Gemini final-design trials on the free tier until complete.
#   nohup caffeinate -i bash scripts/gemini_resume_loop.sh >> results/gemini_final_run.log 2>&1 &
# After a daily-quota stop it sleeps until 00:10 Pacific (quota reset) and resumes;
# after transient errors it retries in 10 minutes; it gives up after 2 hard failures.
set -uo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
CONFIG=${CONFIG:-configs/gemini_laptop.yaml}
MODEL=${MODEL:-gemini-3.1-flash-lite}
fails=0
while true; do
  echo "=== $(date -u +%FT%TZ) run $CONFIG"
  $PY -u -m src.run --config "$CONFIG" 2>&1 | grep --line-buffered -E "^\[run\]|Error|Traceback"
  status=$($PY -c "import json,sys,yaml;c=yaml.safe_load(open('$CONFIG'));print(json.load(open(c['output_dir']+'/run_meta.json'))['models']['$MODEL']['status'])")
  echo "=== status: $status"
  case "$status" in
    complete*) echo "=== finished"; exit 0 ;;
    stopped*)  secs=$($PY -c "
from datetime import datetime,timedelta;from zoneinfo import ZoneInfo
n=datetime.now(ZoneInfo('America/Los_Angeles'));t=(n+timedelta(days=1)).replace(hour=0,minute=10,second=0,microsecond=0)
print(int((t-n).total_seconds()))")
               echo "=== daily quota: sleeping ${secs}s until 00:10 Pacific"; sleep "$secs" ;;
    partial*)  echo "=== transient errors: retry in 10 min"; sleep 600 ;;
    *)         fails=$((fails+1)); echo "=== failure $fails/2"; [ $fails -ge 2 ] && exit 1; sleep 600 ;;
  esac
done
