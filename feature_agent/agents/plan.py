"""Plan Agent - Creates implementation plan from specification."""
from __future__ import annotations
import json

from ..core.models import AgentContext, AgentResult, AgentType, ArtifactType
from .base import BaseAgent


class PlanAgent(BaseAgent):
    """Generates implementation plan from spec."""
    
    agent_type = AgentType.PLAN
    artifact_type = ArtifactType.PLAN
    
    system_prompt = """You are a technical planner. Create an implementation plan from the specification.

Output a structured plan with:
1. FILES: List of files to create/modify
2. STEPS: Ordered implementation steps
3. DEPENDENCIES: External packages needed (if any)

Be specific about file paths and changes. Keep it minimal."""

    output_format = """
---OUTPUT---
# FILES
- path/to/file.py: <brief description of changes>

# STEPS  
1. <specific step>
2. <specific step>

# DEPENDENCIES
- <package>: <why needed>
---END---
"""

    def _parse_response(self, output: str, context: AgentContext) -> AgentResult:
        content = self._extract_output(output)
        
        if not content or "FILES" not in content.upper():
            # No spec? Request spec agent
            return AgentResult(
                success=False,
                error="Cannot plan without files section",
                invoke_next=AgentType.SPEC if not context.artifacts else None,
            )
        
        # Extract structured data for downstream agents
        metadata = self._extract_plan_metadata(content)
        
        return AgentResult(
            success=True,
            artifact=self._create_artifact(content, metadata),
        )

    def _extract_plan_metadata(self, content: str) -> dict:
        """Extract files and steps into structured format."""
        metadata = {"files": [], "steps": []}
        
        lines = content.split("\n")
        section = None
        
        for line in lines:
            line = line.strip()
            if "# FILES" in line.upper():
                section = "files"
            elif "# STEPS" in line.upper():
                section = "steps"
            elif "# DEPENDENCIES" in line.upper():
                section = "deps"
            elif line.startswith("-") and section == "files":
                # Extract file path
                path = line.lstrip("- ").split(":")[0].strip()
                if path:
                    metadata["files"].append(path)
            elif line and line[0].isdigit() and section == "steps":
                metadata["steps"].append(line)
        
        return metadata
