# paired native vs precompact, terminal-bench 4.0 hard set

## every run

| job | pass | arm | task | rep | attempt | state | agent s | native compactions | proxy summaries applied / started | proxy summary failures | proxy build | messages | peak ctx | cost usd | reward | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hard-batched-eval-parity-a0 | 1 | native | batched-eval-parity | 0 | 0 | finished | 254 | 1 |  |  |  | 30 | 66632 | 0.60 |  | verifier unavailable (harbor docker rejects the task's no-network verifier) |
| pc-batched-eval-parity-a0 | 1 | pc | batched-eval-parity | 0 | 0 | finished | 153 | 0 | 1 / 4 | 2 x thinking-block-no-text (stop_reason max_tokens) | original proxy (sha256 5301a78f2fe5, no thinking field) | 22 | 54404 | 0.58 |  | verifier unavailable (harbor docker rejects the task's no-network verifier) |
| hard-data-anonymization-a0 | 1 | native | data-anonymization | 0 | 0 | finished | 362 | 0 |  |  |  | 15 | 43686 | 0.30 | 0.0 |  |
| pc-data-anonymization-a0 | 1 | pc | data-anonymization | 0 | 0 | finished | 379 | 0 | 0 / 0 |  | original proxy (sha256 5301a78f2fe5, no thinking field) | 14 | 44855 | 0.31 | 0.0 |  |
| hard-ontology-kg-querying-a0 | 1 | native | ontology-kg-querying | 0 | 0 | finished | 330 | 2 |  |  |  | 61 | 68759 | 1.12 | 0.0 |  |
| pc-ontology-kg-querying-a0 | 1 | pc | ontology-kg-querying | 0 | 0 | finished | 294 | 0 | 3 / 6 | 1 x nothing to compact; 3 x thinking-block-no-text (stop_reason max_tokens) | original proxy (sha256 5301a78f2fe5, no thinking field) | 54 | 75645 | 1.19 | 0.0 |  |
| hard-rs-archive-clone-a0 | 1 | native | rs-archive-clone | 0 | 0 | finished | 2593 | 4 |  |  |  | 230 | 68870 | 2.76 | 0.0 |  |
| pc-rs-archive-clone-a0 | 1 | pc | rs-archive-clone | 0 | 0 | finished | 3 | 0 |  |  | original proxy (sha256 5301a78f2fe5, no thinking field) | 0 | 0 |  | 0.0 | died before the agent started (infrastructure), not counted |
| pc-rs-archive-clone-a1 | 1 | pc | rs-archive-clone | 0 | 1 | finished | 3540 | 0 | 7 / 16 | 9 x thinking-block-no-text (stop_reason max_tokens) | original proxy (sha256 5301a78f2fe5, no thinking field) | 344 | 94913 | 4.50 | 0.0 |  |
| hard-coq-block-bound-a0 | 1 | native | coq-block-bound | 0 | 0 | finished | 1811 | 3 |  |  |  | 113 | 88053 | 2.99 | 1.0 |  |
| pc-coq-block-bound-a0 | 1 | pc | coq-block-bound | 0 | 0 | finished | 1706 | 0 | 4 / 4 | 1 x nothing to compact | original proxy (sha256 5301a78f2fe5, no thinking field) | 95 | 68685 | 2.84 | 1.0 |  |
| hard-telecom-entity-resolution-a0 | 1 | native | telecom-entity-resolution | 0 | 0 | finished | 31810 | 0 |  |  |  | 24 | 38626 | 0.25 | 0.0 |  |
| pc-telecom-entity-resolution-a0 | 1 | pc | telecom-entity-resolution | 0 | 0 | finished | 31810 | 0 | 0 / 0 |  | original proxy (sha256 5301a78f2fe5, no thinking field) | 18 | 36458 | 0.24 | 0.0 |  |
| rep-rs-archive-clone-native-r1-a0 | 2 | native | rs-archive-clone | 1 | 0 | finished | 1826 | 4 |  |  |  | 193 | 75935 | 3.03 | 0.0 |  |
| rep-rs-archive-clone-pc-r1-a0 | 2 | pc | rs-archive-clone | 1 | 0 | finished | 33200 | 0 | 0 / 29 | 1 x precompact: summary failed: error sending request for url (h; 56 x api error: To turn thinking off on this model, send "thinking": {"type": "between | v1 (sha256 00910f5cf75f, thinking disabled) | 85 | 115198 | 1.25 | 0.0 |  |
| rep-coq-block-bound-native-r1-a0 | 2 | native | coq-block-bound | 1 | 0 | finished | 1385 | 2 |  |  |  | 115 | 72010 | 2.23 | 1.0 |  |
| rep-coq-block-bound-pc-r1-a0 | 2 | pc | coq-block-bound | 1 | 0 | running |  |  |  |  | v1 (sha256 00910f5cf75f, thinking disabled) |  |  |  |  |  |
| v4-rs-archive-clone-native-r1-a0 | 3 | native | rs-archive-clone | 1 | 0 | running |  |  |  |  |  |  |  |  |  |  |
| v4-rs-archive-clone-pc-r1-a0 | 3 | pc | rs-archive-clone | 1 | 0 | running |  |  |  |  | v4 (sha256 f729f798b992) |  |  |  |  |  |

## pairs (precompact minus native)

| pass | task | rep | native s | precompact s | difference s | ratio | native reward | precompact reward |
|---|---|---|---|---|---|---|---|---|
| 1 | batched-eval-parity | 0 | 254 | 153 | -100 | 0.60 | None | None |
| 1 | data-anonymization | 0 | 362 | 379 | +17 | 1.05 | 0.0 | 0.0 |
| 1 | ontology-kg-querying | 0 | 330 | 294 | -37 | 0.89 | 0.0 | 0.0 |
| 1 | rs-archive-clone | 0 | 2593 | 3540 | +947 | 1.37 | 0.0 | 0.0 |
| 1 | coq-block-bound | 0 | 1811 | 1706 | -105 | 0.94 | 1.0 | 1.0 |
| 1 | telecom-entity-resolution | 0 | 31810 | 31810 | -0 | 1.00 | 0.0 | 0.0 |
| 2 | rs-archive-clone | 1 | 1826 | 33200 | +31374 | 18.18 | 0.0 | 0.0 |

## summary
- pass 1, all finished task pairs: 6 pairs. mean difference +120 s (95% bootstrap interval -75 to +460); geometric-mean ratio 0.95 (0.77 to 1.14); same reward in 6 of 6 pairs; precompact reward higher in 0, lower in 0.
- pass 2 repeats (rs-archive-clone, coq-block-bound; post hoc subset): 1 pairs. mean difference +31374 s (95% bootstrap interval +31374 to +31374); geometric-mean ratio 18.18 (18.18 to 18.18); same reward in 1 of 1 pairs; precompact reward higher in 0, lower in 0.
- pass 3 (precompact v4; rs-archive-clone, coq-block-bound; counted only where the proxy applied a summary): no pairs yet.
- all pairs: 7 pairs. mean difference +4585 s (95% bootstrap interval -58 to +13569); geometric-mean ratio 1.45 (0.83 to 3.54); same reward in 7 of 7 pairs; precompact reward higher in 0, lower in 0.
- pairs where the proxy applied at least one summary (the only pairs that test precompact): 4 pairs. mean difference +176 s (95% bootstrap interval -103 to +685); geometric-mean ratio 0.91 (0.68 to 1.23); same reward in 4 of 4 pairs; precompact reward higher in 0, lower in 0.
