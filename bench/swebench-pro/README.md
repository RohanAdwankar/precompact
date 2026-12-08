# swe-bench pro compaction check

claude code (haiku 4.5, version 2.1.337) run inside each task's own image on the 10 hard tasks in `tasks.json` (seeded draw, committed before any run), graded by the task's own verifier. `run.py` logs native compactions (`compact_boundary` in the session file), proxy compactions, wallclock, cost and resolved per run. n=1 per task in every probe below.

## premise check, native only, window 50000

native compacted on 8 of 10 tasks, exactly once each (every compaction peaked at 64k to 67k real tokens). total 2617s, 4.96 usd, resolved 5 of 10. the two without a compaction peaked at 63k and 50k. at the default window a haiku run peaked at 76k tokens with no compaction.

## can a workload be made to compact many times?

goal: median of at least 3 compactions per run and at least 7 of 10 tasks with 2 or more. probes on the longest tasks, native only:

- window 30000 instead of 50000 (flipt, ansible): 1 compaction each, peak 65k. the window setting does not move the trigger below about 65k.
- sonnet 5.5 at window 50000 (flipt, ansible): 0 compactions, 17 and 5 turns. the stronger model finishes with less context.
- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` 25 and 20 (flipt, ansible): 0 compactions at peaks of 86k to 99k, so it does not lower the trigger either.
- an extra process suffix (`suffix.txt`: read everything, run the full test suites twice, review the diff; webclients, teleport, flipt, ansible): 1, 1, 1 and 2 compactions.

none reaches the gate. each compaction cycle needs about 26k tokens of growth (a post-compaction context is about 41k, the trigger is about 66k), and haiku and sonnet finish these tasks in 40 to 100 turns, which is one cycle.

## status

no precompact-arm run has been made on this benchmark. the 60-run pass was not launched.
