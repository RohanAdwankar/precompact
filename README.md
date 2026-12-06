# precompact

A local proxy that compacts Claude Code's context in the background, so a session never stops to summarize.

Claude Code resends its full history on every API call. precompact watches the history grow, predicts when it will reach the limit (current size plus recent growth rate times the time a summary takes), and starts summarizing the old prefix while the session keeps working. When the summary is ready, every later request has that prefix replaced by the summary and keeps the recent turns verbatim. If the history changes underneath it (a rewind, say), the summary is dropped.

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

Settings, all environment variables: `PRECOMPACT_WINDOW` (context window in tokens, default 200000), `PRECOMPACT_FRACTION` (share of the window to stay under, default 0.8), `PRECOMPACT_LISTEN`, `PRECOMPACT_UPSTREAM`. Context size is estimated as bytes divided by four, then scaled by the ratio of real to estimated input tokens seen in the last response.

Test: `uv run python tests/behavior.py` after building.

## Head-to-head against native autocompact

`bench/headtohead.py native|proxy 160000 160000` runs the same 39-turn real `claude -p --resume` session in each arm: turn 0 plants a code, turns 1-36 each send a ~20KB document (about 14k tokens) and ask for its first word, and the last two turns ask for the planted code and a key buried in document 4. Same model, same prompts, same machine, arms run one after the other. Native arm: `CLAUDE_CODE_AUTO_COMPACT_WINDOW=160000`. Proxy arm: the same window for precompact, with `DISABLE_AUTO_COMPACT=1`, because Claude Code decides to compact from its own local history and fired anyway even when the proxy had already shrunk what the API saw.

| | native | precompact |
|---|---|---|
| compactions | 5 | 9 |
| turns that blocked on compaction | 5 (11.3-17.4s) | 0 (max turn 6.3s) |
| total wall time, 39 turns | 187s | 144s |
| recalled planted code and buried key | yes, yes | yes, yes |

Raw per-turn numbers are in `bench/results-native.json` and `bench/results-proxy.json`. Caveats: one run per arm; per-turn times vary by about a second between runs (an earlier native run totalled 178s); window and tool output sizes are chosen so both arms compact repeatedly; the summarizer in the proxy arm is a separate extra API call per compaction, so it spends more tokens than native.

## Real coding task: the phase cube animation

`demo/run.py native|proxy <id> 50000` runs one real `claude -p` session on a long coding task (`demo/task.txt`, `demo/SPEC.md`): read the phase game's source and the three.js post-processing sources, then build a looping 3d animation of its dimension shift on a cube, render frames with `demo/render.py` and fix what looks wrong. Same task, same model, same machine, five runs per arm run interleaved. The context window is scaled down to 50k (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, and the proxy window) so one task crosses it, as a much longer session would cross the real one. The game has no cube effect, so the closest equivalent was built: its colour-grade dimension shift and peek distortion on a cube.

Wall-clock to a finished animation, in seconds (`demo/results/`):

```
native      259  341  207  227  257   median 257  mean 258
precompact  268  131  241  406  175   median 241  mean 244
```

Native froze on compaction for 49 to 100 seconds per run (mean 73s, 2 to 3 compactions at 25 to 54s each); precompact froze for 0 seconds. The finish times overlap heavily: the median gap is 16s and both arms vary by more than that between runs, so five runs do not show a speedup. precompact runs made more tool calls on average (29 vs 22), so the wall-clock saved by not freezing was partly spent on extra work. All ten runs produced a working animation (frames rendered and inspected). `demo/video.py` builds the side-by-side gif from the median run of each arm.

Bugs this real task exposed in the proxy, fixed along the way: agentic sessions have a single user prompt so there was nowhere to cut, the API requires system messages to directly precede an assistant message, and axum's 2MB default body limit rejected requests carrying screenshots.

## Real Claude Code sessions: pelican on a bicycle to a Harley game

`demo2/` records two real interactive Claude Code sessions in a terminal (`demo2/record.py`, Claude Code in a pty, its screen replayed with pyte) on the same task and replays them side by side (`demo2/video.py`). The start is a small multi-file pelican on a bicycle animation (`demo2/start`, made once by `demo2/prompt1.txt`). Both sessions get `demo2/prompt2.txt`: remake everything so the pelican rides a Harley Davidson and it is a full game you can play. The compaction window is set to 40k tokens (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, and `PRECOMPACT_WINDOW` for the proxy) so compaction happens within minutes.

Time from sending the prompt to the last redraw, in seconds, three sessions per arm:

```
claude code             542  182  316   median 316  mean 347   (1 compaction each, about 20 to 25s of waiting)
claude code + precompact  299  419  259   median 299  mean 326   (2 to 3 background compactions of 9 to 24s)
```

The gap between medians is 17s and the spread inside each arm is far larger, so three sessions do not show a speedup. Every session produced a game that starts and plays (pictures in the video, checked by hand).

Two setup details matter. A custom `ANTHROPIC_BASE_URL` turns off Claude Code's deferred tool loading, which put 100k tokens in context from the first call until `ENABLE_TOOL_SEARCH=true` was set; the first two proxy sessions (discarded) ran that way. And Claude Code counts its own history, so the proxy arm is told its window is 1,000,000 tokens (it never compacts or warns) while precompact keeps what the API sees under 40k.

## Long computer-use task: a diamond pickaxe in a Minecraft-like world

`demo3/` has two real interactive Claude Code sessions (`demo3/record.py`) play a text-driven Minecraft-like simulation (`demo3/mc`: wood, crafting, mining, furnace, lava, caves, diamonds) one command per call, with the same prompt (`demo3/prompt.txt`), world and machine. Every command takes one second, like a game client. `demo3/video.py` replays the median session of each arm with the game drawn from the snapshots the world logged, the Claude Code terminal as a small inset, a clock, the steps to a diamond pickaxe and the compactions.

Native Claude Code compacts when its context reaches about 67k real tokens whatever `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is set to (30k and 50k gave the same), so precompact was set to compact at the same 67k (`PRECOMPACT_WINDOW=67000 PRECOMPACT_FRACTION=1`).

Seconds from sending the prompt to holding the diamond pickaxe, three sessions per arm:

```
claude code                                     316  378  507      median 378, 1 to 3 compactions each (about 15 to 25s of waiting each)
precompact, first summary prompt                415  441  788      median 441, 3 to 7 compactions each
precompact, handover-style summary prompt       558  691  not finished after 1500s   4 to 17 compactions each
```

Precompact did not win on this task. Its sessions needed more commands (150 to 560 against 115 to 150) and compacted more often; the likely cause is that its summaries lose map knowledge the agent then re-explores, which three sessions cannot prove. The compaction itself never stopped the game in the precompact sessions, but the freeze it removes (about 15 to 25s a time) is small next to that variance. Sessions where the proxy settings differed (`s*`, `r*`, `m*` and others, with a smaller trigger) were calibration runs and are not in the table; one of them showed precompact compacting at a much lower context than native.
