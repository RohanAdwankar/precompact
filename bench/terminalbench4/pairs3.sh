#!/bin/bash
# pass 3: precompact v4 vs native, rs-archive-clone and coq-block-bound, 3 repeats, each pair started together. rules in README.md
export PATH=$HOME/.local/bin:$PATH
T=/home/worker/tb4
SHA=f729f798b992fe3fc4491348d73c9c74488bb8388270a13f2f20852c04d37e73
export CLAUDE_CODE_OAUTH_TOKEN=$(cat $HOME/.config/precompact/token) CLAUDE_FORCE_OAUTH=1
wait_mem() { while [ "$(free -m | awk '/Mem:/{print $7}')" -lt 6000 ]; do sleep 60; done; }
infra_failed() { # same rule as pairs.sh: no trial result, or an exception other than a timeout or a rejected no-network verifier or an exit after the result event
  python3 - "$1" <<'PY'
import json,sys,glob,os
rs=glob.glob(sys.argv[1]+"/*__*/result.json")
bad=not rs
for f in rs:
    e=json.load(open(f)).get("exception_info")
    if not e: continue
    txt=json.dumps(e).lower()
    if "timeout" in txt or "network_mode" in txt: continue
    if "nonzeroagentexitcodeerror" in txt:
        log=os.path.join(os.path.dirname(f),"agent","claude-code.txt")
        if os.path.exists(log) and '"type":"result"' in open(log,errors="ignore").read().replace(' ',''): continue
    bad=True
sys.exit(0 if bad else 1)
PY
}
launch() { # arm task rep attempt
  job=v4-$2-$1-r$3-a$4
  if [ $1 = native ]; then args="-a claude-code -m anthropic/claude-sonnet-5-5 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000 --ak max_turns=1000"
  else
    [ "$(sha256sum $T/precompact-v4 | cut -c1-64)" = $SHA ] || { echo "$(date -u +%FT%TZ) precompact-v4 sha mismatch, not launching $job" >> $T/pass3.log; exit 1; }
    args="--agent-import-path pc_agent:ClaudeCodePrecompact -m anthropic/claude-sonnet-5-5 --ae ANTHROPIC_BASE_URL=http://127.0.0.1:8899 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000 --ae ENABLE_TOOL_SEARCH=true --ak max_turns=1000"
  fi
  (cd $T && PC_BIN=$T/precompact-v4 PYTHONPATH=$T nohup harbor run -p ds/terminal-bench -i $2 $args -n 1 -o $T/out-v4 --job-name $job > $T/$job.log 2>&1 &)
}
date -u +%FT%TZ > $T/pass3_started
for rep in 1 2 3; do for t in rs-archive-clone coq-block-bound; do for attempt in 0 1 2; do
  wait_mem
  launch native $t $rep $attempt; launch pc $t $rep $attempt
  sleep 30
  while pgrep -f "job-name v4-$t-(native|pc)-r$rep-a$attempt" >/dev/null; do sleep 30; done
  bad=0
  for arm in native pc; do infra_failed $T/out-v4/v4-$t-$arm-r$rep-a$attempt && { echo "$(date -u +%FT%TZ) $t $arm repeat $rep attempt $attempt died from infrastructure, not counted" >> $T/pass3.log; bad=1; }; done
  [ $bad = 0 ] && break
done; done; done
date -u +%FT%TZ > $T/pass3_finished
