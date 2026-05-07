"""State management for artifact persistence and session tracking."""
from __future__ import annotations
from pathlib import Path
from datetime import datetime
import json

from .models import Artifact, ArtifactType, AgentType


class StateManager:
    """Manages artifacts and session state on disk."""
    
    def __init__(self, workspace: Path | None = None):
        self.workspace = workspace or Path.cwd()
        self.artifacts_dir = self.workspace / "artifacts"
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir = self.artifacts_dir / self.session_id
        self._artifacts: dict[ArtifactType, Artifact] = {}

    def init_session(self, prompt: str) -> None:
        """Initialize a new session."""
        self.session_dir.mkdir(parents=True, exist_ok=True)
        (self.session_dir / "prompt.txt").write_text(prompt)
        (self.session_dir / "state.json").write_text(json.dumps({
            "session_id": self.session_id,
            "prompt": prompt,
            "started_at": datetime.now().isoformat(),
            "agents_run": [],
        }))

    def save_artifact(self, artifact: Artifact) -> Path:
        """Save artifact to disk."""
        self._artifacts[artifact.type] = artifact
        path = self.session_dir / f"{artifact.type.value}.json"
        artifact.to_file(path)
        self._update_state("agents_run", artifact.type.value)
        return path

    def get_artifact(self, artifact_type: ArtifactType) -> Artifact | None:
        """Retrieve artifact from memory or disk."""
        if artifact_type in self._artifacts:
            return self._artifacts[artifact_type]
        path = self.session_dir / f"{artifact_type.value}.json"
        if path.exists():
            artifact = Artifact.from_file(path)
            self._artifacts[artifact_type] = artifact
            return artifact
        return None

    def get_all_artifacts(self) -> list[Artifact]:
        """Get all artifacts in execution order."""
        order = [ArtifactType.SPEC, ArtifactType.PLAN, ArtifactType.DIFF, 
                 ArtifactType.TEST_RESULT, ArtifactType.REVIEW]
        return [a for t in order if (a := self.get_artifact(t))]

    def load_session(self, session_id: str) -> bool:
        """Load existing session."""
        session_dir = self.artifacts_dir / session_id
        if not session_dir.exists():
            return False
        self.session_id = session_id
        self.session_dir = session_dir
        return True

    def list_sessions(self) -> list[dict]:
        """List all sessions."""
        sessions = []
        if not self.artifacts_dir.exists():
            return sessions
        for d in sorted(self.artifacts_dir.iterdir(), reverse=True):
            if d.is_dir() and (d / "state.json").exists():
                state = json.loads((d / "state.json").read_text())
                sessions.append(state)
        return sessions

    def _update_state(self, key: str, value: str) -> None:
        state_file = self.session_dir / "state.json"
        state = json.loads(state_file.read_text())
        if key not in state:
            state[key] = []
        if isinstance(state[key], list):
            state[key].append(value)
        state_file.write_text(json.dumps(state, indent=2))
