"""Review Agent - Final review and quality gate."""
from __future__ import annotations

from ..core.models import AgentContext, AgentResult, AgentType, ArtifactType
from .base import BaseAgent


class ReviewAgent(BaseAgent):
    """Reviews all artifacts and provides final assessment."""
    
    agent_type = AgentType.REVIEW
    artifact_type = ArtifactType.REVIEW
    
    system_prompt = """You are a code reviewer. Review the implementation against the spec.

Output:
1. SUMMARY: One-line assessment
2. VERDICT: APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION
3. FEEDBACK: Specific actionable feedback (if any)
4. READY_FOR_PR: true/false

Be critical but constructive. Focus on correctness and maintainability."""

    output_format = """
---OUTPUT---
# SUMMARY
<one line assessment>

# VERDICT
<APPROVE|REQUEST_CHANGES|NEEDS_DISCUSSION>

# FEEDBACK
- <feedback item or "None">

# READY_FOR_PR
<true|false>
---END---
"""

    def _parse_response(self, output: str, context: AgentContext) -> AgentResult:
        content = self._extract_output(output)
        
        verdict = self._extract_verdict(content)
        ready = self._is_ready_for_pr(content)
        feedback = self._extract_feedback(content)
        
        metadata = {
            "verdict": verdict,
            "ready_for_pr": ready,
            "feedback": feedback,
        }
        
        # If changes requested, suggest iterating on code
        invoke_next = None
        if verdict == "REQUEST_CHANGES":
            invoke_next = AgentType.CODE
        
        return AgentResult(
            success=True,
            artifact=self._create_artifact(content, metadata),
            invoke_next=invoke_next,
            needs_iteration=verdict == "REQUEST_CHANGES",
        )

    def _extract_verdict(self, content: str) -> str:
        for line in content.split("\n"):
            line_upper = line.upper().strip()
            if "APPROVE" in line_upper and "# VERDICT" not in line_upper:
                return "APPROVE"
            if "REQUEST_CHANGES" in line_upper:
                return "REQUEST_CHANGES"
            if "NEEDS_DISCUSSION" in line_upper:
                return "NEEDS_DISCUSSION"
        return "UNKNOWN"

    def _is_ready_for_pr(self, content: str) -> bool:
        for line in content.split("\n"):
            if "READY_FOR_PR" in line.upper():
                return "true" in line.lower()
        return False

    def _extract_feedback(self, content: str) -> list[str]:
        feedback = []
        in_feedback = False
        
        for line in content.split("\n"):
            if "# FEEDBACK" in line.upper():
                in_feedback = True
                continue
            if in_feedback and line.startswith("#"):
                break
            if in_feedback and line.strip().startswith("-"):
                item = line.strip().lstrip("- ")
                if item.lower() != "none":
                    feedback.append(item)
        
        return feedback
