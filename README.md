# precompact

![native claude code against claude code with precompact on the same openttd task](assets/demo.gif)

a local proxy that compacts claude code's context in the background, so a session never stops to summarize. it predicts when the history will hit the limit and starts summarizing the old prefix while the session keeps working, then swaps the summary in on a later request.

## demo

two claude code sessions (sonnet 5.5, medium effort, 60k window) play the same openttd game from a new, empty start: same map seed, same money and loan, 1950-1-1, no airports or planes, same prompt. one runs native compaction, the other runs behind precompact (trigger 67,000 tokens, build e7e39b2e7f71, `precompact-v3`). game time passes by itself at 24 days per second in both runs, so a session lasts 40 game years (1950 to 1990), about 10 minutes of wall clock. the agent picks which towns to connect and when.

how to read the gif:
- both are real sessions from a new game, and the town views are real openttd screenshots of the biggest town.
- the terminal panes are the recorded screens replayed unedited at one constant speed for the whole video and every pane: 28.2x (10:21 of wall clock in 22 s). nothing is cut, collapsed or sped up selectively. after the race the gif zooms out for 7 s to openttd's own whole-map screenshot of the two final saves and holds for 1 s.
- the date and elapsed time at the top center are one shared clock. the date shown is the native run's game date; the precompact map's date differs by a few days at the same real time.
- the chart is net worth over time for each arm. the net worth, rating and people figures under the town views are the values the game logged, drawn as text; the callout that appears at each arm's first compaction is a magnified copy of the real terminal pixels.
- the shown pair is pair 5 of 6, chosen by a rule fixed before the runs (among the pairs where precompact lost less time and ended with more net worth, the one with the median net-worth gap). all 12 runs are in the report (`demo-openttd/ottd7-analysis.txt`).

in this pair native claude code compacted 15 times and was frozen for 168 s in total, 203 s counting every turn over 5 s, with a longest turn of 17.9 s. the precompact session compacted 22 times in the background, had no native compaction, lost 0 s to turns over 5 s and had a longest turn of 4.9 s. at 1990-1-1 native had a net worth of -18,487, a company rating of 235 and 75,449 people in the three towns; precompact had 933,302, 550 and 77,388 (the gif shows -18,679 and 933,110 on its last frame, a few game days either side of that date).

all 6 pairs (12 sessions, one at a time, order alternating, every run reported, none dropped; per-run numbers in `demo-openttd/ottd7-analysis.txt`):

- time lost to compaction (turns over 5 s, summed): median 222.7 s native, 43.3 s precompact; paired difference -194.6 s (95% bootstrap interval -231.2 to -6.8); precompact lost less in 6 of 6 pairs. the cross-pair win rate is 0.81 with an interval of 0.50 to 1.00, so by the strict interval rule fixed beforehand the claim is borderline.
- precompact still lost time in four of six runs (37 to 56 s), and 3 of its 6 sessions still had native compactions (p3 5, p4 3, p6 2), because fast context growth can bring claude code's own trigger in before the summary lands.
- net worth growth: precompact higher in 5 of 6 pairs, paired difference +731k with an interval of -131k to +10.3M, which spans zero. three-town population: no difference (interval -7.2k to +4.4k). company rating, a secondary outcome fixed beforehand: median 235 native, 546 precompact, higher in 6 of 6 pairs.

what it shows: with the same agent and the same game, precompact removed most of the time lost to compaction. what it does not show: n=6 pairs and one shown pair; the agents choose their own strategies, so net worth, rating and population also carry strategy variance, and none of them is a measure of compaction quality. the earlier checkpoint-start batch (a dense 53,000-person starting city, build `precompact-v3`) is a separate result in `demo-openttd/PREREG.md` and is not mixed in.

## chess, 24 games

![all 24 chess games, native against precompact](assets/chess.gif)

two claude code sessions (sonnet 5.5, low effort) play one bullet game against each other: 1 minute each, no increment, the same prompt and the same `./chess` tool, one native and one behind precompact (build `precompact-v3`, window 20,000 tokens for both arms, so native compacts at about 67,000). colors alternate over 24 games.

precompact won 23 of 24: native lost on time in 17 games, precompact lost on time in none, native lost by checkmate in 6, and native won 1 by checkmate. native's own compactions blocked its clock for 300 s over the 24 games (26 compactions, 12.5 s per game on average); precompact ran 140 background summaries and had one failed summary request (game j6).

what the gif is: it opens with game j5 (the median game by native blocked time): the two terminals are the recorded screens replayed at 10x, and the board and clocks are drawn from the game server's move log. then a grid of all 24 games, drawn from the same move logs at 24x (boards and clocks, not terminals). the two parts run at different speeds. it does not show why a given game was lost or how well either side plays chess (both are the same model, the clock is the difference). per game numbers are in [docs/chess-results.md](docs/chess-results.md).

## terminal-bench, 10 tasks

![agent wallclock per task](assets/terminal-bench.png)

this is the first version of terminal-bench (the 241-task set, run with the tb cli), not terminal-bench 4.0 (the version the model cards cite), and we ran 10 of its tasks (a seeded draw of medium and hard ones, 30 minute agent timeout), claude code with haiku, native compaction against precompact, one run per arm per task, run back to back with the order alternating. the number is the agent's wallclock in seconds, resolved is in brackets, and * marks a run that hit the 30 minute agent timeout.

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

what it shows: precompact had the lower wallclock on 6 of the 10 tasks, the same (both timed out) on 1 and the higher on 3. what it does not show: an equal pass rate. both arms resolved 5 of 10 but not the same tasks (precompact lost train-bpe-tokenizer and gained fix-code-vulnerability). also n=1 per arm per task, so the run-to-run spread is unknown; whether compaction fired in each run is not recorded; the native train-fasttext number is a rerun after the runner died (the first native run has no result and is not imputed). details and the task selection are in [bench/terminalbench](bench/terminalbench/README.md).

## terminal-bench 4.0

terminal-bench 4.0 (66 tasks, harbor 0.28.0, claude code, sonnet 5.5) is the version the model cards cite. on its six longest single-container tasks (the hard set) native claude code compacted 1, 0, 2, 4, 3 and 0 times per run, a median of 1.5, so most of these tasks are short for compaction. in the earlier passes the proxy's background summaries often failed (thinking-only replies on sonnet 5.5, then a rejected thinking setting), so those proxy runs are not tests of precompact; every run is listed in [bench/terminalbench4/results](bench/terminalbench4/results/README.md). pass 4 caps each run at 10 minutes and shrinks the windows so compaction fires inside that time (native window 20,000, proxy limit 26,000; not comparable to the other passes): on ontology-kg-querying, coq-block-bound and batched-eval-parity, 2 repeats each, the proxy arm had no native compaction in all 6 runs and applied 2 to 5 summaries per run with no failed request, and its wallclock was 41 s shorter on average than native (interval -106 to +13 s). at a 10 minute cap most tasks score 0 in both arms, so this cannot show an equal pass rate, and coq-block-bound repeat 1 was solved by native only. the scheduling curve, the default start margin and the held-out checks are in [bench/END-STATE.md](bench/END-STATE.md). no run supports a claim of faster at equal pass rate.

## getting started

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

results and settings are in [docs/results.md](docs/results.md).
