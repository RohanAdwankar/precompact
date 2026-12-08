Condition D: block text pasted into the user message, one API request per turn (`USER_BLOCKS=1`), as pre-registered in `../../PREREGISTRATION.md`. 5 runs per arm, rotating order, load-checked. Arms: native Claude Code (window 50000), proxy v0 (original instrumented build, ac57192) and proxy v2 (all fixes, a0ac247, sha256 32a15689ef19c06d6a39364f16ca53000431c4a7dc0badb7bff9185a1c405372).

DA: 60 turns of text blocks. DB: 40 turns of 20k-hex blocks. Tables and figures: DA.md, DA.png, DB.md, DB.png; every run is in DA-runs and DB-runs.

Predictions for v2 against native: median turn within 0.3 s, zero Claude Code compactions in the proxy arm, session time not slower.

- Median turn: DA -0.2 s (-0.6 to +0.1), DB +0.1 s (-0.2 to +0.4). Point estimates are within 0.3 s; the DB interval upper end is +0.4.
- Claude Code compactions in proxy v2 runs: 0 in all 10 runs.
- Session time: DA -142 s (-163 to -124), DB -223 s (-390 to -73). v2 is faster.

Disclosures:
- DA c-native-2: the model refused every turn as a suspected prompt injection, so 0 of 60 answers are correct. It is kept in the table. This is a native-arm outlier in the model's behavior, not a system fault.
- DB c-native-2: the claude process hung at 0% CPU from 11:13 and was killed by hand at 11:40. The run has no data and is excluded. The driver log calls it load-contaminated; the load was 0.04, so that label is wrong. It was rerun as c-native-2-try1 (12 compactions, 665 s, one 130 s turn).
- DB c-v2-3: turn 0 took 285 s with a first-byte time of 0.25 s, before any summary could exist, so it is an upstream stall unrelated to compaction. It inflates v2's DB session time; v2 is still faster.
- DB c-v0-1 had one native compaction.
