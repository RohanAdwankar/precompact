# scheduling end state (09 dec 2026)

build: git tag `precompact-v6`, binary sha256 `7524f87e4e66d65fef5c703c1e92e49eda453d127ed36cb875041b30e99d09bd` (RohanAdwankar/precompact, private). summary model claude-haiku-4-5 with thinking off, hardened summary call (5 attempts, backoff, never applies an empty, truncated or non-message reply), system messages dropped from the summary input, start floor 0.1, margin 0, per-session adaptation on.

## 1. the start-point curve and the default

files: `latency/results/start-sweep/results.md` and `curve.png` (limit L = 67000 estimated tokens, shrunken and stated; fake upstream; 5 session kinds, summary delay 10 s and 30 s, 2 reps, 10 start rules).
- the curve is flat where it matters. a summary can land before L only if 2 x growth rate x summary delay plus the post-swap floor (about 8k) fits in L. in the cells where it can (slow 10 s, mid 10 s, real 10 s and 30 s; 8 runs per rule), every predictive rule with floor 0.5 had 0 late runs, floor 0.1 had 0 late for margins 0.5, 1, 2 and 1 late at margin 0; fixed fractions were late from 0.6 up (1, 3, 4, 8, 8 of 8 runs at 0.6, 0.7, 0.8, 0.9, 0.95; 0 at 0.5). in the other cells (fast, tool-heavy, mid and slow at 30 s) every rule is late in nearly every run, because growth during the summary alone exceeds the limit. no rule reaches 0 late over the whole sweep.
- cost side: summaries started per 8 feasible runs: 38 (floor 0.5, margin 0), 47 (floor 0.1, margin 0), 55, 63, 79 (floor 0.1, margins 0.5, 1, 2); summary dollars per run about $0.19 to $0.24, not needed summaries 6 to 23 of those.
- default chosen by the pre-registered rule on the terminal-bench calibration set (six hard-set native sessions replayed with their recorded growth, time x0.1, adaptation off): margin 0, because every margin gave 0 late runs there (flat curve) and cost rose with margin (20 to 26 summaries, $0.071 to $0.085 per run). the first sweep showed floor 0.5 blocked starts for fast sessions, so the floor was lowered to 0.1 as a post hoc change. the later floor-0.1 sweep shows that change did not reduce late runs in any cell and added summaries (47 against 38 in the feasible cells). floor 0.5 with margin 0 looks at least as good on this data. v6 keeps 0.1 because pass 4 was run on it; nothing was changed to force a result.

## 2. adaptation traces on held-out workloads (default unchanged, time x0.1, adaptation off against on)

files: `latency/results/start-sweep/results.md`, raw runs next to it, growth traces in `traces/`.
- OpenTTD (3 proxy-arm logs): 0 late events at summary delay 10 s and 30 s, adaptation off and on. adaptation narrowed the margin from 0 on slack ('slack:0.0' traces) and changed nothing else; dollars were the same within noise.
- Minecraft (3 native sessions): 0 late events; two of three never reach the limit, so no summary starts.
- condition E sessions (sonnet and opus, about 2.4k tokens per second): late in every run: 1 event of 1.006 to 1.009 L at 10 s, 1 to 2 events up to 2.32 L at 30 s, adaptation off and on alike. the margin trace shows widening after the first late event ('late:0.5', then 'late:1.0' once) but no later cycle was late either way, so adaptation did not change a late count; the first cycle is always before any feedback.
- so adaptation does what it is built to do on the margin but has no measurable effect on late counts in these held-out replays.

## 3. summary failures and cost of failed and retried calls

- fault injection (tests/faults.py, interchangeable examples of 429, 529, 500, 502, malformed json, empty, thinking-only, truncated, non-message, one-line reply, dropped connection, timeout, 400, 401): invariant holds: no bad summary is applied, retries are bounded at 5 attempts, a rejected request is tried once, a failed summary widens the margin within bounds.
- real traffic: pass 4 had 20 summary attempts in 6 precompact runs, 0 retried, 0 failed after a request was made (the 'nothing to compact' entries are skips before any request). cost of failed and retried calls in pass 4: 0. the 100-plus-call replay of real sessions on the final build, the condition E rerun on v6 and the prompt quiz (native prompt against ours, token cap) are not finished (the quiz calls are rate limited on this subscription); until the replay is done the bound on the true failure rate is only what 20 clean attempts support (at 95% confidence, below about 15%).

## 4. terminal-bench pass 4 (10 minutes, shrunken windows)

files: `terminalbench4/results-pass4/` (README, results.md, proxy.md, charts). native window 20000, proxy limit 26000, each run capped at 10 minutes; not comparable to passes 1 to 3. at this cap most tasks score 0 on both arms, so it cannot show equal pass rate. result: the proxy arm had 0 native compactions in all 6 runs (native Claude Code compacted 0 to 2 times per run), applied 2 to 5 summaries per run, and its wall-clock was 41 s shorter on average (interval -106 to +13 s, 6 pairs, three capped at 602 s both sides). coq-block-bound repeat 1: native solved (1.0, 548 s), precompact did not (0.0 at the cap). batched-eval-parity has no reward in any run because harbor could not build the verifier sidecar image (docker CLI `unknown flag: --file`); the agent-phase numbers are valid. the shrunken limit (26k) is below Claude Code's own fixed prompt (about 29k), so the first request is above the limit in every run by construction.

## earlier multi-hour runs

pass 3 and pass 2 (8 h task limits) are dropped; their two unfinished runs were killed and are listed as stopped in `terminalbench4/README.md`.
