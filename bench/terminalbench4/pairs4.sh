#!/bin/bash
# pass 4: every run capped at 10 minutes of agent time, windows shrunk so compaction fires inside that: native CLAUDE_CODE_AUTO_COMPACT_WINDOW=20000 (fires at about 26k real tokens), precompact limit 26000. rules in README.md. usage: SHA=<sha256 of precompact binary> BIN=precompact-vN ./pairs4.sh
export PATH=$HOME/.local/bin:$PATH
T=/home/worker/tb4
export CLAUDE_CODE_OAUTH_TOKEN=$(cat $HOME/.config/precompact/token) CLAUDE_FORCE_OAUTH=1
MULT=0.0209   # 600 s of the 8 h task agent timeout
launch() { # arm task rep
  job=cap-$2-$1-r$3-a0
  if [ $1 = native ]; then args="-a claude-code -m anthropic/claude-sonnet-5-5 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=20000 --ak max_turns=1000"
  else
    [ "$(sha256sum $T/$BIN | cut -c1-64)" = $SHA ] || { echo "$(date -u +%FT%TZ) $BIN sha mismatch, not launching $job" >> $T/pass4.log; exit 1; }
    args="--agent-import-path pc_agent:ClaudeCodePrecompact -m anthropic/claude-sonnet-5-5 --ae ANTHROPIC_BASE_URL=http://127.0.0.1:8899 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000 --ae ENABLE_TOOL_SEARCH=true --ak max_turns=1000"
  fi
  (cd $T && PC_WINDOW=26000 PC_BIN=$T/$BIN PYTHONPATH=$T nohup harbor run -p ds/terminal-bench -i $2 $args --agent-timeout-multiplier $MULT -n 1 -o $T/out-cap --job-name $job > $T/$job.log 2>&1 &)
}
date -u +%FT%TZ > $T/pass4_started
for rep in 1 2; do for t in ontology-kg-querying coq-block-bound batched-eval-parity; do
  while [ "$(free -m | awk '/Mem:/{print $7}')" -lt 6000 ]; do sleep 30; done
  launch native $t $rep; launch pc $t $rep
  sleep 30; while pgrep -f "job-name cap-$t-(native|pc)-r$rep-a0" >/dev/null; do sleep 15; done
done; done
date -u +%FT%TZ > $T/pass4_finished
