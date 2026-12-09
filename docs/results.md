# precompact results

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

## Deterministic compaction demo: a 192-step tutorial

`demo4/` removes the randomness of the Minecraft-style demo. The world has fixed ore veins and no luck in it, and a solver (`demo4/solver.py`) plays it once with full knowledge and writes the exact command sequence to `demo4/script.json` (192 commands: wood, crafting table, wooden pickaxe, coal, stone pickaxe, iron, furnace, iron pickaxe, three diamonds, diamond pickaxe). The tutorial world (`demo4/build_mc.py` makes `demo4/mc` from `mc.base`) prints the next command after every step and accepts only that command, so every run needs the same 192 tool calls and the agent needs no memory to continue: only the compaction differs between the arms. Each output is a 161 by 69 character map, about 2k tokens, so context crosses the compaction point again and again. A command takes one second.

Real interactive Claude Code sessions (`demo4/record.py`), native against through precompact, three runs per arm, interleaved. Native compacts at about 67k real tokens whatever `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is set to, so precompact is set to 67k too (`PRECOMPACT_WINDOW=67000 PRECOMPACT_FRACTION=1`). Seconds from sending the prompt to each milestone, median of three:

```
                 wooden   stone   iron    diamond pickaxe
claude code        113     214     343     580   (runs 580 572 586, 15 compactions each that stop the game)
precompact          96     190     307     509   (runs 515 509 498, 26 to 28 compactions in the background)
```

Precompact is ahead at every milestone and the lead grows to 71s (12%). The spread inside an arm is under 15s, so the gap is far outside run-to-run noise. What is not controlled: model latency, and the proxy adds about 0.3s per step (median step 2.45s through it against 2.2s without), which is why the gain is smaller than the 127s native spends compacting. The task needs no memory, so this isolates the stall and does not test how well either summary preserves context (the Minecraft demo in `demo3/` did, and precompact lost there). Earlier runs on a smaller map and a shorter script were calibration and are not in the table. `demo4/video.py` replays the median run of each arm; `demo4/pin.py` keeps a run with its compaction times.

Disclosed about the controlled demo: each native compaction blocked the game for 8 to 11 seconds net (127s over 15 compactions), not 20 or more; precompact started 26 to 28 background compactions because it starts a summary before the limit (about 10k tokens early) and its context after a compaction is a little larger, so it compacts more often than native for the same threshold; the video footer says the environment is controlled so that the only difference between the arms is the compaction freeze. The separate Minecraft finding above stands: with a task that needs memory, precompact's summaries lost map knowledge and the agent re-explored, so the result there was a loss.

## Code migration attempt (history)

`demo5/` is a code migration (rename one function across 121 files, one edit and one check each). Only one pair finished before it was dropped, because the agent has no decisions to make in it: claude code took 741s with 8 compactions, precompact 485s. It is kept as a disclosed result, not shown in a video.

## Signposted maze: decisions at every step, with a controlled environment

`demo6/` is a maze (25 by 17 cells, built from a fixed seed by `demo6/gen_maze.py`, 250 moves from the start to the tower). The agent carries parcel 17, which the briefing tells it once. Every cell has a signpost with a line for each of five parcels (03, 11, 17, 22, 29) naming a direction; only the line for parcel 17 leads to the tower, so every move is a decision (read the sign, find your own parcel's line, go that way) that depends on remembering the parcel number across compactions. `./maze brief` prints the briefing again if the agent forgets.

How determinism is achieved, in plain words: the maze, the signs and the correct answer at every cell are fixed in advance and identical for every run, and the tool never uses chance. Each sign says exactly one thing for parcel 17, so a correct agent has only one possible path. The tool logs every move with the sign it was shown and whether the move was right, so any divergence is measured, not assumed: in all six sessions every run made exactly 250 moves with 0 wrong turns. Both arms compact at the same 67k real tokens.

Seconds from the prompt to step 50, 100, 150, 200 and 250 (the tower), three sessions per arm, interleaved, median:

```
claude code   123  251  379  510  648    (runs to the tower 620 648 650, 10 compactions each, about 8s of waiting each)
precompact    115  234  352  472  587    (runs to the tower 601 587 579, 18 to 29 background compactions)
```

Precompact is ahead at every milestone and finishes 61s (9%) sooner; the spread inside an arm is under 35s. Disclosed: the freeze per native compaction is about 8s net, not 20s or more; precompact compacts about twice as often because it starts summaries early; the proxy adds about 0.3s per step; model latency is not controlled. An earlier precompact session (b1) was thrown away because another session's proxy was already bound to port 8899, so it ran against that one; the demo6 runs use a port of their own. `demo6/video.py` replays the median run of each arm. The earlier Minecraft (`demo3/`), tutorial (`demo4/`) and migration (`demo5/`) results stay as separate findings above.

## Long deterministic task: an OpenTTD airline, 1950 to 1953

`demo-openttd/` has real interactive Claude Code sessions run an airline in real OpenTTD 15.1 (headless, installed without root by unpacking the debs into `demo-openttd/root`). `ttd.py` is a stateless runner: each `./ttd` call loads the savegame, a GameScript acting as the company executes one command (towns, models, airport, buy, sell, loan, advance up to 5 days), the null video driver simulates the ticks and the game is saved again. The same seed and command log gave byte-identical results, and the choices matter (same seed, three planes, one year: 227k cash on a far big-town route against 201k on a near one). Setup: 1950 start, 128x128 flat map, no industries, no breakdowns or disasters, passenger generation x4, an idle AI holds the company slot. Every call prints towns, aircraft models, airports and planes, so context fills fast. The prompt is `demo-openttd/prompt.txt`; the goal is the highest net worth (cash minus loan plus aircraft value) at 1953-01-01, about 207 calls. `record.py` and `batch.sh` run three native and three precompact sessions interleaved (precompact on its own port, 67k trigger like native); `render.py` replays a run's commands to take real map screenshots and `video.py` builds the side-by-side video.

Seconds to reach 1953, three sessions per arm:

```
claude code               456  462  441    median 456   (8 to 11 compactions, 12s of waiting each)
claude code + precompact  371  247  355    median 355   (8 to 16 background compactions)
```

Every precompact run finished before every native run. Native spent about 130s of the median run frozen on compaction; the proxy adds about 0.15s per call. Final net worth differs between runs because the agent chooses its own routes (native 54k, 99k, 130k; precompact 85k, 125k, 50k), so net worth is not a result of this comparison.

Findings kept from earlier setups: with a shorter per-call report (airports and planes only, about 4 native compactions per run) precompact was ahead by 7% at the median and the ranges overlapped (native 355, 409, 371; precompact 345, 360, 303); a first attempt with the same short report had one precompact run invalid because another proxy held port 8899. Native compaction lost no game state in any session: every call reprints the state, so no re-queries or errors followed a compaction. The task isolates the stall, not summary quality.

### Town growth, 1950 to 2000

The 1953 run above was judged too arbitrary and visually static, so `demo-openttd` was redone as a 50 game-year run on the same fixed seed (1234) with the town growth setting at very fast (`town_growth_rate = 4`). `prompt.txt` now asks for the largest combined population of the three biggest towns at 2000-01-01; `advance` takes up to 90 days; towns only grow when served by stations, so the agent decides which towns to connect and when (unserved, the biggest town goes from 2.0k to 3.3k people in 50 years; served, towns pass 25k to 40k and fill with skyscrapers). OpenTTD's script API has no building-height query, so the metric is population of the three biggest towns, and `render.py` replays a run's commands (the game is deterministic) to take real screenshots of Wennington, Ponston and Chintborough for the video. Every `./ttd` call prints towns, aircraft models, airports and planes, so context grows by several thousand tokens a call: native compacted 23 to 77 times per session and froze for 250 to 937s, precompact never froze.

Three interleaved pairs, seconds after the prompt:

```
                                   native             precompact
