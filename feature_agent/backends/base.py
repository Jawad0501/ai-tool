"""Base backend interface for CLI tool adapters."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
import subprocess
import shutil


@dataclass
class BackendConfig:
    """Configuration for backend execution."""
    timeout: int = 300  # 5 min default
    max_tokens: int = 8000
    working_dir: Path | None = None
    extra_args: list[str] | None = None


@dataclass  
class BackendResponse:
    """Response from backend execution."""
    output: str
    success: bool
    exit_code: int
    token_usage: int = 0  # If available from backend


class Backend(ABC):
    """Abstract base for CLI backend adapters."""
    
    name: str = "base"
    
    def __init__(self, config: BackendConfig | None = None):
        self.config = config or BackendConfig()
    
    @abstractmethod
    def invoke(self, prompt: str, system_prompt: str | None = None) -> BackendResponse:
        """Invoke the backend with a prompt."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the backend CLI is installed."""
        pass
    
    def _run_command(self, cmd: list[str], input_text: str | None = None) -> BackendResponse:
        """Execute a CLI command."""
        try:
            result = subprocess.run(
                cmd,
                input=input_text,
                capture_output=True,
                text=True,
                timeout=self.config.timeout,
                cwd=self.config.working_dir,
            )
            return BackendResponse(
                output=result.stdout or result.stderr,
                success=result.returncode == 0,
                exit_code=result.returncode,
            )
        except subprocess.TimeoutExpired:
            return BackendResponse(output="Timeout", success=False, exit_code=-1)
        except Exception as e:
            return BackendResponse(output=str(e), success=False, exit_code=-1)

    def _check_cli(self, cmd: str) -> bool:
        """Check if CLI command exists."""
        return shutil.which(cmd) is not None
