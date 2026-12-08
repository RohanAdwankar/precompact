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

## result of the v2 evaluation and condition D, fixed before it is run (08 dec)

what the A2, B1, B2 and C runs showed (analysis in results/): native compactions in the proxy arm: 0 in every A2, B1 and B2 run; 1 in nine of ten C runs (v0 and v2 alike; c-v2-0 had 3), so the prediction of zero failed in C. session time: A2 -8.9 s (interval -46 to +23), B2 -158 s (-275 to -46) because native had several runs with 7 to 13 compactions, C v2 minus v0 +12 s (-5 to +37). median turn: A2 +0.6 s (+0.2 to +0.8), B2 -0.0 s (-0.8 to +0.7).

a confound found in conditions A and B (tool-use replay): after claude code's own compaction the model changes how it does the turn. in native runs the context after the compaction grows only 100 to 300 tokens per request (cache creation about 0.1k) against 5.8k before it, so native runs stay near 25 to 30k tokens and compact only 1 to 4 times, while in the proxy arm the retained last exchange keeps showing the full `cat` output, the model keeps doing it, the context keeps growing 5.8k per turn and the proxy swaps 7 to 9 times. median context per request in A2: native 33k, proxy v2 48k. so conditions A and B compare different workloads after the first compaction and say little about per-turn overhead or about the number of compactions. condition C is dominated by the first swap landing too late (summary time 8 to 9 s against 21k of headroom at 2.2k tokens per second, which the model of SCHEDULING.md says cannot be met by any start time).

condition D removes the confound: the block text is pasted into the user message (`USER_BLOCKS=1`), one api request per turn, no tool use, so context growth per turn is fixed by the harness and cannot change after a compaction. D-A: 60 turns of 1800-word text blocks (about 3k tokens per turn). D-B: 40 turns of 20k-hex blocks (about 7k tokens per turn, fast growth). three arms per condition, 5 runs each, interleaved in rotating order: native, proxy v0, proxy v2; same load rule, same metrics, same analysis (headline session time and answers correct, diagnostics the rest). predictions, before the runs: with v2, (a) median turn within 0.3 s of native, (b) 0 native compactions in the proxy arm, (c) session time not slower than native's; for v0 no prediction (it is the baseline).

## condition E: summaries from the small model (09 dec), fixed before it is run

claude-sonnet-5-5 and claude-opus-5-5 sessions made precompact's summary calls fail (sonnet rejects `thinking: disabled`; adaptive thinking spends the whole token budget on a long conversation, opus cannot turn thinking off). the summary now always uses claude-haiku-4-5 with thinking disabled (single constant, build `precompact-v5`); `precompact-v4` is the same code with the summary on the session's model and the thinking type read from the models endpoint.

condition E is condition D-A (60 turns of text blocks pasted into the user message, `USER_BLOCKS=1`, one request per turn) with the claude code session on sonnet-5-5 (`CC_MODEL=claude-sonnet-5-5`) and on opus-5-5. arms per session model: native, proxy v4, proxy v5; 3 runs each, interleaved in rotating order, load rule as above. measures: native compactions in the proxy arm, summaries started / applied / failed from the proxy log (a failed summary is anything but 'nothing to compact'), answers correct out of 60 (recall of the pasted blocks after the swaps is the continuation check), session time and median turn.

predictions for v5, before the runs: (a) 0 native compactions in every proxy run, (b) 0 failed summaries, (c) answers correct not lower than native's or v4's, (d) session time not slower than native's. v4 on sonnet and opus is the comparison for summary quality.

summary quality on a real session: the real rs-archive-clone session (177 messages, from the terminal-bench pass 1 precompact run) is cut at its last user turn before 70k estimated tokens, summarized by claude-haiku-4-5 and by claude-sonnet-5-5 (thinking off, between_tools), 4 summaries each. for each pair a blinded judge (claude-opus-5-5, order randomized) is given the real history and both summaries and asked which one a model starting fresh would continue the work from more correctly, and which concrete facts of the history each omits. the result is a count of preferences and the omitted facts, reported as a judgment, not a measurement.

## amendment to the summary-quality check (09 dec), before its results

