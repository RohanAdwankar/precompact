# phase 2 of the controlled comparison: more tasks

written and committed before phase 2 starts and while phase 1 (CONTROLLED.md, ontology-kg-querying and coq-block-bound, cap 2400 s, 5 repeats) is still running untouched. phase 2 uses the same build (precompact v6, sha256 `7524f87e4e66d65fef5c703c1e92e49eda453d127ed36cb875041b30e99d09bd`), model (claude-sonnet-5-5), compaction threshold (native `CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000`; proxy arm client window 1,000,000 and `PRECOMPACT_WINDOW=67000`), protocol (5 repeats, native and precompact started together, order of tasks alternating, one pair at a time), metrics, counted rule and acceptance gate as CONTROLLED.md, terminal-bench 4.0 and harbor 0.28.0. 2 tasks of 5 repeats supports no general claim; phase 2 adds tasks.

## 2a: rs-archive-clone

the task with the most native compactions in the pass-1 screening (4, native wall-clock 1826 to 2593 s in later runs, never resolved by native in any pass). phase 1's 2400 s cap excluded it by design. cap for this task: 4800 s (`--agent-timeout-multiplier 0.16667`). 5 repeats per arm.

## 2b: screening more tasks

pool: the 45 of the 66 terminal-bench 4.0 tasks that fit this box (one container, no gpu, at most 4 cpus and 8 GB; `pool.json` lists the 39 not yet screened: the 6 hard-set tasks of pass 1 are already screened, with the screening results above). screening run: one native-only run per task, `CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000`, cap 900 s (15 minutes, `--agent-timeout-multiplier 0.03125`), one at a time, the images each run built removed afterwards because the disk is nearly full. qualifying rule, fixed now: a task qualifies if its native screening run compacted at least 2 times (compact_boundary records) within the 900 s cap. every qualifying task gets the phase 1 protocol with a cap of 2400 s per run and 5 repeats per arm. the report states how many tasks qualified out of how many were screened (the 39 plus the 6 earlier ones, counted separately), and lists every screening result.

limits stated in advance: a task whose first compactions come after 900 s does not qualify by this rule even if a longer run would compact; a screening run that ends on an infrastructure error before the agent starts is rerun once and listed; screening is one run per task, so a task near the threshold can fall on either side by chance.

## order and time

after phase 1 finishes (`phase2.sh`): 2a (up to 5 x 80 min worst case), then 2b screening (39 tasks, up to 15 minutes each, most shorter), then the qualifying tasks one at a time. this is days of wall clock in the worst case; results are reported per task as they finish, and anything the box cannot finish is listed as not run.
