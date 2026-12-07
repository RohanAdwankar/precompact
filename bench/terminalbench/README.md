# terminal-bench pilot

task list for the precompact wallclock pilot. `select.py` draws 5 medium and 5 hard tasks from the 241 public tasks (terminal-bench `original-tasks`, commit d28711d) with a fixed seed (20261207), spreading across categories, no hand picking. easy tasks are excluded because they finish before compaction triggers; tasks whose instruction asks for network access or mention a gpu are excluded (28 and 3 of 241). the chosen list is in `tasks.json`, committed before any run.

n=10 is a pilot. one task in the list (`install-windows-xp`) may need a large download that the instruction filter does not catch; it is kept because the list is fixed by the seed, and any infra failure is reported on its own line, not counted as a result.
