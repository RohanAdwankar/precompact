# terminal-bench 4.0 compaction probe

terminal-bench 4.0 (66 tasks, harbor, 8 hour agent timeouts) is the version the anthropic model cards cite. this folder records which tasks are probed for compactions per run and how they were chosen; it is separate from the original terminal-bench pilot in `../terminalbench`, whose numbers do not carry over.

## selection rule

the goal is long runs, so tasks are chosen by evidence of length, not by small reference solutions. rule: among the tasks that fit the run box (single container, no gpu, at most 4 cpus and 8 GB; 45 of the 66 qualify), take the 6 with the largest `expert_time_estimate_hours` in each task's `task.toml`, ties broken by the size of the reference solution. the list is in `tasks.json`, committed before any of these runs.

## settings

claude code through harbor 0.28.0, claude-sonnet-5-5, native compaction only, `CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000` (native compacts at about 66k real tokens), 1,000 turn cap, each task's own agent timeout from task.toml (8 hours, multiplier 1.0), no dollar cap (subscription token). run on mac-box (aarch64 docker host; images without an arm64 build run under emulation, which only affects wallclock).

## history, kept

an earlier probe chose mvcc-lsm-compaction and session-window-debug because they had the smallest reference solutions, which picks the shortest runs. with haiku 4.5 both made 0 compactions (53k and 61k peak context locally; 42k on mac-box for the first). that was the wrong selection rule and is not evidence about the benchmark.

## harness note

terminal-bench 4.0 is the primary target: the model cards run it with claude code, and harbor's claude-code agent runs `claude -p`, the same harness used here, unmodified. claude code ends the session at the model's first end_turn, so a run can be much shorter than the task's 8 hour limit; no continuation loop or prompt tuning is applied. if the hard set stays under the gate (median of 3 compactions per run), that is the result. a protocol that resumes the session after each end_turn would be a separate, labelled option, not part of these runs.

## paired benchmark: selection rules, stated before the runs

pass 1 (done before this paragraph was written): each of the 6 hard tasks once per arm, native (`hard-*` jobs) and precompact (`pc-*` jobs), same model, window, limits, harbor 0.28.0, on mac-box. the native arm ran first, so the arms are not interleaved in time in pass 1.

pass 2 (extra repeats, rule fixed before these runs): the only two tasks whose native pass-1 run compacted 3 or more times, coq-block-bound (3) and rs-archive-clone (4), get 3 more repeats per arm. this subset is chosen after seeing native compaction counts, so it is a post hoc selection and is labelled as such in the results; pass-1 results for all 6 tasks are reported regardless. each repeat runs the native and precompact job of one task at the same time on the same box (so box load is shared), repeats in sequence, in the order rs-archive-clone, coq-block-bound. both jobs start together and each runs to its own end or the task's 8 h limit.

metrics per run: reward (verifier), agent wall-clock to completion (agent phase), native compactions (compact_boundary events), proxy compactions (precompact arm), assistant messages, cost. a run that died from infrastructure (docker, disk, oom, setup error before the agent started) is not counted and rerun, and the failed attempt is listed. a run whose verifier could not run (batched-eval-parity, harbor docker rejects its no-network verifier) has no reward and is reported as such. analysis: paired difference of agent wall-clock (precompact minus native) per task and repeat; bootstrap interval over the paired differences (10,000 resamples of pairs); reward reported next to time so a speedup cannot hide a lower reward. no run is dropped for being slow or failing the task.

## pass 3: precompact v4, rule fixed before the first run

the pass-1 and pass-2 proxy arms do not test precompact. in pass 1 (original proxy) 11 of 28 summary calls failed: the model answered with thinking blocks only, stop_reason max_tokens, because adaptive thinking spent the whole 4096 token budget (reproduced on a live call by replaying the real rs-archive-clone session as a summary call: 6 of 6 failed). in pass 2 (v1, which sends `thinking: disabled`) claude-sonnet-5-5 rejects the request, so rep-rs-archive-clone-pc-r1 started 29 summaries, applied none, and ran to the 8 h limit. the results table marks every proxy run by summaries applied / started and the failure reasons.

v4 (tag `precompact-v4`, binary sha256 `f729f798b992fe3fc4491348d73c9c74488bb8388270a13f2f20852c04d37e73`) reads the model's supported thinking types from the models endpoint, turns thinking off with the value the model supports, and allows 16000 tokens. v3 (omits the field) does not fix the failure and is not used.

pass 3 reruns the two tasks whose native pass-1 run compacted 3 or more times, coq-block-bound and rs-archive-clone, as pairs: native and precompact v4 started together on the same box, 3 repeats per task, order rs-archive-clone then coq-block-bound per repeat, same model, window, limits and harbor version as pass 2. before each precompact launch `pairs3.sh` checks the binary's sha256 against the value above and refuses to run on a mismatch. a precompact run counts toward the pass-3 comparison only if its proxy applied at least one summary; a run that applied none is listed with that note and is not counted, and not rerun. a run that died from infrastructure before the agent started is rerun as in pass 2 and the failed attempt is listed. every run stays in the table. native arms in pass 3 are fresh runs, not reused from pass 2.

## pass 4: runs capped at 10 minutes, windows shrunk (stated in every result)

multi-hour runs are dropped: pass 3 was stopped (its two unfinished runs, `v4-rs-archive-clone-native-r1-a0` after about 4.5 h and `rep-coq-block-bound-pc-r1-a0` after about 5.9 h, were killed at 22:37 UTC on 08 dec and are listed as stopped, not as results). pass 4 measures the start rule, not task success. every run is capped at 10 minutes of agent time (`--agent-timeout-multiplier 0.0209` on the 8 h task limit) and the windows are shrunk so that compaction fires inside that time: the native arm runs with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=20000` (native compaction at about 26k real tokens instead of 66k) and the precompact limit is 26000 estimated tokens instead of 67000. these shrunken windows are not the settings of passes 1 to 3 and the results of pass 4 are not comparable to them. tasks, chosen by their pass-1 context growth: ontology-kg-querying (93k tokens in 326 s), coq-block-bound (132k in 1807 s, so the first 10 minutes reach the shrunken limit), batched-eval-parity (50k in 250 s); 2 repeats, native and precompact started together, the precompact binary's sha256 checked before every launch. measures per run: native compactions, summaries started, applied and failed with reasons, late events (a request above the limit), the margin events of the proxy's metrics, tokens and dollars of the summary calls, agent seconds. the reward is reported when the verifier ran; a 10 minute run is not expected to solve the task and the reward is not the claim.
