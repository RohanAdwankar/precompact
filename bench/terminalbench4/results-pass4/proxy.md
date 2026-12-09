| task | rep | arm | agent s | reward | native compactions | summaries applied / started | failures | requests | max request / limit | late events | summary input tokens (est.) | attempts | retried attempts | margin events | exception |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| batched-eval-parity | 1 | native | 224 | None | 1 |  |  |  |  |  |  |  |  |  | RuntimeError |
| batched-eval-parity | 1 | pc | 145 | None | 0 | 2 / 3 | 1 x nothing to compact | 12 | 1.96 | 1 | 109694 | 2 | 0 | late:0.50 | RuntimeError |
| batched-eval-parity | 2 | native | 198 | None | 0 |  |  |  |  |  |  |  |  |  | RuntimeError |
| batched-eval-parity | 2 | pc | 164 | None | 0 | 2 / 3 | 1 x nothing to compact | 13 | 1.71 | 1 | 101749 | 2 | 0 | late:0.50 | RuntimeError |
| coq-block-bound | 1 | native | 548 | 1.0 | 1 |  |  |  |  |  |  |  |  |  |  |
| coq-block-bound | 1 | pc | 602 | 0.0 | 0 | 5 / 5 | 2 x nothing to compact | 10 | 2.09 | 1 | 139309 | 5 | 0 | late:0.50 slack:0.25 slack:0.00 slack:0.00 slack:0.00 | AgentTimeoutError |
| coq-block-bound | 2 | native | 602 | 0.0 | 1 |  |  |  |  |  |  |  |  |  | AgentTimeoutError |
| coq-block-bound | 2 | pc | 602 | 0.0 | 0 | 5 / 6 | 2 x nothing to compact | 15 | 1.73 | 3 | 182071 | 5 | 0 | late:0.50 slack:0.25 late:0.75 slack:0.50 late:1.00 | AgentTimeoutError |
| ontology-kg-querying | 1 | native | 174 | 0.0 | 1 |  |  |  |  |  |  |  |  |  |  |
| ontology-kg-querying | 1 | pc | 168 | 0.0 | 0 | 4 / 5 | 1 x nothing to compact | 26 | 2.10 | 1 | 177242 | 4 | 0 | late:0.50 |  |
| ontology-kg-querying | 2 | native | 299 | 0.0 | 2 |  |  |  |  |  |  |  |  |  |  |
| ontology-kg-querying | 2 | pc | 117 | 0.0 | 0 | 2 / 3 | 1 x nothing to compact | 14 | 2.52 | 1 | 136016 | 2 | 0 | late:0.50 |  |
