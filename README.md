# precompact

A local proxy that compacts Claude Code's context in the background, so a session never stops to summarize.

Claude Code resends its full history on every API call. precompact watches the history grow, predicts when it will reach the limit (current size plus recent growth rate times the time a summary takes), and starts summarizing the old prefix while the session keeps working. When the summary is ready, every later request has that prefix replaced by the summary and keeps the recent turns verbatim. If the history changes underneath it (a rewind, say), the summary is dropped.

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

Settings, all environment variables: `PRECOMPACT_WINDOW` (context window in tokens, default 200000), `PRECOMPACT_FRACTION` (share of the window to stay under, default 0.8), `PRECOMPACT_LISTEN`, `PRECOMPACT_UPSTREAM`. Context size is estimated as bytes divided by four, then scaled by the ratio of real to estimated input tokens seen in the last response.

Test: `uv run python tests/behavior.py` after building.

## Head-to-head against native autocompact

`bench/headtohead.py native|proxy 160000 160000` runs the same 39-turn real `claude -p --resume` session in each arm: turn 0 plants a code, turns 1-36 each send a ~20KB document (about 14k tokens) and ask for its first word, and the last two turns ask for the planted code and a key buried in document 4. Same model, same prompts, same machine, arms run one after the other. Native arm: `CLAUDE_CODE_AUTO_COMPACT_WINDOW=160000`. Proxy arm: the same window for precompact, with `DISABLE_AUTO_COMPACT=1`, because Claude Code decides to compact from its own local history and fired anyway even when the proxy had already shrunk what the API saw.

| | native | precompact |
|---|---|---|
| compactions | 5 | 9 |
| turns that blocked on compaction | 5 (11.3-17.4s) | 0 (max turn 6.3s) |
| total wall time, 39 turns | 187s | 144s |
| recalled planted code and buried key | yes, yes | yes, yes |

Raw per-turn numbers are in `bench/results-native.json` and `bench/results-proxy.json`. Caveats: one run per arm; per-turn times vary by about a second between runs (an earlier native run totalled 178s); window and tool output sizes are chosen so both arms compact repeatedly; the summarizer in the proxy arm is a separate extra API call per compaction, so it spends more tokens than native.
