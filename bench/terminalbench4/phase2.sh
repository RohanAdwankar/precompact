#!/bin/bash
# the third task, after phase 1 (pairs5.sh) has finished; run inside sg docker -c
export PATH=$HOME/.local/bin:$PATH
T=$HOME/tb4local
until [ -f $T/ctl_finished ]; do sleep 60; done
$HOME/precompact-readme/bench/terminalbench4/pairs6.sh rs-archive-clone:4800
date -u +%FT%TZ > $T/phase2_finished
