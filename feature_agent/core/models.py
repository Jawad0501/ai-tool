"""Data models for agent communication and state."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any
import json
from datetime import datetime


class AgentType(str, Enum):
    SPEC = "spec"
    PLAN = "plan"
    CODE = "code"
    TEST = "test"
    REVIEW = "review"


class ArtifactType(str, Enum):
    SPEC = "spec"           # Feature specification
    PLAN = "plan"           # Implementation plan
    DIFF = "diff"           # Code changes
    TEST_RESULT = "test"    # Test outcomes
    REVIEW = "review"       # Review feedback
    CONTEXT = "context"     # Compressed context for token efficiency


@dataclass
class Artifact:
    """Output from an agent, input to the next."""
    type: ArtifactType
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    token_count: int = 0  # Track for optimization

    def to_file(self, path: Path) -> None:
        path.write_text(json.dumps({
            "type": self.type.value,
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "token_count": self.token_count,
        }, indent=2))

    @classmethod
    def from_file(cls, path: Path) -> Artifact:
        data = json.loads(path.read_text())
        return cls(
            type=ArtifactType(data["type"]),
            content=data["content"],
            metadata=data.get("metadata", {}),
            created_at=data.get("created_at", ""),
            token_count=data.get("token_count", 0),
        )

    def summarize(self, max_tokens: int = 500) -> str:
        """Return compressed version for context efficiency."""
        # Stub: implement smart summarization
        if self.token_count <= max_tokens:
            return self.content
        # TODO: Use LLM to summarize or extract key points
        return self.content[:max_tokens * 4]  # Rough char estimate


@dataclass
class AgentContext:
    """Context passed to an agent for execution."""
    prompt: str
    artifacts: list[Artifact] = field(default_factory=list)
    max_context_tokens: int = 8000  # Token budget for context
    iteration: int = 0
    invoke_request: AgentType | None = None  # Sub-agent invocation

    def get_relevant_context(self) -> str:
        """Build context string within token budget."""
        parts = [f"# Task\n{self.prompt}"]
        remaining = self.max_context_tokens - _estimate_tokens(self.prompt)
        
        # Priority: most recent artifacts first, summarize older ones
        for artifact in reversed(self.artifacts):
            if remaining <= 0:
                break
            summary = artifact.summarize(max_tokens=remaining // 2)
            parts.append(f"\n## {artifact.type.value.upper()}\n{summary}")
            remaining -= _estimate_tokens(summary)
        
        return "\n".join(parts)


@dataclass
class AgentResult:
    """Result from agent execution."""
    success: bool
    artifact: Artifact | None = None
    error: str | None = None
    invoke_next: AgentType | None = None  # Request to invoke another agent
    needs_iteration: bool = False  # Request another pass


def _estimate_tokens(text: str) -> int:
    """Rough token estimation (4 chars ≈ 1 token)."""
    return len(text) // 4
