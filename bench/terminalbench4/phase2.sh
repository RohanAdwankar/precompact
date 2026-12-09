#!/bin/bash
# phase 2 orchestration (PHASE2.md), run inside sg docker -c after phase 1 (pairs5.sh) has finished: rs-archive-clone pairs, then the native screening, then the pairs of every qualifying task, one task at a time
export PATH=$HOME/.local/bin:$PATH
T=$HOME/tb4local; D=$HOME/precompact-readme/bench/terminalbench4
until [ -f $T/ctl_finished ]; do sleep 60; done
$D/pairs6.sh rs-archive-clone:4800
[ -f $T/screen_finished ] || $D/screen.sh
python3 $D/collect.py $T > $T/runs-screen.json
python3 $D/select_tasks.py $T/runs-screen.json > $T/selected.json
for t in $(python3 -c "import json;print(' '.join(json.load(open('$T/selected.json'))['qualifying']))"); do $D/pairs6.sh $t:2400; done
date -u +%FT%TZ > $T/phase2_finished
