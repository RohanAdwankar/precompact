| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b0 | native | 40 | 123 | 1.93 | 5.0 | 20.9 | 0.92 | 2 | 2 | 36 | None | 1.56 | 40/40 |
| b0 | proxy | 40 | 118 | 2.70 | 4.0 | 4.1 | 1.06 | 0 | 6 | 7 | 2.3 | 1.06 | 40/40 |
| b1 | native | 40 | 129 | 1.98 | 5.6 | 24.9 | 0.99 | 2 | 2 | 40 | None | 1.7 | 40/40 |
| b1 | proxy | 40 | 123 | 3.06 | 4.0 | 4.2 | 1.02 | 0 | 11 | 15 | 2.7 | 1.88 | 40/40 |
| b2 | native | 40 | 120 | 2.13 | 4.2 | 19.2 | 0.96 | 2 | 2 | 32 | None | 3.36 | 40/40 |
| b2 | proxy | 40 | 129 | 3.16 | 4.5 | 5.4 | 1.04 | 0 | 12 | 21 | 14.3 | 2.62 | 40/40 |
| b3 | native | 40 | 400 | 3.59 | 25.8 | 33.7 | 1.33 | 13 | 13 | 256 | None | 0.48 | 40/40 |
| b3 | proxy | 40 | 118 | 2.76 | 3.7 | 5.1 | 1.05 | 0 | 4 | 5 | 24.5 | 0.74 | 40/40 |
| b4 | native | 40 | 132 | 2.26 | 5.4 | 20.4 | 1.16 | 2 | 2 | 32 | None | 0.15 | 40/40 |
| b4 | proxy | 40 | 152 | 3.74 | 4.3 | 4.5 | 1.07 | 0 | 19 | 4 | 22.6 | 0.16 | 40/40 |

reference group native; runs per group: native 5, proxy 5
### proxy minus native
claude code's own compactions per run: -4.2 (95% bootstrap interval -8.6 to -2.0)
M1 session time s: -52.9 (95% bootstrap interval -164.6 to +11.1)
M2 p95 turn s: -5.1 (95% bootstrap interval -13.5 to -0.5)
M2 max turn s: -19.2 (95% bootstrap interval -24.4 to -15.4)
M3 compaction-turn excess s: -68.8 (95% bootstrap interval -158.4 to -19.7)
median turn s: +0.7 (95% bootstrap interval +0.0 to +1.3)
