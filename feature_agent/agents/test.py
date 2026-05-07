"""Test Agent - Generates and validates tests for code changes."""
from __future__ import annotations

from ..core.models import AgentContext, AgentResult, AgentType, ArtifactType
from .base import BaseAgent


class TestAgent(BaseAgent):
    """Generates tests and validates implementation."""
    
    agent_type = AgentType.TEST
    artifact_type = ArtifactType.TEST_RESULT
    
    system_prompt = """You are a test engineer. Generate tests for the implemented changes.

Output:
1. TEST_CODE: Test file contents (pytest format preferred)
2. VALIDATION: List of checks performed
3. ISSUES: Any problems found (or "None")

Focus on edge cases and error conditions. Keep tests minimal but thorough."""

    output_format = """
---OUTPUT---
# TEST_CODE
```python
# test_feature.py
def test_main_functionality():
    ...

def test_edge_case():
    ...
```

# VALIDATION
- <what was checked>

# ISSUES
- <issue or "None">
---END---
"""

    def _parse_response(self, output: str, context: AgentContext) -> AgentResult:
        content = self._extract_output(output)
        
        # Check for issues that need code iteration
        issues = self._extract_issues(content)
        
        if issues and issues != ["None"]:
            return AgentResult(
                success=True,  # Test ran, but found issues
                artifact=self._create_artifact(content, {"issues": issues}),
                invoke_next=AgentType.CODE,  # Request code fix
                needs_iteration=True,
            )
        
        return AgentResult(
            success=True,
            artifact=self._create_artifact(content, {"issues": []}),
        )

    def _extract_issues(self, content: str) -> list[str]:
        """Extract issues from test output."""
        issues = []
        in_issues = False
        
        for line in content.split("\n"):
            if "# ISSUES" in line.upper():
                in_issues = True
                continue
            if in_issues and line.startswith("#"):
                break
            if in_issues and line.strip().startswith("-"):
                issue = line.strip().lstrip("- ")
                if issue.lower() != "none":
                    issues.append(issue)
        
        return issues
