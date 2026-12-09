# Precompact

![Native Claude Code against Claude Code with Precompact on the same OpenTTD task](assets/demo.gif)

Precompact is a drop-in solution which enables asynchronous compaction so that you won't have to wait for your Claude Code to finish compacting.

Currently in Claude Code compaction is blocking meaning that when the context window fills up it stops working and starts compacting and during this period no action is being taken. This is good for token efficiency but frustrating and a competitive disadvantage in time sensitive scenarios such a site reliability engineering and security cases. Precompact enables preemptive compaction through a local proxy that compacts Claude Code's context in the background so a session never has to stop to summarize.

This project is still a work in progress and I expect to improve the scheduling of the compaction as the project matures.

In the above demo we see 2 claude code instances racing to optimize a business in OpenTTD, visualizing how an agent which doesn't have to wait for blocking compaction can gain an advantage. 

Note that precompact does not change the agent's strategy itself so it doesn't guarantee the agent with precompact will win just that the agent will have a greater amount of time to work by not wasting time compacting.

## Bullet Chess!

![All 24 chess games, native against Precompact](assets/chess.gif)

An easy way to visualize the competitive advantage of precompact is bullet chess where an agent with precompact has a 95% chance of beating an agent without precompact even though they have the same base intelligence.

In this demo two Claude Code sessions (Sonnet 5.5, low effort) played 24 alternating-color one-minute bullet games with the same prompt and ./chess tool. One ran native and the other ran behind Precompact. Precompact won 23 of 24: native lost 17 on time and 6 by checkmate, won 1 by checkmate.

## Getting started

```
git clone https://github.com/RohanAdwankar/precompact.git
cd precompact
cargo build --release
target/release/precompact &
ANTHROPIC_BASE_URL=http://127.0.0.1:8899 claude
```
