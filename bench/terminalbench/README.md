# original terminal-bench pilot

this is the original terminal-bench (241 tasks, tb cli, 30 minute agent timeout), not terminal-bench 4.0 (66 tasks, harbor, 8 hour timeouts), which is the version the anthropic model cards cite. nothing here carries over to 4.0.

task list for the precompact wallclock pilot. `select.py` draws 5 medium and 5 hard tasks from the 241 public tasks (terminal-bench `original-tasks`, commit d28711d) with a fixed seed (20261207), spreading across categories, no hand picking. easy tasks are excluded because they finish before compaction triggers; tasks whose instruction asks for network access or mention a gpu are excluded (28 and 3 of 241). the chosen list is in `tasks.json`, committed before any run.

n=10 is a pilot. tasks that need a vm image, an emulator (qemu, qcow, iso, vnc, kvm) or another large download are also excluded (9 of 241). this rule was added after the first draw picked `install-windows-xp`, which the user removed; the list was then redrawn with the same seed, so the replacement and the other hard picks are whatever the seed gives on the smaller pool (the category shuffle changes when the pool changes). any infra failure during a run is reported on its own line, not counted as a result.

## what is measured

the goal is wallclock on demonstrative workloads, not accuracy. both arms run claude code with haiku, native compaction against precompact, interleaved per task, one run each first (repeated to three per arm only if the first pass shows an effect). the headline is wallclock per task and in total (total and median over all runs); resolved yes/no is recorded beside it as a sanity column and the resolve rate is reported next to the times, so a speedup that comes with a lower resolve rate is visible. no run is dropped for failing. infra failures (container, network, harness) are reported on their own line and excluded from the wallclock figures.

## pilot result (n=10, one run each, haiku, 50k compaction window in both arms)

agent wallclock in seconds, resolved in brackets (`results.json` has the raw numbers; tb's own agent_timeout is 1800s on these tasks):

```
task                          native            precompact
solve-sudoku                  504   (no)        253   (no)
fibonacci-server              1800  (yes)*      57    (yes)
tree-directory-parser         179   (yes)       399   (yes)
train-bpe-tokenizer           181   (yes)       34    (no)
deterministic-tarball         189   (no)        183   (no)
sparql-university            89    (no)        96    (no)
fix-code-vulnerability        137   (no)        87    (yes)
organization-json-generator   36    (yes)       42    (yes)
stable-parallel-kmeans        1108  (yes)       779   (yes)
train-fasttext                1801  (no)*       1800  (no)*
total                         6023              3730
median                        185               139
resolved                      5/10              5/10
```

`*` hit tb's agent timeout. the native fibonacci-server run timed out but its tests passed. the 38% lower total is dominated by the native fibonacci-server timeout (1800s vs 57s); leaving out the two tasks with timeouts (fibonacci-server, train-fasttext) in both arms, the totals are native 2423 and precompact 1873 (23% lower). the native train-fasttext run was run again alone after the runner died (`train-fasttext-native-rerun`); every other run is from the first pass. no infra failures. n=10, one run each, so this is a pilot: the spread between runs of the same arm is not measured, and whether compaction actually triggered in each run is not recorded.
