"""Federation engine.

Bootstraps the ISO 9001 / ISO 15288 reference nodes, runs every
registered :class:`Connector`, links cross-system identities, and
exposes the resulting knowledge graph through :class:`GraphQuery`.
"""

from __future__ import annotations

from typing import Iterable

from ekg.connectors.base import Connector
from ekg.graph.query import GraphQuery
from ekg.graph.store import GraphStore
from ekg.mapping.mappers import IdentityResolver
from ekg.ontology.core import EntityType, Node
from ekg.ontology.iso9001 import ISO9001
from ekg.ontology.iso15288 import ISO15288


class FederationEngine:
    """One-stop façade for building and querying the enterprise KG."""

    def __init__(
        self,
        connectors: Iterable[Connector] | None = None,
        resolver: IdentityResolver | None = None,
    ) -> None:
        self.store = GraphStore()
        self.connectors: list[Connector] = list(connectors or [])
        self.resolver = resolver or IdentityResolver()
        self.query = GraphQuery(self.store)

    # ------------------------------------------------------------ bootstrap
    def seed_standards(self) -> None:
        """Insert ISO 9001 clause + ISO 15288 process nodes."""
        for clause in ISO9001.all():
            self.store.upsert_node(Node(
                uid=clause.uid,
                type=EntityType.ISO9001_CLAUSE,
                source_system="iso9001",
                native_id=clause.code,
                name=clause.title,
                properties={"description": clause.description, "parent": clause.parent},
            ))
        for proc in ISO15288.all():
            self.store.upsert_node(Node(
                uid=proc.uid,
                type=EntityType.ISO15288_PROCESS,
                source_system="iso15288",
                native_id=proc.code,
                name=proc.name,
                properties={"group": proc.group, "description": proc.description},
            ))

    # ------------------------------------------------------------ ingest
    def add_connector(self, connector: Connector) -> None:
        self.connectors.append(connector)

    def build(self) -> None:
        """Seed standards, run all connectors, then resolve cross-system IDs."""
        self.seed_standards()
        for c in self.connectors:
            nodes, edges = c.fetch()
            self.store.bulk_load(nodes, edges)
        self.resolver.link(self.store)

    # ------------------------------------------------------------ inspection
    def stats(self) -> dict:
        return self.store.stats()

    def compliance_report(self) -> dict[str, list[str]]:
        """For every ISO clause/process, list the EKG records linked to it."""
        report: dict[str, list[str]] = {}
        for n in self.store.nodes(type=EntityType.ISO9001_CLAUSE):
            evidence = self.query.compliance_evidence(n.uid)
            if evidence:
                report[f"ISO9001 {n.native_id} — {n.name}"] = [e.uid for e in evidence]
        for n in self.store.nodes(type=EntityType.ISO15288_PROCESS):
            evidence = self.query.compliance_evidence(n.uid)
            if evidence:
                report[f"ISO15288 {n.native_id} — {n.name}"] = [e.uid for e in evidence]
        return report