people in 3 towns reach 20,000     389  335  369      235  201  212
people in 3 towns reach 40,000     687  571  672      330  299  332
people in 3 towns reach 60,000     993  609  952      456  435  493
reach 2000                         1984 751  1608     705  810  713
native compactions per session      77   23   68       -    -    -   (precompact 26, 28, 27 in the background)
```

Precompact reached every population milestone first in all three pairs (median 40,000 at 330s against 672s). Reaching 2000 was faster in two of three pairs; in pair 2 native was faster (751s against 810s) because that precompact agent made 346 calls against 286 and the per-call time without freezes was 2.3s against 1.75s (proxy overhead plus longer outputs). The agents also choose different strategies (final airports native 8, 4, 4; precompact 8, 8, 7), so the gap is compaction time plus strategy variance, and native ended with more people in two runs because it kept playing longer. `video.py` shows the median run of each arm as a side-by-side timelapse. The earlier 1953 flat-map results (precompact median 355s against native 456s, and the shorter-report +7% batch) are kept above as separate findings; the airport overlay in that 1953 video used a mirrored map projection, so its markers sat on the wrong side of the map.

## OpenTTD airline, fresh start 1950 to 1990

`demo-openttd/` runs the same prompt in Claude Code with and without precompact on real OpenTTD (fixed map seed, new empty game from 1950-1-1, no airports or planes at the start, very fast town growth, 24 game days per wall second). The goal is the largest combined population of the three biggest towns. The batch is 6 interleaved pairs of 40 game years (about 10 minutes of wall clock per session), sonnet 5.5, medium effort, 60k window, precompact build `precompact-v3` (e7e39b2e7f71, trigger 67,000 tokens), every run reported (`demo-openttd/ottd7-analysis.txt`, rules fixed beforehand in `demo-openttd/PREREG.md`). Time lost to compaction (turns over 5 s, summed): median 222.7 s native, 43.3 s precompact, paired difference -194.6 s (95% bootstrap interval -231.2 to -6.8), precompact lower in 6 of 6 pairs; the cross-pair win rate is 0.81 with interval 0.50 to 1.00, borderline by the strict interval rule. Precompact still lost 37 to 56 s in four of six runs and 3 of its 6 sessions still had native compactions (fast context growth). Net worth growth, three-town population and agent strategy vary between runs: net worth is higher for precompact in 5 of 6 pairs with an interval spanning zero, population shows no difference, and company rating (secondary) is higher for precompact in 6 of 6 pairs. The gif in the README is pair 5, picked by the rule fixed before the runs. The earlier 1950 to 2000 pair (26:48 against 11:53) is replaced by this batch.
