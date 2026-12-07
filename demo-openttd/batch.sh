#!/bin/sh
# usage: batch.sh LABEL...   (e.g. n1 p1 n2); runs one session at a time, native for n*, proxy for p*
cd "$(dirname "$0")"
for l in "$@"; do
  a=native; [ "${l%${l#?}}" = p ] && a=proxy
  uv run --with pyte python record.py $a ottd2-$l 60000 5400 67000 > /dev/null 2>&1
done
