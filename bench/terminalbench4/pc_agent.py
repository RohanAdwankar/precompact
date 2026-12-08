"""Harbor agent: the unmodified claude-code agent plus the precompact proxy as a sidecar in the task container.
usage: PYTHONPATH=<dir of this file> harbor run ... --agent-import-path pc_agent:ClaudeCodePrecompact --ae ANTHROPIC_BASE_URL=http://127.0.0.1:8899 --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000 --ae ENABLE_TOOL_SEARCH=true
the proxy trigger matches the native threshold (about 67k real tokens, fraction 1); PC_BIN is a linux x86_64 build, proxy log goes to /logs/agent/proxy.log."""
import os
from pathlib import Path
from harbor.agents.installed.claude_code import ClaudeCode

BIN = os.environ.get("PC_BIN", str(Path.home() / "tb4/precompact"))

class ClaudeCodePrecompact(ClaudeCode):
    @staticmethod
    def name() -> str:
        return "claude-code-precompact"

    def _model_alias_env(self, *a, **k):  # a custom base url would otherwise force every model alias to the main model; keep the native defaults
        return {}

    async def run(self, instruction, environment, context):
        await environment.upload_file(BIN, "/tmp/precompact")
        await self.exec_as_agent(environment, command=f"chmod +x /tmp/precompact 2>/dev/null; mkdir -p /logs/agent && (PRECOMPACT_METRICS=1 PRECOMPACT_WINDOW={os.environ.get('PC_WINDOW', '67000')} PRECOMPACT_FRACTION=1 PRECOMPACT_LISTEN=127.0.0.1:8899 nohup /tmp/precompact > /logs/agent/proxy.log 2>&1 &) ; sleep 2; pgrep precompact")
        return await super().run(instruction, environment, context)
