| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c-native-0 | native | 40 | 300 | 1.78 | 29.7 | 35.7 | 1.68 | 10 | 10 | 231 | None | 0.39 | 40/40 |
| c-native-1 | native | 40 | 271 | 1.38 | 24.0 | 29.3 | 1.25 | 10 | 10 | 212 | None | 0.41 | 40/40 |
| c-native-2-try1 | native | 40 | 665 | 2.09 | 55.2 | 129.6 | 1.88 | 12 | 12 | 568 | None | 0.43 | 40/40 |
| c-native-3 | native | 40 | 323 | 2.06 | 31.8 | 36.2 | 1.72 | 10 | 10 | 242 | None | 0.29 | 40/40 |
| c-native-4 | native | 40 | 272 | 2.25 | 24.3 | 27.9 | 1.79 | 9 | 9 | 185 | None | 0.32 | 40/40 |
| c-v0-0 | v0 | 40 | 84 | 1.96 | 3.0 | 4.9 | 1.45 | 0 | 7 | 2 | 2.3 | 0.59 | 40/40 |
| c-v0-1 | v0 | 40 | 92 | 1.76 | 2.5 | 20.1 | 1.39 | 1 | 7 | 20 | 2.1 | 0.29 | 40/40 |
| c-v0-2 | v0 | 40 | 83 | 1.92 | 2.9 | 6.2 | 1.48 | 0 | 9 | 4 | 2.3 | 0.24 | 40/40 |
| c-v0-3 | v0 | 40 | 79 | 1.92 | 2.5 | 3.2 | 1.46 | 0 | 7 | 5 | 10.4 | 0.15 | 40/40 |
| c-v0-4 | v0 | 40 | 76 | 1.81 | 2.9 | 3.3 | 1.42 | 0 | 6 | 5 | 3.9 | 0.24 | 40/40 |
| c-v2-0 | v2 | 40 | 85 | 1.96 | 3.1 | 6.2 | 1.44 | 0 | 10 | 2 | 5.6 | 0.5 | 40/40 |
| c-v2-1 | v2 | 40 | 77 | 1.87 | 2.6 | 2.7 | 1.44 | 0 | 10 | 7 | 2.2 | 0.25 | 40/40 |
| c-v2-2 | v2 | 40 | 99 | 2.07 | 3.4 | 13.7 | 1.44 | 0 | 11 | 12 | 2.6 | 0.26 | 40/40 |
| c-v2-3 | v2 | 40 | 369 | 2.03 | 3.0 | 285.5 | 1.41 | 0 | 10 | 4 | 2.3 | 0.57 | 40/40 |
| c-v2-4 | v2 | 40 | 91 | 2.01 | 2.8 | 8.1 | 1.47 | 0 | 10 | -4 | 2.1 | 0.2 | 40/40 |

reference group native; runs per group: native 5, v0 5, v2 5
### v0 minus native
claude code's own compactions per run: -10.0 (95% bootstrap interval -11.0 to -9.2)
M1 session time s: -283.5 (95% bootstrap interval -436.7 to -194.9)
M2 p95 turn s: -30.3 (95% bootstrap interval -41.6 to -22.5)
M2 max turn s: -44.2 (95% bootstrap interval -84.3 to -19.7)
M3 compaction-turn excess s: -280.4 (95% bootstrap interval -424.5 to -195.3)
median turn s: -0.0 (95% bootstrap interval -0.3 to +0.3)
### v2 minus native
claude code's own compactions per run: -10.2 (95% bootstrap interval -11.2 to -9.4)
M1 session time s: -222.5 (95% bootstrap interval -390.0 to -72.6)
M2 p95 turn s: -30.1 (95% bootstrap interval -41.5 to -22.3)
M2 max turn s: +11.5 (95% bootstrap interval -66.8 to +124.7)
M3 compaction-turn excess s: -283.4 (95% bootstrap interval -426.3 to -198.3)
median turn s: +0.1 (95% bootstrap interval -0.2 to +0.4)
