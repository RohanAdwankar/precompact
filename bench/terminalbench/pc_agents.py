"""Terminal-Bench agents: Claude Code with haiku, native compaction vs precompact.

Both arms use the same scaled-down compaction window so compaction actually
triggers on these short tasks. The OAuth token is read from the environment of
the run (CLAUDE_CODE_OAUTH_TOKEN) and only written inside the task container.
"""
import os
from terminal_bench.agents.installed_agents.claude_code.claude_code_agent import ClaudeCodeAgent

from terminal_bench.utils.template_utils import render_setup_script
import tempfile, os as _os

def _render(path, agent):
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".sh", delete=False)
    f.write(render_setup_script(path, agent._get_template_variables()))
    f.close()
    _os.chmod(f.name, 0o755)
    return Path(f.name)

WINDOW = os.environ.get("PC_WINDOW", "50000")

import inspect
from pathlib import Path

class Native(ClaudeCodeAgent):
    @property
    def _install_agent_script_path(self) -> Path:
        return _render(Path(inspect.getfile(ClaudeCodeAgent)).parent / "claude-code-setup.sh.j2", self)

    @staticmethod
    def name() -> str:
        return "claude-code-native"

    @property
    def _env(self) -> dict[str, str]:
        return {
            "CLAUDE_CODE_OAUTH_TOKEN": os.environ["CLAUDE_CODE_OAUTH_TOKEN"],
            "ANTHROPIC_MODEL": "claude-haiku-4-5",
            "CLAUDE_CODE_AUTO_COMPACT_WINDOW": WINDOW,
            "FORCE_AUTO_BACKGROUND_TASKS": "1",
            "ENABLE_BACKGROUND_TASKS": "1",
        }

BIN = os.environ.get("PC_BIN", os.path.expanduser("~/precompact/target/release/precompact"))

class Proxy(Native):
    """precompact runs as a sidecar inside the task container (the host firewall blocks container to host)."""

    @staticmethod
    def name() -> str:
        return "claude-code-precompact"

    @property
    def _env(self) -> dict[str, str]:
        e = super()._env
        e.pop("CLAUDE_CODE_AUTO_COMPACT_WINDOW")
        e["DISABLE_AUTO_COMPACT"] = "1"
        e["ANTHROPIC_BASE_URL"] = "http://127.0.0.1:8899"
        return e

    def perform_task(self, instruction, session, logging_dir=None):
        session.copy_to_container(Path(BIN), container_dir="/installed-agent", container_filename="precompact")
        session.container.exec_run(["sh", "-c", "chmod +x /installed-agent/precompact"])
        session.container.exec_run(
            ["sh", "-c", "nohup /installed-agent/precompact > /installed-agent/precompact.log 2>&1 &"],
            environment={"PRECOMPACT_LISTEN": "127.0.0.1:8899", "PRECOMPACT_WINDOW": WINDOW},
            detach=True,
        )
        return super().perform_task(instruction, session, logging_dir)
