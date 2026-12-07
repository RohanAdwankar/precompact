# terminal-bench pilot

task list for the precompact wallclock pilot. `select.py` draws 5 medium and 5 hard tasks from the 241 public tasks (terminal-bench `original-tasks`, commit d28711d) with a fixed seed (20261207), spreading across categories, no hand picking. easy tasks are excluded because they finish before compaction triggers; tasks whose instruction asks for network access or mention a gpu are excluded (28 and 3 of 241). the chosen list is in `tasks.json`, committed before any run.

n=10 is a pilot. tasks that need a vm image, an emulator (qemu, qcow, iso, vnc, kvm) or another large download are also excluded (9 of 241). this rule was added after the first draw picked `install-windows-xp`, which the user removed; the list was then redrawn with the same seed, so the replacement and the other hard picks are whatever the seed gives on the smaller pool (the category shuffle changes when the pool changes). any infra failure during a run is reported on its own line, not counted as a result.

## what is measured

the goal is wallclock on demonstrative workloads, not accuracy. both arms run claude code with haiku, native compaction against precompact, interleaved per task, one run each first (repeated to three per arm only if the first pass shows an effect). the headline is wallclock per task and in total (total and median over all runs); resolved yes/no is recorded beside it as a sanity column and the resolve rate is reported next to the times, so a speedup that comes with a lower resolve rate is visible. no run is dropped for failing. infra failures (container, network, harness) are reported on their own line and excluded from the wallclock figures.
