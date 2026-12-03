#!/bin/bash
# usage: run.sh label  (env passes through)
cd $(dirname "$0")/..; sid=""
ask(){ local s=$(date +%s.%N); out=$(claude -p "$1" --output-format json --dangerously-skip-permissions ${sid:+--resume $sid} 2>/dev/null); local e=$(date +%s.%N)
 sid=$(echo "$out" | python3 -c "import sys,json;print(json.load(sys.stdin)['session_id'])")
 echo "$out" | python3 -c "import sys,json;d=json.load(sys.stdin);u=d['usage'];print('$2', 'secs=%.1f'%($e-$s), 'ctx_in=%d'%(u['input_tokens']+u.get('cache_read_input_tokens',0)+u.get('cache_creation_input_tokens',0)), repr(d['result'][:60]))"; }
ask "Remember this secret code: ZEBRA-4417. Reply with ok." t0
for i in $(seq 0 11); do ask "Run cat files/f$i.txt and reply with only the first word of the file." t$((i+1)); done
ask "What was the secret code I asked you to remember at the start?" recall
