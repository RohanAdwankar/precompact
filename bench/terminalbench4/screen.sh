#!/bin/bash
# phase 2 screening (PHASE2.md): one native-only run per task of pool.json, window 50000, cap 900 s, one at a time; the images a run built are removed afterwards so the disk does not fill
export PATH=$HOME/.local/bin:$PATH
T=$HOME/tb4local
set -a; . $HOME/.config/oxroute/env; set +a
export CLAUDE_FORCE_OAUTH=1
H="uvx --from harbor==0.28.0 harbor"
for t in $(python3 -c "import json;print(' '.join(json.load(open('$HOME/precompact-readme/bench/terminalbench4/pool.json'))))"); do
  [ -d $T/out-scr/scr-$t-native-r1-a0 ] && continue
  before=$(docker images -q | sort -u)
  echo "$(date -u +%FT%TZ) screen $t load=$(cut -d' ' -f1-3 /proc/loadavg) free_gb=$(df -BG --output=avail $HOME | tail -1)" >> $T/screen.log
  (cd $T && $H run -p ds/terminal-bench -i $t -a claude-code -m anthropic/claude-sonnet-5-5 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000 --ak max_turns=1000 --agent-timeout-multiplier 0.03125 -n 1 -o $T/out-scr --job-name scr-$t-native-r1-a0 > $T/scr-$t.log 2>&1)
  after=$(docker images -q | sort -u); new=$(comm -13 <(echo "$before") <(echo "$after")); [ -n "$new" ] && docker rmi -f $new >/dev/null 2>&1
  docker builder prune -f >/dev/null 2>&1
done
date -u +%FT%TZ > $T/screen_finished
