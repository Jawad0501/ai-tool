"""Codex CLI backend adapter."""
from __future__ import annotations

from .base import Backend, BackendResponse


class CodexBackend(Backend):
    """Adapter for OpenAI Codex CLI."""
    
    name = "codex"
    
    def is_available(self) -> bool:
        return self._check_cli("codex")
    
    def invoke(self, prompt: str, system_prompt: str | None = None) -> BackendResponse:
        """
        Invoke codex CLI with prompt.
        
        Expected interface (adjust based on actual CLI):
          codex "prompt"
          codex --quiet "prompt"      # Non-interactive
        """
        cmd = ["codex", prompt]
        
        if system_prompt:
            cmd.extend(["--instructions", system_prompt])
        
        # Add quiet/non-interactive mode
        cmd.append("--quiet")
        
        if self.config.extra_args:
            cmd.extend(self.config.extra_args)
        
        return self._run_command(cmd)


# Stub: Implement based on actual codex CLI interface
# Check: codex --help for available options
