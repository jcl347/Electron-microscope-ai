"""Cross-system identity resolution.

After every connector has loaded its records, the same business entity
may exist in two or more source systems (a Salesforce Account *and* an
SAP customer for the same company; an SAP material *and* an Arena part
for the same physical part). The resolver creates ``sameAs`` edges
between them so federated queries can hop transparently.

Resolution rules are intentionally pluggable: each rule is a callable
that returns an iterable of ``(uid_a, uid_b)`` pairs.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from ekg.graph.store import GraphStore
from ekg.ontology.core import EKG, Edge, EntityType, Node, RelationType


ResolutionRule = Callable[[GraphStore], Iterable[tuple[str, str, str]]]


def _by_explicit_external_id(store: GraphStore) -> Iterable[tuple[str, str, str]]:
    """Salesforce stores ``ERP_Customer_Id__c`` -> SAP KUNNR."""
    for n in store.nodes(type=EntityType.CUSTOMER, source_system=EKG.SALESFORCE):
        erp_id = n.properties.get("erp_customer_id")
        if not erp_id:
            continue
        target = EKG.uid(EKG.SAP, EntityType.CUSTOMER, erp_id)
        if store.get_node(target):
            yield (n.uid, target, "salesforce.ERP_Customer_Id__c==SAP.KUNNR")


def _parts_by_name(store: GraphStore) -> Iterable[tuple[str, str, str]]:
    """SAP material name == Arena part name."""
    sap_parts = {n.name.strip().lower(): n.uid for n in store.nodes(type=EntityType.PART, source_system=EKG.SAP) if n.name}
    for n in store.nodes(type=EntityType.PART, source_system=EKG.ARENA):
        key = (n.name or "").strip().lower()
        if not key:
            continue
        match = sap_parts.get(key)
        if match and match != n.uid:
            yield (n.uid, match, "arena.name==sap.MAKTX")


def _arena_native_id_matches_sap_matnr(store: GraphStore) -> Iterable[tuple[str, str, str]]:
    """Arena item number == SAP MATNR convention (shared part-number scheme)."""
    sap_ids = {n.native_id: n.uid for n in store.nodes(type=EntityType.PART, source_system=EKG.SAP)}
    for n in store.nodes(type=EntityType.PART, source_system=EKG.ARENA):
        match = sap_ids.get(n.native_id)
        if match and match != n.uid:
            yield (n.uid, match, "arena.number==sap.MATNR")


DEFAULT_RULES: list[ResolutionRule] = [
    _by_explicit_external_id,
    _arena_native_id_matches_sap_matnr,
    _parts_by_name,
]


class IdentityResolver:
    """Applies resolution rules and writes ``sameAs`` edges into the store."""

    def __init__(self, rules: list[ResolutionRule] | None = None) -> None:
        self.rules = list(rules) if rules else list(DEFAULT_RULES)

    def link(self, store: GraphStore) -> list[Edge]:
        new_edges: list[Edge] = []
        seen: set[tuple[str, str]] = set()
        for rule in self.rules:
            for a, b, reason in rule(store):
                key = tuple(sorted((a, b)))
                if key in seen:
                    continue
                seen.add(key)
                edge = Edge(a, b, RelationType.SAME_AS, {"reason": reason})
                store.add_edge(edge)
                new_edges.append(edge)
        return new_edges
