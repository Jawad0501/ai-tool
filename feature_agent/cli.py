"""CLI entry point for feature-agent."""
from __future__ import annotations
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .core.models import AgentType
from .core.state import StateManager
from .core.orchestrator import Orchestrator, DEFAULT_PIPELINE
from .backends import OpencodeBackend, ClaudeBackend, CodexBackend, Backend
from .agents import SpecAgent, PlanAgent, CodeAgent, TestAgent, ReviewAgent

app = typer.Typer(
    name="feature-agent",
    help="Agentic CLI for feature development with sub-agent orchestration",
    no_args_is_help=True,
)
console = Console()

BACKENDS = {
    "opencode": OpencodeBackend,
    "claude": ClaudeBackend,
    "codex": CodexBackend,
}

AGENTS = {
    AgentType.SPEC: SpecAgent,
    AgentType.PLAN: PlanAgent,
    AgentType.CODE: CodeAgent,
    AgentType.TEST: TestAgent,
    AgentType.REVIEW: ReviewAgent,
}


def get_backend(name: str) -> Backend:
    """Get backend by name, with availability check."""
    if name not in BACKENDS:
        raise typer.BadParameter(f"Unknown backend: {name}. Choose from: {list(BACKENDS.keys())}")
    backend = BACKENDS[name]()
    if not backend.is_available():
        console.print(f"[yellow]Warning: {name} CLI not found in PATH[/yellow]")
    return backend


def parse_stages(stages: str | None) -> list[AgentType]:
    """Parse comma-separated stages into AgentType list."""
    if not stages:
        return list(DEFAULT_PIPELINE)
    return [AgentType(s.strip()) for s in stages.split(",")]


@app.command()
def run(
    prompt: str = typer.Argument(..., help="Feature description or request"),
    backend: str = typer.Option("opencode", "-b", "--backend", help="Backend CLI to use"),
    stages: Optional[str] = typer.Option(None, "-s", "--stages", help="Comma-separated stages: spec,plan,code,test,review"),
    resume: Optional[str] = typer.Option(None, "-r", "--resume", help="Resume session ID"),
    max_iterations: int = typer.Option(3, "--max-iter", help="Max iterations per agent"),
):
    """Run the feature agent pipeline."""
    state = StateManager()
    backend_instance = get_backend(backend)
    orchestrator = Orchestrator(backend_instance, state, max_iterations)
    
    # Register all agents
    for agent_type, agent_cls in AGENTS.items():
        orchestrator.register_agent(agent_type, agent_cls())
    
    stage_list = parse_stages(stages)
    console.print(Panel(f"[bold]Feature:[/bold] {prompt}\n[dim]Stages: {[s.value for s in stage_list]}[/dim]"))
    
    with console.status("[bold green]Running pipeline..."):
        results = orchestrator.run(prompt, stage_list, resume)
    
    # Display results
    for result in results:
        if result.success and result.artifact:
            console.print(f"\n[green]✓[/green] {result.artifact.type.value.upper()}")
            console.print(Panel(result.artifact.content[:500] + "..." if len(result.artifact.content) > 500 else result.artifact.content))
        elif not result.success:
            console.print(f"\n[red]✗[/red] Error: {result.error}")
    
    # Summary
    console.print(f"\n[bold]Session:[/bold] {state.session_id}")
    console.print(f"[bold]Artifacts:[/bold] {state.session_dir}")


@app.command()
def single(
    agent: str = typer.Argument(..., help="Agent to run: spec, plan, code, test, review"),
    prompt: str = typer.Argument(..., help="Prompt for the agent"),
    backend: str = typer.Option("opencode", "-b", "--backend", help="Backend CLI to use"),
    session: Optional[str] = typer.Option(None, "--session", help="Existing session to use"),
):
    """Run a single agent."""
    state = StateManager()
    if session:
        state.load_session(session)
    
    backend_instance = get_backend(backend)
    orchestrator = Orchestrator(backend_instance, state)
    
    agent_type = AgentType(agent)
    orchestrator.register_agent(agent_type, AGENTS[agent_type]())
    
    with console.status(f"[bold green]Running {agent}..."):
        result = orchestrator.run_single(agent_type, prompt)
    
    if result.success and result.artifact:
        console.print(Panel(result.artifact.content, title=f"[green]{agent.upper()}[/green]"))
    else:
        console.print(f"[red]Error:[/red] {result.error}")


