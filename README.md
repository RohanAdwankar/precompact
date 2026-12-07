# precompact

![native claude code against claude code with precompact on the same openttd task](assets/demo.gif)

a local proxy that compacts claude code's context in the background, so a session never stops to summarize. it predicts when the history will hit the limit and starts summarizing the old prefix while the session keeps working, then swaps the summary in on a later request.

## demo

two claude code sessions play the same openttd game (same seed, same tools, same prompt, 1950 to 2000), one with native compaction and one behind precompact. both terminals are shown, a bubble marks each compaction, and the chart plots the people living in the three biggest towns over time. both sessions start together on one real clock: when precompact reaches 2000 with 70,187 people, native is at 1972 with 43,694.

setup: openttd 15.1 headless, town growth very fast, the agent picks which towns to connect and when. native compacted 68 times in this run and paused on each, precompact compacted 27 times in the background. details in [docs/results.md](docs/results.md).

what it shows: removing the compaction freeze lets the same agent get through the same game faster. what it does not show: n=3 per arm, and the video replays the median run of each arm (native 1608s, precompact 713s after the prompt). the agents choose their own strategies, so a gap in people also includes strategy variance, and native ended with more people (82,759 at 2000) because it kept playing longer. in one of the three pairs native finished first (751s vs 810s). people in the towns is not a quality metric of compaction, only a clock to watch.

## getting started

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

results and settings are in [docs/results.md](docs/results.md). the terminal-bench wallclock pilot is in [bench/terminalbench](bench/terminalbench/README.md).
