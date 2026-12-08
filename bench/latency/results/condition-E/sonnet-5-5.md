| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c-native-0 | native | 60 | 154 | 1.27 | 8.6 | 10.6 | 1.26 | 9 | 9 | 66 | None | 6.29 (contaminated, excluded) | 60/60 |
| c-native-0-try1 | native | 60 | 189 | 1.59 | 10.6 | 12.4 | 1.59 | 9 | 9 | 81 | None | 7.72 (contaminated, excluded) | 60/60 |
| c-native-0-try2 | native | 60 | 144 | 1.18 | 8.4 | 11.1 | 1.17 | 9 | 9 | 68 | None | 2.98 | 60/60 |
| c-native-1 | native | 60 | 141 | 1.13 | 8.6 | 11.3 | 1.12 | 9 | 9 | 67 | None | 2.22 | 60/60 |
| c-native-2 | native | 60 | 144 | 1.18 | 9.0 | 11.7 | 1.17 | 9 | 9 | 71 | None | 1.5 | 60/60 |
| c-v4-0 | v4 | 60 | 94 | 1.29 | 3.1 | 3.6 | 1.28 | 0 | 11 | 9 | 11.2 | 3.56 | 60/60 |
| c-v4-1 | v4 | 60 | 88 | 1.38 | 2.2 | 2.6 | 1.36 | 0 | 9 | 6 | 3.2 | 2.61 | 60/60 |
| c-v4-2 | v4 | 60 | 89 | 1.34 | 2.1 | 2.9 | 1.32 | 0 | 8 | 5 | 3.1 | 2.06 | 60/60 |
| c-v5-0 | v5 | 60 | 115 | 1.34 | 3.6 | 15.1 | 1.31 | 2 | 2 | 23 | 2.7 | 2.96 | 60/60 |
| c-v5-1 | v5 | 60 | 105 | 1.30 | 3.3 | 12.8 | 1.28 | 2 | 2 | 19 | 2.9 | 1.8 | 60/60 |
| c-v5-2 | v5 | 60 | 102 | 1.31 | 2.9 | 11.7 | 1.29 | 2 | 2 | 19 | 2.3 | 1.45 | 60/60 |

reference group native; runs per group: native 3, v4 3, v5 3
### v4 minus native
claude code's own compactions per run: -9.0 (95% bootstrap interval -9.0 to -9.0)
M1 session time s: -52.7 (95% bootstrap interval -55.7 to -49.1)
M2 p95 turn s: -6.2 (95% bootstrap interval -6.7 to -5.6)
M2 max turn s: -8.3 (95% bootstrap interval -8.9 to -7.7)
M3 compaction-turn excess s: -61.7 (95% bootstrap interval -64.4 to -59.1)
median turn s: +0.2 (95% bootstrap interval +0.1 to +0.2)
### v5 minus native
claude code's own compactions per run: -7.0 (95% bootstrap interval -7.0 to -7.0)
M1 session time s: -35.3 (95% bootstrap interval -40.6 to -28.8)
M2 p95 turn s: -5.4 (95% bootstrap interval -5.8 to -5.0)
M2 max turn s: +1.8 (95% bootstrap interval +0.4 to +3.7)
M3 compaction-turn excess s: -48.1 (95% bootstrap interval -50.9 to -45.1)
median turn s: +0.2 (95% bootstrap interval +0.1 to +0.2)
