# start-point sweep (limit L = 67000 estimated tokens, real time, fake upstream; sessions slow 1.5k, mid 3k, fast 7k tokens per 1.5 s request, tool-heavy, one real replayed session; summary delay 10 s and 30 s; 2 reps)

| rule | runs | late runs | late events | max request / L | summaries started | not needed | mean start / L | $ per run | summary input tokens per run | hops |
|---|---|---|---|---|---|---|---|---|---|---|
| floor 0.5, no adaptation: fixed 0.5 | 20 | 11 | 0 | 2.63 | 83 | 12 | 0.75 | 0.199 | 168336 | 49 |
| floor 0.5, no adaptation: fixed 0.6 | 20 | 13 | 0 | 2.94 | 71 | 11 | 0.79 | 0.191 | 163935 | 38 |
| floor 0.5, no adaptation: fixed 0.7 | 20 | 15 | 0 | 2.84 | 63 | 4 | 0.90 | 0.188 | 164736 | 33 |
| floor 0.5, no adaptation: fixed 0.8 | 20 | 16 | 0 | 2.94 | 54 | 3 | 0.92 | 0.174 | 154158 | 25 |
| floor 0.5, no adaptation: fixed 0.9 | 20 | 20 | 0 | 2.94 | 51 | 0 | 1.00 | 0.178 | 159308 | 22 |
| floor 0.5, no adaptation: fixed 0.95 | 20 | 20 | 0 | 2.94 | 50 | 0 | 1.03 | 0.178 | 159306 | 18 |
| floor 0.5, no adaptation: predict 0 | 20 | 12 | 0 | 2.94 | 79 | 10 | 0.73 | 0.194 | 164465 | 43 |
| floor 0.5, no adaptation: predict 0.5 | 20 | 11 | 0 | 2.60 | 82 | 10 | 0.74 | 0.199 | 167865 | 48 |
| floor 0.5, no adaptation: predict 1 | 20 | 11 | 0 | 2.94 | 84 | 11 | 0.70 | 0.199 | 167212 | 50 |
| floor 0.5, no adaptation: predict 2 | 20 | 11 | 0 | 2.58 | 85 | 14 | 0.73 | 0.205 | 173066 | 51 |
| floor 0.1, adaptation off: predict-floor 0 | 20 | 12 | 23 | 2.86 | 97 | 12 | 0.66 | 0.205 | 168705 | 58 |
| floor 0.1, adaptation off: predict-floor 0.5 | 20 | 11 | 22 | 2.86 | 100 | 14 | 0.60 | 0.195 | 157299 | 64 |
| floor 0.1, adaptation off: predict-floor 1 | 20 | 12 | 25 | 2.86 | 112 | 19 | 0.62 | 0.214 | 172247 | 71 |
| floor 0.1, adaptation off: predict-floor 2 | 20 | 11 | 22 | 2.86 | 127 | 28 | 0.60 | 0.221 | 173433 | 87 |
| floor 0.1, adaptation on: predict-floor 0 | 20 | 12 | 23 | 2.86 | 97 | 11 | 0.67 | 0.205 | 168705 | 58 |
| floor 0.1, adaptation on: predict-floor 0.5 | 20 | 11 | 22 | 2.86 | 100 | 13 | 0.59 | 0.195 | 157299 | 64 |
| floor 0.1, adaptation on: predict-floor 1 | 20 | 12 | 25 | 2.86 | 112 | 19 | 0.61 | 0.214 | 172324 | 71 |
| floor 0.1, adaptation on: predict-floor 2 | 20 | 11 | 22 | 2.86 | 127 | 25 | 0.61 | 0.221 | 173328 | 87 |

late runs by session and summary delay (of 2 reps):

