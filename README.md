# precompact

A local proxy that compacts Claude Code's context in the background, so a session never stops to summarize.

Claude Code resends its full history on every API call. precompact watches the history grow, predicts when it will reach the limit (current size plus recent growth rate times the time a summary takes), and starts summarizing the old prefix while the session keeps working. When the summary is ready, every later request has that prefix replaced by the summary and keeps the recent turns verbatim. If the history changes underneath it (a rewind, say), the summary is dropped.

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

Settings, all environment variables: `PRECOMPACT_WINDOW` (context window in tokens, default 200000), `PRECOMPACT_FRACTION` (share of the window to stay under, default 0.8), `PRECOMPACT_LISTEN`, `PRECOMPACT_UPSTREAM`. Tokens are estimated as bytes divided by four.

Test: `uv run python tests/behavior.py` after building.
