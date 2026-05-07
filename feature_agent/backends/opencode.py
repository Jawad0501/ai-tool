"""OpenCode CLI backend adapter."""
from __future__ import annotations
import tempfile
from pathlib import Path

from .base import Backend, BackendResponse


class OpencodeBackend(Backend):
    """Adapter for opencode CLI (github.com/opencode-ai/opencode)."""
    
    name = "opencode"
    
    def is_available(self) -> bool:
        return self._check_cli("opencode")
    
    def invoke(self, prompt: str, system_prompt: str | None = None) -> BackendResponse:
        """
        Invoke opencode with prompt.
        
        opencode supports:
          opencode "prompt"           # Interactive
          opencode -p "prompt"        # Non-interactive with prompt
          echo "prompt" | opencode    # Pipe mode
        """
        cmd = ["opencode", "-p", prompt]
        
        if system_prompt:
            # Write system prompt to temp file if opencode supports it
            # Adjust based on actual opencode CLI capabilities
            cmd.extend(["--system", system_prompt])
        
        if self.config.extra_args:
            cmd.extend(self.config.extra_args)
        
        return self._run_command(cmd)


# Stub: Implement based on actual opencode CLI interface
# Check: opencode --help for available options