| rule | slow 10 s | slow 30 s | mid 10 s | mid 30 s | fast 10 s | fast 30 s | tool-heavy 10 s | tool-heavy 30 s | real 10 s | real 30 s |
|---|---|---|---|---|---|---|---|---|---|---|
| floor 0.5, no adaptation: fixed 0.5 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.5, no adaptation: fixed 0.6 | 0/2 | 2/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 1/2 |
| floor 0.5, no adaptation: fixed 0.7 | 0/2 | 2/2 | 1/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 2/2 |
| floor 0.5, no adaptation: fixed 0.8 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 2/2 |
| floor 0.5, no adaptation: fixed 0.9 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| floor 0.5, no adaptation: fixed 0.95 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| floor 0.5, no adaptation: predict 0 | 0/2 | 2/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.5, no adaptation: predict 0.5 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.5, no adaptation: predict 1 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.5, no adaptation: predict 2 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.1, adaptation off: predict-floor 0 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 1/2 |
| floor 0.1, adaptation off: predict-floor 0.5 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.1, adaptation off: predict-floor 1 | 0/2 | 2/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.1, adaptation off: predict-floor 2 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.1, adaptation on: predict-floor 0 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 1/2 |
| floor 0.1, adaptation on: predict-floor 0.5 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.1, adaptation on: predict-floor 1 | 0/2 | 2/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| floor 0.1, adaptation on: predict-floor 2 | 0/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 |

# only the cells where landing before L is possible (slow 10 s, mid 10 s, real 10 s and 30 s; 8 runs per rule)

| rule | runs | late runs | summaries started | not needed | mean start / L | $ per run |
|---|---|---|---|---|---|---|
| floor 0.5, no adaptation: fixed 0.5 | 8 | 0 | 40 | 8 | 0.52 | 0.197 |
| floor 0.5, no adaptation: fixed 0.6 | 8 | 1 | 32 | 8 | 0.62 | 0.187 |
| floor 0.5, no adaptation: fixed 0.7 | 8 | 3 | 24 | 0 | 0.73 | 0.160 |
| floor 0.5, no adaptation: fixed 0.8 | 8 | 4 | 20 | 0 | 0.82 | 0.151 |
| floor 0.5, no adaptation: fixed 0.9 | 8 | 8 | 20 | 0 | 0.92 | 0.168 |
| floor 0.5, no adaptation: fixed 0.95 | 8 | 8 | 20 | 0 | 0.97 | 0.175 |
| floor 0.5, no adaptation: predict 0 | 8 | 0 | 38 | 8 | 0.55 | 0.199 |
| floor 0.5, no adaptation: predict 0.5 | 8 | 0 | 38 | 6 | 0.52 | 0.190 |
| floor 0.5, no adaptation: predict 1 | 8 | 0 | 40 | 8 | 0.52 | 0.198 |
| floor 0.5, no adaptation: predict 2 | 8 | 0 | 40 | 8 | 0.52 | 0.197 |
| floor 0.1, adaptation off: predict-floor 0 | 8 | 1 | 47 | 8 | 0.43 | 0.198 |
| floor 0.1, adaptation off: predict-floor 0.5 | 8 | 0 | 55 | 10 | 0.37 | 0.205 |
| floor 0.1, adaptation off: predict-floor 1 | 8 | 0 | 63 | 15 | 0.36 | 0.223 |
| floor 0.1, adaptation off: predict-floor 2 | 8 | 0 | 79 | 23 | 0.29 | 0.242 |
| floor 0.1, adaptation on: predict-floor 0 | 8 | 1 | 47 | 8 | 0.43 | 0.198 |
| floor 0.1, adaptation on: predict-floor 0.5 | 8 | 0 | 55 | 10 | 0.37 | 0.205 |
| floor 0.1, adaptation on: predict-floor 1 | 8 | 0 | 63 | 15 | 0.35 | 0.224 |
| floor 0.1, adaptation on: predict-floor 2 | 8 | 0 | 79 | 20 | 0.31 | 0.242 |

# calibration: terminal-bench 4.0 hard-set native sessions replayed with their recorded growth and gaps, time x0.1, adaptation off, L = 67000

| margin | runs | late runs | summaries started | not needed | mean start / L | $ per run | hops |
|---|---|---|---|---|---|---|---|
| 0.0 | 12 | 0 | 20 | 6 | 0.40 | 0.071 | 12 |
| 0.25 | 12 | 0 | 21 | 7 | 0.40 | 0.074 | 12 |
| 0.5 | 12 | 0 | 22 | 8 | 0.37 | 0.074 | 12 |
| 1.0 | 12 | 0 | 22 | 8 | 0.37 | 0.073 | 12 |
| 2.0 | 12 | 0 | 25 | 9 | 0.37 | 0.082 | 13 |
| 3.0 | 12 | 0 | 26 | 10 | 0.36 | 0.085 | 15 |

