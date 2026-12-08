| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c-v0-0 | v0 | 40 | 118 | 2.40 | 4.0 | 17.6 | 0.96 | 1 | 3 | 17 | 12.3 | 0.61 | 40/40 |
| c-v0-1 | v0 | 40 | 119 | 2.39 | 3.8 | 17.1 | 0.96 | 1 | 3 | 17 | 19.5 | 0.36 | 40/40 |
| c-v0-2 | v0 | 40 | 117 | 2.34 | 3.7 | 19.6 | 0.94 | 1 | 2 | 18 | 25.8 | 0.28 | 40/40 |
| c-v0-3 | v0 | 40 | 135 | 3.03 | 4.6 | 23.2 | 1.01 | 1 | 12 | 40 | 25.3 | 0.23 | 40/40 |
| c-v0-4 | v0 | 40 | 119 | 2.19 | 4.4 | 20.5 | 0.97 | 1 | 4 | 23 | 1.1 | 0.17 | 40/40 |
| c-v2-0 | v2 | 40 | 182 | 2.69 | 19.6 | 28.4 | 0.99 | 3 | 6 | 66 | 22.0 | 0.66 | 40/40 |
| c-v2-1 | v2 | 40 | 121 | 2.18 | 5.7 | 16.2 | 0.85 | 1 | 2 | 15 | 22.3 | 0.45 | 40/40 |
| c-v2-2 | v2 | 40 | 118 | 2.32 | 3.6 | 18.8 | 0.87 | 1 | 2 | 17 | 26.2 | 0.17 | 40/40 |
| c-v2-3 | v2 | 40 | 126 | 2.29 | 3.7 | 26.5 | 0.90 | 1 | 2 | 25 | 20.7 | 0.3 | 40/40 |
| c-v2-4 | v2 | 40 | 122 | 2.35 | 3.8 | 19.8 | 0.95 | 1 | 2 | 19 | 24.3 | 0.31 | 40/40 |

reference group v0; runs per group: v0 5, v2 5
### v2 minus v0
claude code's own compactions per run: +0.4 (95% bootstrap interval +0.0 to +1.2)
M1 session time s: +12.1 (95% bootstrap interval -5.0 to +36.9)
M2 p95 turn s: +3.2 (95% bootstrap interval -0.5 to +9.4)
M2 max turn s: +2.4 (95% bootstrap interval -2.1 to +6.9)
M3 compaction-turn excess s: +5.3 (95% bootstrap interval -10.4 to +25.9)
median turn s: -0.1 (95% bootstrap interval -0.4 to +0.2)
