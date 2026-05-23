"""Command-line interface for the Enterprise Knowledge Graph."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ekg.connectors import (
    PTCArenaConnector,
    SAPS4HANAConnector,
    SalesforceConnector,
    ToolTrackConnector,
)
from ekg.federation.engine import FederationEngine
from ekg.ontology.core import EntityType


app = typer.Typer(add_completion=False, help="Enterprise Knowledge Graph CLI")
console = Console()


def _build_engine() -> FederationEngine:
    engine = FederationEngine([
        SAPS4HANAConnector(),
        PTCArenaConnector(),
        ToolTrackConnector(),
        SalesforceConnector(),
    ])
    engine.build()
    return engine


@app.command()
def stats() -> None:
    """Print node/edge counts for the federated graph."""
    engine = _build_engine()
    s = engine.stats()
    console.print(f"[bold]Total nodes:[/bold] {s['nodes']}    [bold]edges:[/bold] {s['edges']}")
    t = Table(title="Nodes by source system")
    t.add_column("System"); t.add_column("Count", justify="right")
    for k, v in s["nodes_by_system"].items():
        t.add_row(k, str(v))
    console.print(t)
    t = Table(title="Nodes by entity type")
    t.add_column("Type"); t.add_column("Count", justify="right")
    for k, v in s["nodes_by_type"].items():
        t.add_row(k, str(v))
    console.print(t)


@app.command()
def compliance() -> None:
    """Show which ISO clauses/processes have linked records."""
    engine = _build_engine()
    report = engine.compliance_report()
    t = Table(title="ISO 9001 / ISO 15288 evidence map")
    t.add_column("Clause / Process")
    t.add_column("Linked records", justify="right")
    t.add_column("Examples")
    for k, v in sorted(report.items()):
        t.add_row(k, str(len(v)), ", ".join(v[:2]))
    console.print(t)


@app.command()
def trace(requirement_uid: str) -> None:
    """Trace a requirement to its functions, parts and verification events."""
    engine = _build_engine()
    buckets = engine.query.trace_requirement_to_evidence(requirement_uid)
    for k, nodes in buckets.items():
        console.print(f"[bold]{k}[/bold] ({len(nodes)})")
        for n in nodes:
            console.print(f"  • {n.uid} — {n.name}")


@app.command()
def export(out: Path = Path("graph.json")) -> None:
    """Dump the whole graph to JSON."""
    engine = _build_engine()
    engine.store.save_json(out)
    console.print(f"[green]wrote[/green] {out} ({out.stat().st_size} bytes)")


@app.command()
def neighbors(uid: str) -> None:
    """Show all neighbors of a node (both directions)."""
    engine = _build_engine()
    for edge, node in engine.store.neighbors(uid, direction="both"):
        direction = "→" if edge.src == uid else "←"
        other = node
        console.print(f"  {direction} [{edge.type.value}] {other.uid} ({other.name})")


if __name__ == "__main__":
    app()
