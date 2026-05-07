"""Claude Code CLI backend adapter."""
from __future__ import annotations

from .base import Backend, BackendResponse


class ClaudeBackend(Backend):
    """Adapter for Claude Code CLI (claude.ai/code or anthropic cli)."""
    
    name = "claude"
    
    def is_available(self) -> bool:
        # Check for claude CLI - adjust command name as needed
        return self._check_cli("claude")
    
    def invoke(self, prompt: str, system_prompt: str | None = None) -> BackendResponse:
        """
        Invoke claude CLI with prompt.
        
        Expected interface (adjust based on actual CLI):
          claude "prompt"
          claude --print "prompt"     # Output only, no interactive
          claude -p "prompt" --output-format text
        """
        cmd = ["claude", "--print", prompt]
        
        if system_prompt:
            cmd.extend(["--system", system_prompt])
        
        # Add non-interactive flags
        cmd.append("--no-interactive")
        
        if self.config.extra_args:
            cmd.extend(self.config.extra_args)
        
        return self._run_command(cmd)


# Stub: Implement based on actual claude CLI interface
# Check: claude --help for available options
