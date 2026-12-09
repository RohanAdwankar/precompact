# paired native vs precompact, terminal-bench 4.0 hard set

## every run

| job | pass | arm | task | rep | attempt | state | agent s | native compactions | proxy summaries applied / started | proxy summary failures | proxy build | messages | peak ctx | cost usd | reward | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cap-batched-eval-parity-native-r1-a0 | 4 | native | batched-eval-parity | 1 | 0 | finished | 224 | 1 |  |  |  | 21 | 68496 | 0.58 |  | verifier unavailable (harbor docker rejects the task's no-network verifier) |
| cap-batched-eval-parity-pc-r1-a0 | 4 | pc | batched-eval-parity | 1 | 0 | finished | 145 | 0 | 2 / 3 | 1 x nothing to compact | v6 (sha256 7524f87e4e66, proxy limit 26000) | 21 | 50659 | 0.62 |  | verifier unavailable (harbor docker rejects the task's no-network verifier) |
| cap-batched-eval-parity-native-r2-a0 | 4 | native | batched-eval-parity | 2 | 0 | finished | 198 | 0 |  |  |  | 20 | 64771 | 0.42 |  | verifier unavailable (harbor docker rejects the task's no-network verifier) |
| cap-batched-eval-parity-pc-r2-a0 | 4 | pc | batched-eval-parity | 2 | 0 | finished | 164 | 0 | 2 / 3 | 1 x nothing to compact | v6 (sha256 7524f87e4e66, proxy limit 26000) | 25 | 44179 | 0.58 |  | verifier unavailable (harbor docker rejects the task's no-network verifier) |
| cap-ontology-kg-querying-native-r1-a0 | 4 | native | ontology-kg-querying | 1 | 0 | finished | 174 | 1 |  |  |  | 37 | 70114 | 0.72 | 0.0 |  |
| cap-ontology-kg-querying-pc-r1-a0 | 4 | pc | ontology-kg-querying | 1 | 0 | finished | 168 | 0 | 4 / 5 | 1 x nothing to compact | v6 (sha256 7524f87e4e66, proxy limit 26000) | 50 | 54004 | 0.93 | 0.0 |  |
| cap-ontology-kg-querying-native-r2-a0 | 4 | native | ontology-kg-querying | 2 | 0 | finished | 299 | 2 |  |  |  | 58 | 67990 | 1.15 | 0.0 |  |
| cap-ontology-kg-querying-pc-r2-a0 | 4 | pc | ontology-kg-querying | 2 | 0 | finished | 117 | 0 | 2 / 3 | 1 x nothing to compact | v6 (sha256 7524f87e4e66, proxy limit 26000) | 26 | 66599 | 0.73 | 0.0 |  |
| cap-coq-block-bound-native-r1-a0 | 4 | native | coq-block-bound | 1 | 0 | finished | 548 | 1 |  |  |  | 74 | 72238 | 1.23 | 1.0 |  |
| cap-coq-block-bound-pc-r1-a0 | 4 | pc | coq-block-bound | 1 | 0 | finished | 602 | 0 | 5 / 5 | 2 x nothing to compact | v6 (sha256 7524f87e4e66, proxy limit 26000) | 17 | 39256 | 0.82 | 0.0 |  |
| cap-coq-block-bound-native-r2-a0 | 4 | native | coq-block-bound | 2 | 0 | finished | 602 | 1 |  |  |  | 72 | 67592 | 1.30 | 0.0 |  |
| cap-coq-block-bound-pc-r2-a0 | 4 | pc | coq-block-bound | 2 | 0 | finished | 602 | 0 | 5 / 6 | 2 x nothing to compact | v6 (sha256 7524f87e4e66, proxy limit 26000) | 27 | 43799 | 0.94 | 0.0 |  |

## pairs (precompact minus native)

| pass | task | rep | native s | precompact s | difference s | ratio | native reward | precompact reward |
|---|---|---|---|---|---|---|---|---|
| 4 | batched-eval-parity | 1 | 224 | 145 | -78 | 0.65 | None | None |
| 4 | batched-eval-parity | 2 | 198 | 164 | -34 | 0.83 | None | None |
| 4 | ontology-kg-querying | 1 | 174 | 168 | -6 | 0.97 | 0.0 | 0.0 |
| 4 | ontology-kg-querying | 2 | 299 | 117 | -182 | 0.39 | 0.0 | 0.0 |
| 4 | coq-block-bound | 1 | 548 | 602 | +54 | 1.10 | 1.0 | 0.0 |
| 4 | coq-block-bound | 2 | 602 | 602 | -0 | 1.00 | 0.0 | 0.0 |

## summary
- pass 1, all finished task pairs: no pairs yet.
- pass 2 repeats (rs-archive-clone, coq-block-bound; post hoc subset): no pairs yet.
- pass 3 (precompact v4; rs-archive-clone, coq-block-bound; counted only where the proxy applied a summary): no pairs yet.
- pass 4 (10 minute cap, shrunken windows: native 20000, proxy limit 26000; precompact v6): 6 pairs. mean difference -41 s (95% bootstrap interval -106 to +13); geometric-mean ratio 0.78 (0.58 to 0.99); same reward in 5 of 6 pairs; precompact reward higher in 0, lower in 1.
- all pairs: 6 pairs. mean difference -41 s (95% bootstrap interval -105 to +13); geometric-mean ratio 0.78 (0.57 to 0.99); same reward in 5 of 6 pairs; precompact reward higher in 0, lower in 1.
- pairs where the proxy applied at least one summary (the only pairs that test precompact): 6 pairs. mean difference -41 s (95% bootstrap interval -104 to +13); geometric-mean ratio 0.78 (0.58 to 0.99); same reward in 5 of 6 pairs; precompact reward higher in 0, lower in 1.
