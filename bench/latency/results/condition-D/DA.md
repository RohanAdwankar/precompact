| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c-native-0 | native | 60 | 257 | 1.76 | 20.7 | 25.0 | 1.54 | 8 | 8 | 151 | None | 0.74 | 60/60 |
| c-native-1 | native | 60 | 283 | 1.56 | 24.3 | 37.0 | 1.45 | 8 | 8 | 186 | None | 0.51 | 60/60 |
| c-native-2 | native | 60 | 226 | 2.61 | 9.2 | 14.5 | 1.89 | 8 | 8 | 55 | None | 0.37 | 0/60 |
| c-native-3 | native | 60 | 223 | 1.43 | 17.8 | 22.2 | 1.38 | 8 | 8 | 131 | None | 0.49 | 60/60 |
| c-native-4 | native | 60 | 232 | 1.74 | 17.8 | 20.7 | 1.61 | 8 | 8 | 126 | None | 0.24 | 60/60 |
| c-v0-0 | v0 | 60 | 104 | 1.65 | 2.5 | 2.7 | 1.24 | 0 | 13 | 8 | 5.4 | 0.31 | 60/60 |
| c-v0-1 | v0 | 60 | 100 | 1.59 | 2.3 | 2.4 | 1.22 | 0 | 11 | 5 | 2.6 | 0.21 | 60/60 |
| c-v0-2 | v0 | 60 | 124 | 1.96 | 2.8 | 3.0 | 1.24 | 0 | 13 | 9 | 2.8 | 0.43 | 60/60 |
| c-v0-3 | v0 | 60 | 134 | 2.08 | 2.6 | 5.4 | 1.20 | 0 | 13 | 9 | 2.7 | 0.61 | 60/60 |
| c-v0-4 | v0 | 60 | 122 | 1.86 | 3.5 | 4.1 | 1.33 | 0 | 14 | 8 | 11.6 | 0.53 | 60/60 |
| c-v2-0 | v2 | 60 | 106 | 1.68 | 2.5 | 2.9 | 1.25 | 0 | 14 | 10 | 2.3 | 0.28 | 60/60 |
| c-v2-1 | v2 | 60 | 101 | 1.56 | 2.5 | 2.6 | 1.17 | 0 | 15 | -2 | 2.7 | 0.6 | 60/60 |
| c-v2-2 | v2 | 60 | 100 | 1.56 | 2.1 | 2.6 | 1.15 | 0 | 14 | 5 | 3.0 | 0.62 | 60/60 |
| c-v2-3 | v2 | 60 | 104 | 1.63 | 2.2 | 2.7 | 1.11 | 0 | 15 | 6 | 2.6 | 0.64 | 60/60 |
| c-v2-4 | v2 | 60 | 102 | 1.57 | 2.3 | 3.9 | 1.18 | 0 | 12 | 10 | 2.3 | 0.29 | 60/60 |

reference group native; runs per group: native 5, v0 5, v2 5
### v0 minus native
claude code's own compactions per run: -8.0 (95% bootstrap interval -8.0 to -8.0)
M1 session time s: -127.6 (95% bootstrap interval -151.4 to -106.0)
M2 p95 turn s: -15.2 (95% bootstrap interval -19.2 to -10.4)
M2 max turn s: -20.3 (95% bootstrap interval -27.3 to -14.3)
M3 compaction-turn excess s: -122.1 (95% bootstrap interval -156.9 to -80.7)
median turn s: +0.0 (95% bootstrap interval -0.4 to +0.3)
### v2 minus native
claude code's own compactions per run: -8.0 (95% bootstrap interval -8.0 to -8.0)
M1 session time s: -141.7 (95% bootstrap interval -163.4 to -123.6)
M2 p95 turn s: -15.6 (95% bootstrap interval -19.4 to -10.8)
M2 max turn s: -20.9 (95% bootstrap interval -27.8 to -15.1)
M3 compaction-turn excess s: -124.2 (95% bootstrap interval -158.8 to -82.9)
median turn s: -0.2 (95% bootstrap interval -0.6 to +0.1)
