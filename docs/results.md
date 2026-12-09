# precompact results

A local proxy that compacts Claude Code's context in the background, so a session never stops to summarize.

Claude Code resends its full history on every API call. precompact watches the history grow, predicts when it will reach the limit (current size plus recent growth rate times the time a summary takes), and starts summarizing the old prefix while the session keeps working. When the summary is ready, every later request has that prefix replaced by the summary and keeps the recent turns verbatim. If the history changes underneath it (a rewind, say), the summary is dropped.

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

Settings, all environment variables: `PRECOMPACT_WINDOW` (context window in tokens, default 200000), `PRECOMPACT_FRACTION` (share of the window to stay under, default 0.8), `PRECOMPACT_LISTEN`, `PRECOMPACT_UPSTREAM`. Context size is estimated as bytes divided by four, then scaled by the ratio of real to estimated input tokens seen in the last response. `PRECOMPACT_LOG` (file for diagnostics, default `~/.local/state/precompact/proxy.log`; the proxy prints nothing to the terminal).

Test: `uv run python tests/behavior.py` after building.

## Long deterministic task: an OpenTTD airline, 1950 to 1953

`demo/` has real interactive Claude Code sessions run an airline in real OpenTTD 15.1 (headless, installed without root by unpacking the debs into `demo/root`). `ttd.py` is a stateless runner: each `./ttd` call loads the savegame, a GameScript acting as the company executes one command (towns, models, airport, buy, sell, loan, advance up to 5 days), the null video driver simulates the ticks and the game is saved again. The same seed and command log gave byte-identical results, and the choices matter (same seed, three planes, one year: 227k cash on a far big-town route against 201k on a near one). Setup: 1950 start, 128x128 flat map, no industries, no breakdowns or disasters, passenger generation x4, an idle AI holds the company slot. Every call prints towns, aircraft models, airports and planes, so context fills fast. The prompt is `demo/prompt.txt`; the goal is the highest net worth (cash minus loan plus aircraft value) at 1953-01-01, about 207 calls. `record.py` and `batch.sh` run three native and three precompact sessions interleaved (precompact on its own port, 67k trigger like native); `render.py` replays a run's commands to take real map screenshots and `video.py` builds the side-by-side video.

Seconds to reach 1953, three sessions per arm:

```
claude code               456  462  441    median 456   (8 to 11 compactions, 12s of waiting each)
claude code + precompact  371  247  355    median 355   (8 to 16 background compactions)
```

Every precompact run finished before every native run. Native spent about 130s of the median run frozen on compaction; the proxy adds about 0.15s per call. Final net worth differs between runs because the agent chooses its own routes (native 54k, 99k, 130k; precompact 85k, 125k, 50k), so net worth is not a result of this comparison.

Findings kept from earlier setups: with a shorter per-call report (airports and planes only, about 4 native compactions per run) precompact was ahead by 7% at the median and the ranges overlapped (native 355, 409, 371; precompact 345, 360, 303); a first attempt with the same short report had one precompact run invalid because another proxy held port 8899. Native compaction lost no game state in any session: every call reprints the state, so no re-queries or errors followed a compaction. The task isolates the stall, not summary quality.

### Town growth, 1950 to 2000

The 1953 run above was judged too arbitrary and visually static, so `demo` was redone as a 50 game-year run on the same fixed seed (1234) with the town growth setting at very fast (`town_growth_rate = 4`). `prompt.txt` now asks for the largest combined population of the three biggest towns at 2000-01-01; `advance` takes up to 90 days; towns only grow when served by stations, so the agent decides which towns to connect and when (unserved, the biggest town goes from 2.0k to 3.3k people in 50 years; served, towns pass 25k to 40k and fill with skyscrapers). OpenTTD's script API has no building-height query, so the metric is population of the three biggest towns, and `render.py` replays a run's commands (the game is deterministic) to take real screenshots of Wennington, Ponston and Chintborough for the video. Every `./ttd` call prints towns, aircraft models, airports and planes, so context grows by several thousand tokens a call: native compacted 23 to 77 times per session and froze for 250 to 937s, precompact never froze.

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

`demo/` runs the same prompt in Claude Code with and without precompact on real OpenTTD (fixed map seed, new empty game from 1950-1-1, no airports or planes at the start, very fast town growth, 24 game days per wall second). The goal is the largest combined population of the three biggest towns. The batch is 6 interleaved pairs of 40 game years (about 10 minutes of wall clock per session), sonnet 5.5, medium effort, 60k window, precompact build `precompact-v3` (e7e39b2e7f71, trigger 67,000 tokens), every run reported (`demo/ottd7-analysis.txt`, rules fixed beforehand in `demo/PREREG.md`). Time lost to compaction (turns over 5 s, summed): median 222.7 s native, 43.3 s precompact, paired difference -194.6 s (95% bootstrap interval -231.2 to -6.8), precompact lower in 6 of 6 pairs; the cross-pair win rate is 0.81 with interval 0.50 to 1.00, borderline by the strict interval rule. Precompact still lost 37 to 56 s in four of six runs and 3 of its 6 sessions still had native compactions (fast context growth). Net worth growth, three-town population and agent strategy vary between runs: net worth is higher for precompact in 5 of 6 pairs with an interval spanning zero, population shows no difference, and company rating (secondary) is higher for precompact in 6 of 6 pairs. The gif in the README is pair 5, picked by the rule fixed before the runs. The earlier 1950 to 2000 pair (26:48 against 11:53) is replaced by this batch.