@app.command()
def iterate(
    agent: str = typer.Argument(..., help="Agent to re-run"),
    feedback: str = typer.Argument(..., help="Feedback to address"),
    session: str = typer.Option(..., "--session", "-s", help="Session ID"),
    backend: str = typer.Option("opencode", "-b", "--backend"),
):
    """Re-run an agent with feedback."""
    state = StateManager()
    if not state.load_session(session):
        console.print(f"[red]Session not found:[/red] {session}")
        raise typer.Exit(1)
    
    backend_instance = get_backend(backend)
    orchestrator = Orchestrator(backend_instance, state)
    
    agent_type = AgentType(agent)
    orchestrator.register_agent(agent_type, AGENTS[agent_type]())
    
    with console.status(f"[bold green]Iterating {agent}..."):
        result = orchestrator.iterate(agent_type, feedback)
    
    if result.success and result.artifact:
        console.print(Panel(result.artifact.content, title=f"[green]{agent.upper()} (iteration)[/green]"))


@app.command()
def sessions():
    """List all sessions."""
    state = StateManager()
    all_sessions = state.list_sessions()
    
    if not all_sessions:
        console.print("[dim]No sessions found[/dim]")
        return
    
    table = Table(title="Sessions")
    table.add_column("ID", style="cyan")
    table.add_column("Prompt", max_width=50)
    table.add_column("Agents Run")
    
    for s in all_sessions[:10]:  # Last 10
        table.add_row(
            s.get("session_id", ""),
            s.get("prompt", "")[:50],
            ", ".join(s.get("agents_run", [])),
        )
    
    console.print(table)


@app.command()
def show(
    session: str = typer.Argument(..., help="Session ID"),
    artifact: Optional[str] = typer.Option(None, "-a", "--artifact", help="Specific artifact to show"),
):
    """Show session artifacts."""
    state = StateManager()
    if not state.load_session(session):
        console.print(f"[red]Session not found:[/red] {session}")
        raise typer.Exit(1)
    
    artifacts = state.get_all_artifacts()
    
    for a in artifacts:
        if artifact and a.type.value != artifact:
            continue
        console.print(Panel(
            a.content,
            title=f"[bold]{a.type.value.upper()}[/bold] [dim]({a.token_count} tokens)[/dim]",
        ))


@app.command()
def pr(
    session: str = typer.Argument(..., help="Session ID"),
    branch: str = typer.Option(None, "-b", "--branch", help="Branch name (default: feature/<session_id>)"),
):
    """Create PR/branch from session artifacts."""
    state = StateManager()
    if not state.load_session(session):
        console.print(f"[red]Session not found:[/red] {session}")
        raise typer.Exit(1)
    
    # Check if review approved
    review = state.get_artifact(ArtifactType.REVIEW)
    if review and not review.metadata.get("ready_for_pr"):
        console.print("[yellow]Warning: Review did not approve for PR[/yellow]")
        if not typer.confirm("Continue anyway?"):
            raise typer.Exit(0)
    
    # Stub: implement git operations
    branch_name = branch or f"feature/{session}"
    console.print(f"[bold]Creating branch:[/bold] {branch_name}")
    console.print("[dim]Stub: git checkout -b {branch_name}[/dim]")
    console.print("[dim]Stub: Apply diffs from artifacts[/dim]")
    console.print("[dim]Stub: git commit -m 'feat: <from spec>'[/dim]")
    
    # TODO: Implement actual git operations
    # - Create branch
    # - Apply diff artifact
    # - Commit with message from spec
    # - Optionally push and create PR


@app.command()
def backends():
    """List available backends and their status."""
    table = Table(title="Backends")
    table.add_column("Name")
    table.add_column("Status")
    
    for name, cls in BACKENDS.items():
        backend = cls()
        status = "[green]Available[/green]" if backend.is_available() else "[red]Not found[/red]"
        table.add_row(name, status)
    
    console.print(table)


# Import for pr command
from .core.models import ArtifactType

if __name__ == "__main__":
    app()