# held-out (never used to choose the default): default margin 0, adaptation off against on, time x0.1, L = 67000

| workload | summary delay | adaptation | late events | max request / L | started | not needed | $ | hops | margin trace |
|---|---|---|---|---|---|---|---|---|---|
| e-opus | 10 s | off | 1 | 1.01 | 6 | 0 | 0.237 | 4 |  |
| e-opus | 30 s | off | 2 | 1.67 | 4 | 1 | 0.219 | 2 |  |
| e-sonnet | 10 s | off | 1 | 1.01 | 6 | 1 | 0.237 | 4 |  |
| e-sonnet | 30 s | off | 1 | 2.32 | 3 | 0 | 0.209 | 1 |  |
| mc-r1 | 10 s | off | 0 | 0.71 | 1 | 1 | 0.054 | 0 |  |
| mc-r1 | 30 s | off | 0 | 0.72 | 1 | 1 | 0.054 | 0 |  |
| mc-r2 | 10 s | off | 0 | 0.12 | 0 | 0 | 0.000 | 0 |  |
| mc-r2 | 30 s | off | 0 | 0.12 | 0 | 0 | 0.000 | 0 |  |
| mc-r3 | 10 s | off | 0 | 0.55 | 0 | 0 | 0.000 | 0 |  |
| mc-r3 | 30 s | off | 0 | 0.55 | 0 | 0 | 0.000 | 0 |  |
| ottd-p1 | 10 s | off | 0 | 0.90 | 4 | 0 | 0.209 | 3 |  |
| ottd-p1 | 30 s | off | 0 | 0.91 | 5 | 1 | 0.234 | 4 |  |
| ottd-p2 | 10 s | off | 0 | 0.85 | 4 | 0 | 0.207 | 3 |  |
| ottd-p2 | 30 s | off | 0 | 0.88 | 5 | 0 | 0.225 | 4 |  |
| ottd-p3 | 10 s | off | 0 | 0.86 | 5 | 0 | 0.230 | 4 |  |
| ottd-p3 | 30 s | off | 0 | 0.88 | 6 | 1 | 0.249 | 4 |  |
| e-opus | 10 s | on | 1 | 1.01 | 6 | 1 | 0.237 | 4 | slack:0.0 slack:0.0 late:0.5 |
| e-opus | 30 s | on | 2 | 1.67 | 4 | 1 | 0.219 | 2 | late:0.5 late:1.0 |
| e-sonnet | 10 s | on | 1 | 1.01 | 6 | 0 | 0.237 | 4 | slack:0.0 late:0.5 |
| e-sonnet | 30 s | on | 1 | 2.32 | 3 | 0 | 0.209 | 1 | late:0.5 |
| mc-r1 | 10 s | on | 0 | 0.71 | 1 | 1 | 0.054 | 0 |  |
| mc-r1 | 30 s | on | 0 | 0.72 | 1 | 1 | 0.054 | 0 |  |
| mc-r2 | 10 s | on | 0 | 0.12 | 0 | 0 | 0.000 | 0 |  |
| mc-r2 | 30 s | on | 0 | 0.12 | 0 | 0 | 0.000 | 0 |  |
| mc-r3 | 10 s | on | 0 | 0.55 | 0 | 0 | 0.000 | 0 |  |
| mc-r3 | 30 s | on | 0 | 0.55 | 0 | 0 | 0.000 | 0 |  |
| ottd-p1 | 10 s | on | 0 | 0.90 | 4 | 0 | 0.209 | 3 | slack:0.0 |
| ottd-p1 | 30 s | on | 0 | 0.91 | 5 | 1 | 0.234 | 4 |  |
| ottd-p2 | 10 s | on | 0 | 0.85 | 4 | 0 | 0.207 | 3 | slack:0.0 |
| ottd-p2 | 30 s | on | 0 | 0.87 | 5 | 1 | 0.233 | 4 | slack:0.0 |
| ottd-p3 | 10 s | on | 0 | 0.86 | 5 | 0 | 0.230 | 4 | slack:0.0 slack:0.0 slack:0.0 |
| ottd-p3 | 30 s | on | 0 | 0.87 | 6 | 1 | 0.245 | 4 |  |
