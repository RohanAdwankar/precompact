#!/bin/sh
cd "$(dirname "$0")"
for i in 1 2 3; do
  for a in native proxy; do
    uv run --with pyte python record.py $a ottd-$(echo $a | cut -c1)${i} 60000 1800 67000 > /tmp/ottd-$a$i.out 2>&1
  done
done
