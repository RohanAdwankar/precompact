| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c-native-0 | native | 60 | 175 | 1.71 | 10.3 | 12.7 | 1.70 | 9 | 9 | 75 | None | 1.51 | 60/60 |
| c-native-1 | native | 60 | 177 | 1.75 | 9.2 | 10.7 | 1.74 | 9 | 9 | 67 | None | 1.52 | 60/60 |
| c-native-2 | native | 60 | 175 | 1.65 | 9.8 | 12.5 | 1.65 | 9 | 9 | 71 | None | 1.82 | 60/60 |
| c-v4-0 | v4 | 60 | 150 | 2.09 | 5.4 | 7.3 | 2.08 | 0 | 12 | 28 | 9.3 | 1.4 | 60/60 |
| c-v4-1 | v4 | 60 | 161 | 2.19 | 5.0 | 8.2 | 2.18 | 0 | 11 | 26 | 8.6 | 2.35 | 60/60 |
| c-v4-2 | v4 | 60 | 135 | 2.04 | 3.5 | 4.8 | 2.01 | 0 | 10 | 10 | 6.7 | 1.81 | 60/60 |
| c-v5-0 | v5 | 60 | 149 | 2.07 | 4.0 | 12.9 | 2.06 | 2 | 2 | 21 | 3.0 | 2.82 | 60/60 |
| c-v5-1 | v5 | 60 | 153 | 2.01 | 5.3 | 11.0 | 2.00 | 2 | 2 | 16 | 2.1 | 0.94 | 60/60 |
| c-v5-2 | v5 | 60 | 142 | 1.94 | 3.5 | 11.5 | 1.92 | 2 | 2 | 18 | 1.5 | 1.49 | 60/60 |

reference group native; runs per group: native 3, v4 3, v5 3
### v4 minus native
claude code's own compactions per run: -9.0 (95% bootstrap interval -9.0 to -9.0)
M1 session time s: -26.6 (95% bootstrap interval -39.7 to -14.3)
M2 p95 turn s: -5.1 (95% bootstrap interval -6.2 to -4.1)
M2 max turn s: -5.2 (95% bootstrap interval -7.1 to -3.4)
M3 compaction-turn excess s: -49.6 (95% bootstrap interval -59.5 to -41.0)
median turn s: +0.4 (95% bootstrap interval +0.3 to +0.5)
### v5 minus native
claude code's own compactions per run: -7.0 (95% bootstrap interval -7.0 to -7.0)
M1 session time s: -27.6 (95% bootstrap interval -33.1 to -22.9)
M2 p95 turn s: -5.5 (95% bootstrap interval -6.5 to -4.4)
M2 max turn s: -0.1 (95% bootstrap interval -1.4 to +1.1)
M3 compaction-turn excess s: -52.7 (95% bootstrap interval -56.9 to -48.4)
median turn s: +0.3 (95% bootstrap interval +0.2 to +0.4)
