| run | arm | turns | session s | median s | p95 s | max s | median ttft s | compaction events | excess s | max held ms | dropped summaries | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| r0 | native | 60 | 193 | 2.64 | 3.9 | 15.0 | 1.26 | 2 | 24 | None | 0 | 60/60 |
| r0 | proxy | 60 | 208 | 3.40 | 4.2 | 4.4 | 1.05 | 11 | 3 | 5.1 | 0 | 60/60 |
| r1 | native | 60 | 162 | 2.32 | 3.3 | 17.7 | 1.13 | 1 | 15 | None | 0 | 60/60 |
| r1 | proxy | 60 | 202 | 3.30 | 4.1 | 5.1 | 1.08 | 13 | 5 | 23.3 | 0 | 60/60 |
| r2 | native | 60 | 344 | 3.27 | 20.9 | 28.9 | 1.44 | 8 | 147 | None | 0 | 60/60 |
| r2 | proxy | 60 | 197 | 3.18 | 4.0 | 4.2 | 1.07 | 14 | 6 | 8.9 | 0 | 60/60 |
| r3 | native | 60 | 181 | 2.14 | 3.7 | 20.2 | 0.98 | 2 | 35 | None | 0 | 60/60 |
| r3 | proxy | 60 | 209 | 3.34 | 4.3 | 4.8 | 1.10 | 14 | 7 | 41.5 | 0 | 60/60 |
| r4 | native | 60 | 160 | 2.28 | 4.5 | 14.4 | 1.14 | 1 | 12 | None | 0 | 60/60 |
| r4 | proxy | 60 | 201 | 3.22 | 4.2 | 5.2 | 1.05 | 13 | 5 | 26.9 | 0 | 60/60 |

M1 session time s: precompact minus native = -4.6 (95% bootstrap interval -74.6 to +38.3)
M2 p95 turn s: precompact minus native = -3.1 (95% bootstrap interval -10.0 to +0.6)
M2 max turn s: precompact minus native = -14.5 (95% bootstrap interval -19.6 to -10.6)
M3 compaction-turn excess s: precompact minus native = -41.6 (95% bootstrap interval -92.4 to -10.7)
median turn s: precompact minus native = +0.8 (95% bootstrap interval +0.4 to +1.1)
