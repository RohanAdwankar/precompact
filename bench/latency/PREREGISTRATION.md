# precompact latency, controlled replay: pre-registration

written and committed before any run of `run.py`. the metric, the runs and the analysis below are fixed; they are not changed after seeing results, and every run is reported.

## question

does precompact (the proxy that summarizes in the background) keep per-turn latency lower than claude code's native compaction when both go through the same long session, and does it ever hold a request while it compacts?

## setup

the game is removed. one fixed 60-turn scripted session: each turn asks claude code to `cat` one of 60 deterministic text blocks (about 3k tokens each, a fixed random seed, last line `ANSWER: <number>`) and to reply with the number. the context grows about 3 to 4k tokens per turn, so the session crosses the native compaction threshold (about 66k real tokens) several times. same model (claude-haiku-4-5), same prompts, same blocks, same effort (default), fresh empty `CLAUDE_CONFIG_DIR` (no user memory), fresh working directory per run, token from the same account.

arms: native (`CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000`, direct to the api, compacts at about 66k) and precompact (`ANTHROPIC_BASE_URL` to a fresh local proxy per run, `PRECOMPACT_WINDOW=67000`, `PRECOMPACT_FRACTION=1`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000`, `PRECOMPACT_METRICS=1`). `ENABLE_TOOL_SEARCH=true` in both. 5 runs per arm, run one at a time, interleaved (native, precompact, then precompact, native, and so on).

## measurements per turn

client side, one clock (unix time): time from sending the turn's user message to the first stream event (`ttfb`), to the first content token (`ttft`) and to the final result event (`total`). system events with their time (native `compact_boundary`). proxy side (precompact arm): per request the messages in and sent, estimated tokens, whether a summary was applied, `held_ms` (time the proxy held the request before forwarding), time to upstream headers and first body chunk; every summary start and end; every dropped summary with the first mismatching message index.

## primary metrics (per run, then compared across arms)

- M1 session time: sum of the 60 turn totals.
- M2 tail latency: the 95th percentile and the maximum of the 60 turn totals.
- M3 compaction-turn excess: for each turn that contains a compaction event (native: a `compact_boundary` inside the turn; precompact: a summary swap landing or a summary dropped inside the turn, from the proxy log), its total minus the run's median total over turns without a compaction event within one turn; summed over the run.
- M4 hold time: the maximum `held_ms` over all requests (precompact arm only). a request is "held" if `held_ms` exceeds 100 ms.

## secondary metrics

median turn total and median ttft; number of compactions per run; for precompact, estimated tokens per request (percentiles), the share of requests with no summary applied after the first summary, and the number of dropped summaries; answers correct out of 60 (sanity only).

## analysis

cluster bootstrap over runs (10,000 resamples, runs resampled within each arm), 95% percentile interval for the difference precompact minus native on M1, M2 (p95) and M3, and for the per-turn pooled median. every run is listed. no run is removed for being slow; a run is rerun only if it died from infrastructure (the claude process or the proxy crashed, or the api returned an error before turn 20), and the failed attempt is listed. the verdict "precompact keeps latency low universally: yes or no" is yes only if every precompact run has M2 max and M3 not above the native median and the intervals for the differences exclude zero in the favourable direction; otherwise no, with the cause taken from the proxy metrics. with 5 runs per arm an interval that includes zero is reported as undecided, not as no difference.

## addendum, before the analysis was run (08 dec, after 8 of 10 runs)

the headline is end-to-end session time (M1, the wall-clock to finish the same 60-turn task) and task correctness (answers correct out of 60), for native against precompact, paired by run index and interleaved, with the bootstrap interval. M2 (tail latency), M3 (compaction-turn excess, the time lost around compaction) and M4 (hold time) are diagnostics that explain a wall-clock difference; they are reported but are not the claim. no metric definition, run or analysis step above changed; only the roles changed, before any analysis of the full series.

## condition B, fixed before it is run (08 dec)

the 10-run series above (condition A) grew the context about 3k tokens per turn, about 0.9k tokens per second. in the OpenTTD proxy runs the median request grew the context by 3.4k and 5.0k tokens (two of three runs) at about 1.6 s per request, 2.1k to 3.2k tokens per second, and claude code's own compaction still fired in the proxy arm (12, 7 and 13 times). condition A therefore does not test the race between precompact's background summary and claude code's own 67k trigger. condition B is the same session, model, arms, interleaving, measurements, metrics, analysis and rules as above, except that each turn's block is 20,000 random hex characters (`BLOCK_HEX=20000`, measured at about 7.3k tokens of context growth per turn, about 2.2k tokens per second) and the session has 40 turns. 5 runs per arm. additional diagnostic for condition B: the number of native `compact_boundary` events in the precompact arm (does claude code's own compaction fire anyway, and how often). headline and diagnostics are as in the addendum above.

## load contamination rule (added 08 dec, before analysing conditions B and the diagnostic)

other jobs share this machine (4 cores). from this point `run.py` samples the 1-minute load average and available memory every 5 s during each run and stores it in `run.json`. a run is load-contaminated if the load average exceeds 4 at any sample. a contaminated run is kept in the table, flagged, excluded from the interval, and rerun (same arm, same run index) once the machine is quiet. runs made before this rule (condition A, the first diagnostic runs) have no load samples; the series script waited for a 1-minute load of at most 3 before starting each run, and none of the OpenTTD runs recorded in demo-openttd/recordings overlap them in time (checked), but that is not a load log and is disclosed as a limit. diagnostic runs d0-native (started 07:40) and d0-proxy (started 07:43:40) overlapped a burst of load from another agent's relaunched OpenTTD jobs until 07:44:30 and are treated as contaminated.

## evaluation of the fixed proxy (08 dec), fixed before it is run

two defects were found in the original proxy (binary `precompact-v0`, commit ac57192: the original code plus the optional metrics): (1) the summary started too late for fast-growing sessions and one empty summary response could push the context far past the limit, so claude code's own compaction could still fire in the proxy arm; (2) per-turn time was about 0.8 s higher in the proxy arm. causes found: (1) the start rule used a lagging average and no delay margin, and empty summary responses were discarded; (2) at equal context size the proxy hop costs about 0.1 s per turn (cache-hit requests, measured), but the proxy arm also sat at 42k to 60k tokens per request after each swap against 25k to 30k for native after its compaction, because the swap kept two exchanges plus everything that arrived during the summary; per-turn time rises about 0.1 s per 10k tokens (diagnostic replay, buckets of context size). fixes (precompact repo, separate commits): 5f24ab7 thinking disabled and one retry for the summary call, c12b595 start from the observed growth rate, summary time and request interval, a0ac247 keep only the last tool exchange verbatim. the fixed build is `precompact-v2`.

predictions, stated before the runs: with v2, (a) under condition B the median turn is within 0.3 s of native's, (b) claude code's own compaction fires 0 times in the proxy arm under conditions A, B and C, (c) end-to-end session time is not slower than native's.

runs, all through `run.py`, each run load-checked and rerun if contaminated, interleaved, 5 per arm unless noted:
- A2: condition A (60 turns, text blocks), native against proxy v2.
- B1: condition B (40 turns, 20k-hex blocks), native against proxy v0 (the original); B2: the same against proxy v2.
- C: condition B's session with a stress setup that puts the client's own trigger close to the proxy limit: the proxy arm runs with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000` (client trigger about 66k) and `PRECOMPACT_WINDOW=45000` (proxy limit 45k); proxy v0 against proxy v2, 5 runs each, interleaved; the measure is the number of native compactions in each run (headline for C) and session time.
headline and diagnostics are as in the addendum above: end-to-end session time and correctness first, native compactions in the proxy arm and blocked time as diagnostics.
