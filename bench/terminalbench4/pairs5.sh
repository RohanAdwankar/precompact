#!/bin/bash
# controlled comparison (CONTROLLED.md): 5 repeats, native and precompact v6 started together, task order alternating, system docker through sg docker -c
export PATH=$HOME/.local/bin:$PATH
T=$HOME/tb4local; BIN=precompact-v6; SHA=7524f87e4e66d65fef5c703c1e92e49eda453d127ed36cb875041b30e99d09bd
set -a; . $HOME/.config/oxroute/env; set +a
export CLAUDE_FORCE_OAUTH=1
MULT=0.0833   # 2400 s of the 8 h task agent timeout
H="uvx --from harbor==0.28.0 harbor"
launch() { # arm task rep attempt
  job=ctl-$2-$1-r$3-a$4
  if [ $1 = native ]; then args="-a claude-code -m anthropic/claude-sonnet-5-5 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000 --ak max_turns=1000"
  else
    [ "$(sha256sum $T/$BIN | cut -c1-64)" = $SHA ] || { echo "$(date -u +%FT%TZ) $BIN sha mismatch, not launching $job" >> $T/ctl.log; exit 1; }
    args="--agent-import-path pc_agent:ClaudeCodePrecompact -m anthropic/claude-sonnet-5-5 --ae ANTHROPIC_BASE_URL=http://127.0.0.1:8899 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000 --ae ENABLE_TOOL_SEARCH=true --ak max_turns=1000"
  fi
  (cd $T && PC_WINDOW=67000 PC_BIN=$T/$BIN PYTHONPATH=$T nohup $H run -p ds/terminal-bench -i $2 $args --agent-timeout-multiplier $MULT -n 1 -o $T/out-ctl --job-name $job > $T/$job.log 2>&1 &)
}
infra_failed() { python3 - "$1" <<'PY'
import json,sys,glob
rs=glob.glob(sys.argv[1]+"/*__*/result.json"); bad=not rs
for f in rs:
    r=json.load(open(f)); e=r.get("exception_info")
    if not (r.get("agent_execution") or {}).get("finished_at"): bad=True
sys.exit(0 if bad else 1)
PY
}
date -u +%FT%TZ > $T/ctl_started
for rep in 1 2 3 4 5; do
  if [ $((rep % 2)) = 1 ]; then order="ontology-kg-querying coq-block-bound"; else order="coq-block-bound ontology-kg-querying"; fi
  for t in $order; do
    for attempt in 0 1; do
      echo "$(date -u +%FT%TZ) start $t r$rep a$attempt load=$(cut -d' ' -f1-3 /proc/loadavg) avail_mb=$(free -m | awk '/Mem:/{print $7}')" >> $T/ctl.log
      launch native $t $rep $attempt; launch pc $t $rep $attempt
      sleep 45; while pgrep -f "job-name ctl-$t-(native|pc)-r$rep-a$attempt" >/dev/null; do sleep 15; done
      echo "$(date -u +%FT%TZ) end $t r$rep a$attempt load=$(cut -d' ' -f1-3 /proc/loadavg) avail_mb=$(free -m | awk '/Mem:/{print $7}')" >> $T/ctl.log
      bad=0; for arm in native pc; do infra_failed $T/out-ctl/ctl-$t-$arm-r$rep-a$attempt && { echo "$(date -u +%FT%TZ) $t $arm r$rep a$attempt died before the agent finished (infrastructure), listed" >> $T/ctl.log; bad=1; }; done
      [ $bad = 0 ] && break
    done
  done
done
date -u +%FT%TZ > $T/ctl_finished
