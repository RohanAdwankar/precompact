# precompact

![native claude code against claude code with precompact on the same openttd task](assets/demo.gif)

a local proxy that compacts claude code's context in the background, so a session never stops to summarize. it predicts when the history will hit the limit and starts summarizing the old prefix while the session keeps working, then swaps the summary in on a later request.

## getting started

```
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```

results and settings are in [docs/results.md](docs/results.md).
