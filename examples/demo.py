"""End-to-end demo: build the federated KG and run cross-system queries."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ekg.connectors import (
    PTCArenaConnector,
    SAPS4HANAConnector,
    SalesforceConnector,
    ToolTrackConnector,
)
from ekg.federation.engine import FederationEngine
from ekg.ontology.core import EKG, EntityType


def main() -> None:
    console = Console()

    engine = FederationEngine([
        SAPS4HANAConnector(),
        PTCArenaConnector(),
        ToolTrackConnector(),
        SalesforceConnector(),
    ])
    engine.build()

    s = engine.stats()
    console.print(Panel.fit(
        f"[bold green]Knowledge graph built[/bold green]\n"
        f"nodes={s['nodes']}    edges={s['edges']}\n"
        f"systems: {', '.join(s['nodes_by_system'])}",
        title="EKG",
    ))

    # ----- Query 1: Cross-system traceability for a customer opportunity
    console.rule("[bold] Q1: Trace a CRM opportunity all the way to MES inspections")
    opp_uid = EKG.uid(EKG.SALESFORCE, EntityType.OPPORTUNITY, "0061O001")
    visited = engine.query.traverse(opp_uid, max_depth=6)
    for n in visited:
        console.print(f"  {n.source_system:>10}  {n.type.value:<28} {n.name}")

    # ----- Query 2: ISO 9001 8.5.1 evidence (production controls)
    console.rule("[bold] Q2: ISO 9001 8.5.1 — production controls evidence")
    for n in engine.query.compliance_evidence("iso9001:Clause:8.5.1"):
        console.print(f"  {n.source_system:>10}  {n.type.value:<20} {n.uid}")

    # ----- Query 3: Requirement → Function → LE → Part → Verification
    console.rule("[bold] Q3: Requirement traceability for REQ-STK-001 (resolution)")
    buckets = engine.query.trace_requirement_to_evidence(
        EKG.uid(EKG.ARENA, EntityType.REQUIREMENT, "REQ-STK-001")
    )
    t = Table()
    t.add_column("Bucket"); t.add_column("Items")
    for k, lst in buckets.items():
        t.add_row(k, "\n".join(f"{n.uid} — {n.name}" for n in lst) or "—")
    console.print(t)

    # ----- Query 4: Compliance roll-up
    console.rule("[bold] Q4: ISO clauses / processes covered (top of report)")
    report = engine.compliance_report()
    for k in list(sorted(report))[:8]:
        console.print(f"  {k}: {len(report[k])} records")


if __name__ == "__main__":
    main()
