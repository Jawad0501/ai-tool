"""Base agent interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path

from ..core.models import AgentContext, AgentResult, Artifact, ArtifactType, AgentType
from ..backends.base import Backend


class BaseAgent(ABC):
    """Base class for all sub-agents."""
    
    agent_type: AgentType
    artifact_type: ArtifactType
    
    # System prompt template - override in subclasses
    system_prompt: str = ""
    
    # Output format instructions for token efficiency
    output_format: str = """
Respond in this exact format:
---OUTPUT---
<your response here>
---END---
"""

    def execute(self, context: AgentContext, backend: Backend) -> AgentResult:
        """Execute the agent with given context."""
        prompt = self._build_prompt(context)
        response = backend.invoke(prompt, self.system_prompt)
        
        if not response.success:
            return AgentResult(success=False, error=response.output)
        
        return self._parse_response(response.output, context)

    def _build_prompt(self, context: AgentContext) -> str:
        """Build the prompt with context. Override for custom behavior."""
        parts = [context.get_relevant_context()]
        parts.append(self.output_format)
        return "\n".join(parts)

    @abstractmethod
    def _parse_response(self, output: str, context: AgentContext) -> AgentResult:
        """Parse backend response into AgentResult. Must be implemented."""
        pass

    def _extract_output(self, raw: str) -> str:
        """Extract content between output markers."""
        if "---OUTPUT---" in raw and "---END---" in raw:
            start = raw.index("---OUTPUT---") + len("---OUTPUT---")
            end = raw.index("---END---")
            return raw[start:end].strip()
        return raw.strip()

    def _create_artifact(self, content: str, metadata: dict | None = None) -> Artifact:
        """Helper to create artifact with token counting."""
        return Artifact(
            type=self.artifact_type,
            content=content,
            metadata=metadata or {},
            token_count=len(content) // 4,
        )