the blinded opus judge in the previous paragraph hit the subscription's rate limit (HTTP 429) and produced nothing; it is dropped and `summary_quality.py` deleted. it is replaced by `summary_variants.py`, which scores summaries by a fact quiz: opus writes 15 questions with answers from the full history of the real rs-archive-clone session, a fresh sonnet-5-5 answers them from a summary alone, and opus grades each answer against the truth (score = fraction right). variants, 4 summaries each: haiku-4-5 and sonnet-5-5, handover prompt (the current `SUMMARY_PROMPT`) against a structured nine-section prompt (request, concepts, files, errors and fixes, problem solving, user messages, pending tasks, current work, next step), max_tokens 4096 against 16000. the rule is to pick the haiku variant with the best mean score, ties to the shorter prompt and smaller cap, no per-case tuning. also reported: latency, tokens and list-price cost of the summary call for haiku (no cache reuse) against sonnet-5-5 with a warm prompt cache (three cached calls after one cache-writing call). prices are assumed public list prices, not read from the API.

## second amendment to the summary-quality check (09 dec), before its results

claude code's own compaction prompt (2.1.284, `native_compact_prompt.txt`, verbatim) is added as a variant; it asks for an `<analysis>` scratchpad and a nine-section `<summary>`, and only the `<summary>` block is scored (and would be applied). variants now: haiku with the handover prompt at max_tokens 4096 and 16000, haiku with the structured prompt at 16000, haiku with the native prompt at 20000, and sonnet-5-5 with the handover and the native prompt for reference; 4 summaries each. selection rule unchanged: best mean quiz score among the haiku variants, ties to the shorter prompt and smaller cap. thinking stays disabled on haiku.

## start-point sweep (09 dec), fixed before it is run

the summary start is a curve between two failures. late: the summary is not applied before the context passes the limit L (the point where claude code's own compaction or the window would bite). early: summaries are started that were not needed, or earlier than needed, which costs summary tokens and dollars, adds summarize-the-summary hops and shrinks the verbatim tail. zero late by starting too early does not count.

harness: `startsweep.py`, real time, a fake upstream that answers ordinary requests in 1 s and summary requests (haiku) after a delay S with jitter, a fresh proxy per run, L = 67000 estimated tokens (`PRECOMPACT_WINDOW=67000`, fraction 1), each session driven until 3 L of growth have been added, one request every 1.5 s. sessions: slow (1.5k tokens per turn), mid (3k), fast (7k), tool-heavy (80% of turns 0.5k, 20% 14k, seeded), and a real replayed session (per-turn growth taken from a real claude code session log, capped at 40k). summary delay S: 10 s (about the measured haiku latency on 30k to 70k token prefixes) and 30 s (3 times that). 2 repetitions. start rules: fixed fractions f of L (0.5, 0.6, 0.7, 0.8, 0.9, 0.95: start when the context reaches f L) and the predictive rule (floor 0.5, start when context + growth rate x (measured summary time + 2 request intervals) x (1 + margin) reaches L, margin 0, 0.5, 1, 2; the rate and the summary time are observed by the proxy, only the first summary assumes 60 s).

measures per run: late = any request above L (and the maximum as a fraction of L); summaries started and applied; summaries not needed (the context could not have reached L in the rest of the session without it); mean start point as a fraction of L; summary input tokens, output tokens (1500 per summary assumed) and dollars at haiku-4-5 list prices ($1 and $5 per million, assumed); hops (applied summaries minus one, each summarizes a summary). quality as a function of hops is measured separately on the real rs-archive-clone session with the fact quiz of `summary_variants.py` (1 and 3 hops).

operating point rule, before the sweep: among the predictive rules, the smallest margin (the latest start) whose late rate is 0 over all sessions, both delay regimes and both repetitions, so that the 30 s regime (3 times the typical latency) is the stated safety margin. the rule stays adaptive because only the margin is chosen; rate and summary time are read from the traffic. if no predictive margin has a late rate of 0 the result is reported as such and no 0 percent claim is made. the claim is then: 0 late runs and 0 failed summaries at that operating point, with the rule-of-three bound over the number of runs, and the early-side cost next to it.
