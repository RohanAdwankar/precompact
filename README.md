# Precompact

![Native Claude Code against Claude Code with Precompact on the same OpenTTD task](assets/demo.gif)

A local proxy that compacts Claude Code's context in the background, so a session never stops to summarize. It predicts when the history will hit the limit and starts summarizing the old prefix while the session keeps working, then swaps the summary in on a later request.

## Demo

Two Claude Code sessions (Sonnet 5.5, medium effort, 60k window) play the same OpenTTD game from a new, empty start: same map seed, same money and loan, 1950-1-1, no airports or planes, same prompt. One runs native compaction, the other runs behind Precompact (trigger 67,000 tokens, build e7e39b2e7f71, `precompact-v3`). Game time passes by itself at 24 days per second in both runs, so a session lasts 40 game years (1950 to 1990), about 10 minutes of wall clock. The agent picks which towns to connect and when.

How to read the gif:
- Both are real sessions from a new game, and the town views are real OpenTTD screenshots of the biggest town.
- The terminal panes are the recorded screens replayed unedited at one constant speed for the whole video and every pane: 28.2x (10:21 of wall clock in 22 s). Nothing is cut, collapsed or sped up selectively. After the race the gif zooms out for 7 s to OpenTTD's own whole-map screenshot of the two final saves and holds for 1 s.
- The date and elapsed time at the top center are one shared clock. The date shown is the native run's game date; the Precompact map's date differs by a few days at the same real time.
- The chart is net worth over time for each arm. The net worth, rating and people figures under the town views are the values the game logged, drawn as text; the callout that appears at each arm's first compaction is a magnified copy of the real terminal pixels.
- The shown pair is pair 5 of 6, chosen by a rule fixed before the runs (among the pairs where Precompact lost less time and ended with more net worth, the one with the median net-worth gap). All 12 runs are in the report (`demo-openttd/ottd7-analysis.txt`).

In this pair native Claude Code compacted 15 times and was frozen for 168 s in total, 203 s counting every turn over 5 s, with a longest turn of 17.9 s. The Precompact session compacted 22 times in the background, had no native compaction, lost 0 s to turns over 5 s and had a longest turn of 4.9 s. At 1990-1-1 native had a net worth of -18,487, a company rating of 235 and 75,449 people in the three towns; Precompact had 933,302, 550 and 77,388 (the gif shows -18,679 and 933,110 on its last frame, a few game days either side of that date).

All 6 pairs (12 sessions, one at a time, order alternating, every run reported, none dropped; per-run numbers in `demo-openttd/ottd7-analysis.txt`):

- Time lost to compaction (turns over 5 s, summed): median 222.7 s native, 43.3 s Precompact; paired difference -194.6 s (95% bootstrap interval -231.2 to -6.8); Precompact lost less in 6 of 6 pairs. The cross-pair win rate is 0.81 with an interval of 0.50 to 1.00, so by the strict interval rule fixed beforehand the claim is borderline.
- Precompact still lost time in four of six runs (37 to 56 s), and 3 of its 6 sessions still had native compactions (p3 5, p4 3, p6 2), because fast context growth can bring Claude Code's own trigger in before the summary lands.
- Net worth growth: Precompact higher in 5 of 6 pairs, paired difference +731k with an interval of -131k to +10.3M, which spans zero. Three-town population: no difference (interval -7.2k to +4.4k). Company rating, a secondary outcome fixed beforehand: median 235 native, 546 Precompact, higher in 6 of 6 pairs.

What it shows: with the same agent and the same game, Precompact removed most of the time lost to compaction. What it does not show: n=6 pairs and one shown pair; the agents choose their own strategies, so net worth, rating and population also carry strategy variance, and none of them is a measure of compaction quality. The earlier checkpoint-start batch (a dense 53,000-person starting city, build `precompact-v3`) is a separate result in `demo-openttd/PREREG.md` and is not mixed in.

## Chess, 24 games

![All 24 chess games, native against Precompact](assets/chess.gif)

Two Claude Code sessions (Sonnet 5.5, low effort) play one bullet game against each other: 1 minute each, no increment, the same prompt and the same `./chess` tool, one native and one behind Precompact (build `precompact-v3`, window 20,000 tokens for both arms, so native compacts at about 67,000). Colors alternate over 24 games.

Precompact won 23 of 24: native lost on time in 17 games, Precompact lost on time in none, native lost by checkmate in 6, and native won 1 by checkmate. Native's own compactions blocked its clock for 300 s over the 24 games (26 compactions, 12.5 s per game on average); Precompact ran 140 background summaries and had one failed summary request (game j6).

What the gif is: it opens with game j5 (the median game by native blocked time): the two terminals are the recorded screens replayed at 10x, and the board and clocks are drawn from the game server's move log. Then a grid of all 24 games, drawn from the same move logs at 24x (boards and clocks, not terminals). The two parts run at different speeds. It does not show why a given game was lost or how well either side plays chess (both are the same model, the clock is the difference). Per game numbers are in [docs/chess-results.md](docs/chess-results.md).

## Getting started

```
git clone https://github.com/rohox/precompact.git
cd precompact
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

Results and settings are in [docs/results.md](docs/results.md).
