# Terminal-Bench 4.0 hard set: native vs precompact, table as of 2026-12-08 18:05 UTC

`results.md` lists every run (task, arm, pass, reward, agent wall-clock, native compactions, proxy summaries applied / started, summary failure reasons, proxy build, assistant messages, cost) and every pair, with paired bootstrap intervals from `paired.py`. `runs.json` is the raw collector output. `wallclock.png` and `compactions.png` are the figures. Terminal-Bench 4.0, harbor 0.28.0, claude-sonnet-5-5, native window 50000, 8 h task limit, run on mac-box (aarch64, images under emulation, up to five containers sharing the box). Pass 3 (precompact v4) is still running; its rows show as running.

## what the data supports

- The hard set is short for compaction. Native compactions per run in pass 1 were 1, 0, 2, 4, 3, 0 (median 1.5, gate 3). Only rs-archive-clone (4) and coq-block-bound (3) reach the gate. Pass 2 native repeats: 4 and 2.
- Pass 1 and pass 2 proxy arms mostly did not test precompact as intended. Summary calls failed: pass 1 original proxy, 11 of 28 started summaries failed with thinking blocks only and no text (stop_reason max_tokens, adaptive thinking spent the 4096 token budget). Pass 2 (v1) sent `thinking: disabled`, which claude-sonnet-5-5 rejects: `rep-rs-archive-clone-pc-r1` started 29 summaries and applied none.
- Pairs where the proxy applied at least one summary: batched-eval-parity (1 of 4 applied, no reward available), ontology-kg-querying (3 of 6), rs-archive-clone (7 of 16), coq-block-bound (4 of 4). Wall-clock difference, precompact minus native: -100 s, -37 s, +947 s, -105 s. Rewards equal in all four (coq solved by both, the others unsolved by both). Mean +176 s, 95% bootstrap interval -103 to +685 s over 4 pairs. This does not show precompact faster; the interval contains zero and rs-archive-clone was slower.
- Pairs where the proxy applied nothing (data-anonymization 0 started, telecom-entity-resolution 0 started) say nothing about precompact: with no summary the arms ran the same code path. telecom-entity-resolution hit the 8 h limit in both arms.
- Pass 2 rs-archive-clone repeat 1: precompact 33200 s (8 h limit) against native 1826 s, with no summary applied. The cause of the 8 h run is not established. It is a pair where the proxy arm was broken, not evidence about precompact working.
- Not supported: "faster at equal pass rate". The reward gap is zero in every pair, but there are only 4 informative pairs, one task is solved at all, and the arms were not interleaved in pass 1.

## what changed

v4 fixes the summary call (thinking off using the model's own supported value, 16000 tokens). Pass 3 reruns rs-archive-clone and coq-block-bound as pairs, 3 repeats, with v4. The rule is in `../README.md` and fixed before the first run: a precompact run counts only if its proxy applied a summary; every run is listed.

## limits

n is 1 per task in pass 1. Pass 2 and 3 are a post hoc subset chosen after seeing native compaction counts. Pass 1 arms ran at different times (native first), and the first rs-archive-clone precompact attempt died after 3 s (chmod, infrastructure) and was rerun. batched-eval-parity has no reward (harbor docker rejects its no-network verifier). Pass 3 pairs also share the box with the still-running pass-2 coq precompact run.
