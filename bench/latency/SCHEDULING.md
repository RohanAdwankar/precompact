# when must precompact start its summary

written 08 dec from the OpenTTD proxy logs (demo-openttd/runs/ottd3-p1..p3) and the claude code transcripts of the same runs; not a pre-registered experiment, a derivation to be tested by condition B.

## what the logs show

- in the proxy arm claude code's own auto compaction still fired (12, 7 and 13 times in p1, p2, p3). its compact_boundary records say trigger auto with preTokens of 166k to 170k (and 250k to 295k when a swap had failed), not 67k. with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000` the effective trigger is the model's 200k context minus a reserve, about 167k. precompact's own limit (67k real tokens) is not what claude code compares against.
- after each swap the context did not drop to the expected 45k. in p1 around t=161 s the request after a swap was 74.9k tokens (38 messages); it then grew about 1.3k tokens per second while the next summary ran (26 to 27 s) to 107.6k, the next swap brought it back to 74.3k, and so on: a steady oscillation between about 74k and 108k, above the proxy's 67k limit.
- at t=222 s in p1 a summary call came back empty ("summary failed", content []). the next summary started at once but took 30 s, the context grew from 118.9k to 164.8k, and the swap landed at 164k, within 3k of claude code's own trigger.

## model

let g be context growth in tokens per second, S the summary duration, d the delay until the next request carries the swap (about one request interval), f0 the context a swap would leave with no growth (system and tools, plus the summary, plus the kept tail; about 36k + 4k + 10k = 50k here), L the ceiling that must not be crossed.

- a summary started at context c lands at c + g(S + d); the swap leaves f0 + g(S + d) in the tail, because everything that arrived while the summary ran is kept verbatim.
- to land before the ceiling: start at c <= L - g(S + d) - margin, where the margin covers the error of g and S (and a failed or empty summary, which adds a whole extra S).
- the cycle is sustainable only if f0 + 2 g (S + d) + margin <= L. precompact's current rule starts at L - rate * S_ema, which puts the landing at L with no margin and then keeps the tail, so it lands at or past L whenever g or S is underestimated.
- numbers: p1 has g about 1.3k tokens/s, S about 26 s, so g(S+d) is about 36k and f0 + 2g(S+d) about 122k. against the proxy's own limit of 67k this cannot be sustained at all; against claude code's 167k trigger it fits with about 45k of margin, which one failed summary (about 40k of extra growth) uses up. in the controlled replay condition A, g was about 0.9k tokens/s and S 2 to 9 s, so g(S+d) is 3k to 10k, the cycle is sustainable below 67k, and the proxy stayed under 78k with no native compaction.

## what this means for the fix

starting earlier by g(S+d) plus a margin addresses the race only while g * S is small; for fast growth and long summaries the lever is a shorter S (a smaller output budget, or summarising only what is new since the last summary) and never losing a summary to an empty response (commit 5f24ab7). the growth-based start threshold is implemented and tested after condition B.
