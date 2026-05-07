"""Spec Agent - Converts user request into detailed specification."""
from __future__ import annotations

from ..core.models import AgentContext, AgentResult, AgentType, ArtifactType
from .base import BaseAgent


class SpecAgent(BaseAgent):
    """Generates feature specification from user prompt."""
    
    agent_type = AgentType.SPEC
    artifact_type = ArtifactType.SPEC
    
    system_prompt = """You are a specification writer. Convert the user's feature request into a clear, actionable spec.

Output a concise specification with:
1. GOAL: One sentence summary
2. REQUIREMENTS: Bullet list of functional requirements  
3. CONSTRAINTS: Technical constraints or limitations
4. ACCEPTANCE: How to verify the feature works

Be concise. No fluff. Focus on what, not how."""

    output_format = """
---OUTPUT---
# GOAL
<one sentence>

# REQUIREMENTS
- <requirement 1>
- <requirement 2>

# CONSTRAINTS  
- <constraint 1>

# ACCEPTANCE
- <criteria 1>
---END---
"""

    def _parse_response(self, output: str, context: AgentContext) -> AgentResult:
        content = self._extract_output(output)
        
        if not content or len(content) < 20:
            return AgentResult(success=False, error="Empty or invalid spec output")
        
        # Check for required sections
        required = ["GOAL", "REQUIREMENTS"]
        missing = [s for s in required if s not in content.upper()]
        if missing:
            return AgentResult(
                success=True,  # Partial success
                artifact=self._create_artifact(content, {"missing_sections": missing}),
                needs_iteration=True,
            )
        
        return AgentResult(
            success=True,
            artifact=self._create_artifact(content),
        )
