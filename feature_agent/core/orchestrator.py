"""Orchestrator for agent execution and flow control."""
from __future__ import annotations
from typing import TYPE_CHECKING

from .models import AgentType, AgentContext, AgentResult, ArtifactType
from .state import StateManager

if TYPE_CHECKING:
    from ..backends.base import Backend
    from ..agents.base import BaseAgent


# Agent -> Artifact type mapping
AGENT_ARTIFACT_MAP: dict[AgentType, ArtifactType] = {
    AgentType.SPEC: ArtifactType.SPEC,
    AgentType.PLAN: ArtifactType.PLAN,
    AgentType.CODE: ArtifactType.DIFF,
    AgentType.TEST: ArtifactType.TEST_RESULT,
    AgentType.REVIEW: ArtifactType.REVIEW,
}

# Default pipeline order
DEFAULT_PIPELINE = [AgentType.SPEC, AgentType.PLAN, AgentType.CODE, AgentType.TEST, AgentType.REVIEW]


class Orchestrator:
    """Manages agent execution flow with iteration and sub-agent invocation."""
    
    def __init__(
        self,
        backend: Backend,
        state: StateManager,
        max_iterations: int = 3,
    ):
        self.backend = backend
        self.state = state
        self.max_iterations = max_iterations
        self._agents: dict[AgentType, BaseAgent] = {}
        self._execution_stack: list[AgentType] = []  # Track invocation depth

    def register_agent(self, agent_type: AgentType, agent: BaseAgent) -> None:
        self._agents[agent_type] = agent

    def run(
        self,
        prompt: str,
        stages: list[AgentType] | None = None,
        resume_session: str | None = None,
    ) -> list[AgentResult]:
        """Run the pipeline with specified stages."""
        if resume_session:
            if not self.state.load_session(resume_session):
                raise ValueError(f"Session {resume_session} not found")
        else:
            self.state.init_session(prompt)

        stages = stages or DEFAULT_PIPELINE
        results: list[AgentResult] = []

        for agent_type in stages:
            result = self._run_agent(agent_type, prompt)
            results.append(result)
            if not result.success:
                break
            # Handle sub-agent invocation request
            if result.invoke_next and result.invoke_next not in self._execution_stack:
                sub_result = self._run_agent(result.invoke_next, prompt)
                results.append(sub_result)

        return results

    def run_single(self, agent_type: AgentType, prompt: str) -> AgentResult:
        """Run a single agent."""
        if not self.state.session_dir.exists():
            self.state.init_session(prompt)
        return self._run_agent(agent_type, prompt)

    def _run_agent(self, agent_type: AgentType, prompt: str) -> AgentResult:
        """Execute single agent with iteration support."""
        if agent_type not in self._agents:
            return AgentResult(success=False, error=f"Agent {agent_type} not registered")

        self._execution_stack.append(agent_type)
        agent = self._agents[agent_type]
        
        try:
            for iteration in range(self.max_iterations):
                context = AgentContext(
                    prompt=prompt,
                    artifacts=self.state.get_all_artifacts(),
                    iteration=iteration,
                )
                
                result = agent.execute(context, self.backend)
                
                if result.artifact:
                    self.state.save_artifact(result.artifact)
                
                if not result.needs_iteration or not result.success:
                    return result
                    
            return result  # Return last result after max iterations
        finally:
            self._execution_stack.pop()

    def iterate(self, agent_type: AgentType, feedback: str) -> AgentResult:
        """Re-run agent with feedback from review."""
        prompt = f"Previous feedback:\n{feedback}\n\nPlease address the above."
        return self._run_agent(agent_type, prompt)
