# Feature Agent

Agentic CLI for feature development with sub-agent orchestration.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLI (typer)                             │
├─────────────────────────────────────────────────────────────────┤
│                       Orchestrator                              │
│  ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐   ┌────────┐           │
│  │spec │ → │plan │ → │code │ → │test │ → │ review │           │
│  └─────┘   └─────┘   └─────┘   └─────┘   └────────┘           │
│      ↑_________|_________|_________|_________↓  (iteration)    │
├─────────────────────────────────────────────────────────────────┤
│                    State Manager                                │
│              (artifacts/*.json sessions)                        │
├─────────────────────────────────────────────────────────────────┤
│                       Backends                                  │
│         ┌──────────┬────────┬─────────┐                        │
│         │ opencode │ claude │  codex  │                        │
│         └──────────┴────────┴─────────┘                        │
└─────────────────────────────────────────────────────────────────┘
```

## Install

```bash
pip install -e .
```

## Usage

```bash
# Full pipeline
feature-agent run "Add JWT authentication" --backend opencode

# Selective stages
feature-agent run "Add auth" -s spec,plan,code

# Single agent
feature-agent single spec "Add user login"

# Iterate with feedback
feature-agent iterate code "Use bcrypt instead of sha256" -s <session_id>

# View session
feature-agent show <session_id>

# Create PR from session
feature-agent pr <session_id>

# Check backends
feature-agent backends
```

## Sub-Agents

| Agent  | Input → Output | Purpose |
|--------|----------------|---------|
| spec   | prompt → spec.json | Convert request to specification |
| plan   | spec → plan.json | Create implementation plan |
| code   | plan → diff.json | Generate code changes |
| test   | code → test.json | Generate tests, validate |
| review | all → review.json | Final quality gate |

## Token Optimization

- Artifacts are summarized when context exceeds budget
- Each agent has focused system prompts
- Output format markers for reliable parsing
- Metadata extraction for downstream efficiency

## Stubs to Implement

1. **backends/*.py**: Adjust CLI invocation for actual tool interfaces
2. **cli.py `pr` command**: Implement git operations
3. **agents/base.py `summarize`**: Add LLM-based summarization
4. **Add tests**: pytest test suite
