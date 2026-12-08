# precompact

![native claude code against claude code with precompact on the same openttd task](assets/demo.gif)

a local proxy that compacts claude code's context in the background, so a session never stops to summarize. it predicts when the history will hit the limit and starts summarizing the old prefix while the session keeps working, then swaps the summary in on a later request.

## demo

two claude code sessions play the same openttd game (same seed, same tools, same prompt, 1950 to 2000), one with native compaction and one behind precompact. both terminals are shown, a bubble marks each compaction, and the chart plots the people living in the three biggest towns over time. both sessions start together on one real clock: when precompact reaches 2000 with 70,187 people, native is at 1972 with 43,694. the video ends on a card with the time each took to reach 2000: 26:48 for claude code and 11:53 for claude code + precompact.

setup: openttd 15.1 headless, town growth very fast, the agent picks which towns to connect and when. native compacted 68 times in this run and paused on each, precompact compacted 27 times in the background. details in [docs/results.md](docs/results.md).

what it shows: removing the compaction freeze lets the same agent get through the same game faster. what it does not show: n=3 per arm, and the video replays the median run of each arm (native 1608s, precompact 713s after the prompt). the agents choose their own strategies, so a gap in people also includes strategy variance, and native ended with more people (82,759 at 2000) because it kept playing longer. in one of the three pairs native finished first (751s vs 810s). people in the towns is not a quality metric of compaction, only a clock to watch.

## original terminal-bench pilot

![agent wallclock per original terminal-bench task, native against precompact](assets/terminal-bench.png)

ten tasks from the original terminal-bench (241 public tasks, tb cli, 30 minute agent timeout; this is not terminal-bench 4.0, the version the model cards cite) (seeded draw, medium and hard), claude code with haiku, native compaction against precompact, one run per arm per task, run back to back with the order alternating. the number is the agent's wallclock in seconds; resolved is in brackets.

- fibonacci-server: native 1800* (yes), precompact 57 (yes)
- train-fasttext: native 1800* (no), precompact 1800* (no)
- stable-parallel-kmeans: native 1108 (yes), precompact 779 (yes)
- solve-sudoku: native 504 (no), precompact 253 (no)
- deterministic-tarball: native 189 (no), precompact 183 (no)
- train-bpe-tokenizer: native 181 (yes), precompact 34 (no)
- tree-directory-parser: native 179 (yes), precompact 399 (yes)
- fix-code-vulnerability: native 137 (no), precompact 87 (yes)
- sparql-university: native 89 (no), precompact 96 (no)
- organization-json-generator: native 36 (yes), precompact 42 (yes)

total 6023s native, 3730s precompact (38% lower), resolved 5 of 10 in both arms. the two timeouts dominate that: fibonacci-server native hit the 1800s agent timeout although its tests passed (precompact took 57s), and train-fasttext timed out in both arms. without those two tasks the totals are 2423s and 1873s (23% lower). precompact was slower on 3 of the 8 remaining tasks (tree-directory-parser, sparql-university, organization-json-generator), and it failed train-bpe-tokenizer where native passed in 181s.

what it shows: on this draw, precompact usually finished sooner. what it does not show: n=1 per arm per task, so the run-to-run spread is unknown; whether compaction fired in each run is not recorded; the native train-fasttext number is a rerun after the runner died (the first native run has no result and is not imputed). details and the task selection are in [bench/terminalbench](bench/terminalbench/README.md).

## getting started

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

results and settings are in [docs/results.md](docs/results.md).
