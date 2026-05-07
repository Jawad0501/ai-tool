"""Code Agent - Implements changes based on plan."""
from __future__ import annotations

from ..core.models import AgentContext, AgentResult, AgentType, ArtifactType
from .base import BaseAgent


class CodeAgent(BaseAgent):
    """Generates code changes from plan."""
    
    agent_type = AgentType.CODE
    artifact_type = ArtifactType.DIFF
    
    system_prompt = """You are a code implementation agent. Implement the planned changes.

Output unified diff format for each file change:
- Use proper diff headers (--- a/path, +++ b/path)
- Include enough context lines for clean patching
- For new files, use /dev/null as source

Focus on clean, minimal code. No unnecessary comments."""

    output_format = """
---OUTPUT---
```diff
--- a/path/to/file.py
+++ b/path/to/file.py
@@ -1,5 +1,7 @@
 existing line
+new line
 existing line
```
---END---
"""

    def _build_prompt(self, context: AgentContext) -> str:
        """Include file list from plan in prompt."""
        base = super()._build_prompt(context)
        
        # Find plan artifact for targeted context
        for artifact in context.artifacts:
            if artifact.type == ArtifactType.PLAN:
                files = artifact.metadata.get("files", [])
                if files:
                    base = f"Files to modify: {', '.join(files)}\n\n{base}"
                break
        
        return base

    def _parse_response(self, output: str, context: AgentContext) -> AgentResult:
        content = self._extract_output(output)
        
        # Validate diff format
        if not self._is_valid_diff(content):
            return AgentResult(
                success=False,
                error="Invalid diff format",
                needs_iteration=True,
            )
        
        # Extract changed files for metadata
        files = self._extract_changed_files(content)
        
        return AgentResult(
            success=True,
            artifact=self._create_artifact(content, {"files_changed": files}),
        )

    def _is_valid_diff(self, content: str) -> bool:
        """Basic validation of diff format."""
        if not content:
            return False
        # Must have at least one diff header or be a new file
        return "+++" in content or "---" in content or "new file" in content.lower()

    def _extract_changed_files(self, content: str) -> list[str]:
        """Extract file paths from diff."""
        files = []
        for line in content.split("\n"):
            if line.startswith("+++ b/"):
                files.append(line[6:].strip())
            elif line.startswith("+++ ") and not line.startswith("+++ /dev/null"):
                files.append(line[4:].strip())
        return files
