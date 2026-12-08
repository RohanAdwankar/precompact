# programbench compaction probe

claude code in each ProgramBench task image (see `run.py`), native compaction only. differences from the paper's setup: claude code instead of mini-SWE-agent, no network isolation (web tools disabled, prompt rule only), 2 cpus and 5 GB per container instead of 20 and 60.

## selection rule

the goal is long runs, so the hardest tasks are used, not the easiest. rule (`select.py`, output in `tasks.json`, committed before these runs): tasks with `difficulty: hard` in ProgramBench's `task.yaml` (18 of 200), top 5 by number of hidden test cases, ties broken by task id: ariga/atlas, johnkerl/miller, ffmpeg/ffmpeg, hairyhenderson/gomplate, jesseduffield/lazygit. model claude-sonnet-5-5, native window 50000 (about 66k real tokens), 1,000 turn cap, the paper's own 6 hour timeout.

## history, kept

a first draw took 5 easy tasks (seeded, psampaz/go-mod-outdated, cmatsuoka/figlet, sheepla/pingu, anordal/shellharden, rbakbashev/elfcat) with haiku 4.5. that was the wrong rule because easy tasks are short runs. results before it was replaced: go-mod-outdated 0 compactions (55 turns, 47k peak), figlet 1 (105 turns, 66k peak), the rest were not run. not evidence about the benchmark.

## harness note

programbench's own harness is mini-swe-agent, which keeps asking the model for the next command until it submits. claude code in `-p` mode ends the session at the model's first end_turn, so running it here is already a deviation from the card-style harness, and it is left as is (no continuation loop, no prompt tuning). first measured effect: on ariga/atlas, sonnet 5.5 stopped after 12 turns and about a minute with most commands unimplemented (0 compactions, 32k peak context). programbench is the fallback target; terminal-bench 4.0 is primary.
