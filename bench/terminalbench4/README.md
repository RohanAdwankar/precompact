# terminal-bench 4.0 compaction probe

terminal-bench 4.0 (66 tasks, harbor, 8 hour agent timeouts) is the version the anthropic model cards cite. this folder records which tasks are probed for compactions per run and how they were chosen; it is separate from the original terminal-bench pilot in `../terminalbench`, whose numbers do not carry over.

## selection rule

the goal is long runs, so tasks are chosen by evidence of length, not by small reference solutions. rule: among the tasks that fit the run box (single container, no gpu, at most 4 cpus and 8 GB; 45 of the 66 qualify), take the 6 with the largest `expert_time_estimate_hours` in each task's `task.toml`, ties broken by the size of the reference solution. the list is in `tasks.json`, committed before any of these runs.

## settings

claude code through harbor 0.28.0, claude-sonnet-5-5, native compaction only, `CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000` (native compacts at about 66k real tokens), 1,000 turn cap, each task's own agent timeout from task.toml (8 hours, multiplier 1.0), no dollar cap (subscription token). run on mac-box (aarch64 docker host; images without an arm64 build run under emulation, which only affects wallclock).

## history, kept

an earlier probe chose mvcc-lsm-compaction and session-window-debug because they had the smallest reference solutions, which picks the shortest runs. with haiku 4.5 both made 0 compactions (53k and 61k peak context locally; 42k on mac-box for the first). that was the wrong selection rule and is not evidence about the benchmark.
