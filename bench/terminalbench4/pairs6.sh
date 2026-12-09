#!/bin/bash
# phase 2 of the controlled comparison (PHASE2.md): usage: pairs6.sh task:cap_seconds ... ; 5 repeats, native and precompact v6 started together, system docker through sg docker -c
export PATH=$HOME/.local/bin:$PATH
T=$HOME/tb4local; BIN=precompact-v6; SHA=7524f87e4e66d65fef5c703c1e92e49eda453d127ed36cb875041b30e99d09bd
set -a; . $HOME/.config/oxroute/env; set +a
export CLAUDE_FORCE_OAUTH=1

H="uvx --from harbor==0.28.0 harbor"
launch() { # arm task rep attempt cap
  MULT=$(python3 -c "print(round($5/28800, 5))")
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
date -u +%FT%TZ >> $T/ctl2_started
before=$(docker images -q | sort -u)   # the images built for this task are removed after its 5 repeats so the disk does not fill; call this script once per task
TASKS="$@"
for rep in 1 2 3 4 5; do
  if [ $((rep % 2)) = 1 ]; then order="$TASKS"; else order=$(echo $TASKS | tr " " "\n" | tac | tr "\n" " "); fi
  for tc in $order; do t=${tc%%:*}; cap=${tc##*:}
    for attempt in 0 1; do
      echo "$(date -u +%FT%TZ) start $t r$rep a$attempt load=$(cut -d' ' -f1-3 /proc/loadavg) avail_mb=$(free -m | awk '/Mem:/{print $7}')" >> $T/ctl.log
      launch native $t $rep $attempt $cap; launch pc $t $rep $attempt $cap
      sleep 45; while pgrep -f "job-name ctl-$t-(native|pc)-r$rep-a$attempt" >/dev/null; do sleep 15; done
      echo "$(date -u +%FT%TZ) end $t r$rep a$attempt load=$(cut -d' ' -f1-3 /proc/loadavg) avail_mb=$(free -m | awk '/Mem:/{print $7}')" >> $T/ctl.log
      bad=0; for arm in native pc; do infra_failed $T/out-ctl/ctl-$t-$arm-r$rep-a$attempt && { echo "$(date -u +%FT%TZ) $t $arm r$rep a$attempt died before the agent finished (infrastructure), listed" >> $T/ctl.log; bad=1; }; done
      [ $bad = 0 ] && break
    done
  done
done
new=$(comm -13 <(echo "$before") <(docker images -q | sort -u)); [ -n "$new" ] && docker rmi -f $new >/dev/null 2>&1; docker builder prune -f >/dev/null 2>&1
date -u +%FT%TZ >> $T/ctl2_finished
