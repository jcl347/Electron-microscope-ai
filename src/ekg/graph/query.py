"""High-level graph queries used by the federation engine and demo.

These are deliberately simple traversal helpers — when richer pattern
matching is needed the underlying :class:`GraphStore.to_rdf` can be used
to issue SPARQL queries.
"""

from __future__ import annotations

from collections import deque
from typing import Callable

from ekg.graph.store import GraphStore
from ekg.ontology.core import EntityType, Node, RelationType


class GraphQuery:
    def __init__(self, store: GraphStore) -> None:
        self.store = store

    # ---------------------------------------------------------------- basic
    def find_by_native_id(self, system: str, entity_type: EntityType, native_id: str) -> Node | None:
        for n in self.store.nodes(type=entity_type, source_system=system):
            if n.native_id == native_id:
                return n
        return None

    def find_by_name(self, name: str, entity_type: EntityType | None = None) -> list[Node]:
        return [n for n in self.store.nodes(type=entity_type) if n.name == name]

    # ---------------------------------------------------------------- traversal
    def traverse(
        self,
        start: str,
        max_depth: int = 4,
        allow: set[RelationType] | None = None,
        predicate: Callable[[Node], bool] | None = None,
    ) -> list[Node]:
        """Breadth-first traversal returning nodes that match ``predicate``."""
        seen: set[str] = {start}
        frontier: deque[tuple[str, int]] = deque([(start, 0)])
        result: list[Node] = []
        while frontier:
            uid, d = frontier.popleft()
            if d > max_depth:
                continue
            for edge, node in self.store.neighbors(uid, direction="both"):
                if allow and edge.type not in allow:
                    continue
                if node.uid in seen:
                    continue
                seen.add(node.uid)
                if predicate is None or predicate(node):
                    result.append(node)
                frontier.append((node.uid, d + 1))
        return result

    def path(self, src: str, dst: str, max_depth: int = 6) -> list[str] | None:
        """Shortest typed path between two UIDs, or None if unreachable."""
        if src == dst:
            return [src]
        parents: dict[str, str] = {src: ""}
        frontier: deque[tuple[str, int]] = deque([(src, 0)])
        while frontier:
            uid, d = frontier.popleft()
            if d >= max_depth:
                continue
            for _, node in self.store.neighbors(uid, direction="both"):
                if node.uid in parents:
                    continue
                parents[node.uid] = uid
                if node.uid == dst:
                    path = [dst]
                    cur = uid
                    while cur:
                        path.append(cur)
                        cur = parents[cur]
                    return list(reversed(path))
                frontier.append((node.uid, d + 1))
        return None

    # ---------------------------------------------------------------- compliance
    def compliance_evidence(
        self, clause_or_process_uid: str, max_depth: int = 5
    ) -> list[Node]:
        """All records that ``evidences`` / ``implements`` the given clause."""
        result: list[Node] = []
        seen: set[str] = set()
        for edge, node in self.store.neighbors(clause_or_process_uid, direction="in"):
            if edge.type in {RelationType.EVIDENCES, RelationType.IMPLEMENTS, RelationType.GOVERNED_BY}:
                if node.uid not in seen:
                    seen.add(node.uid)
                    result.append(node)
        return result

    def trace_requirement_to_evidence(self, requirement_uid: str) -> dict[str, list[Node]]:
        """Walks Requirement -> Function -> LogicalElement/Part -> Verification.

        Returns a bucketed view useful for ISO 15288 traceability reports.
        """
        buckets: dict[str, list[Node]] = {
            "functions": [],
            "logical_elements": [],
            "parts": [],
            "verifications": [],
            "validations": [],
            "certifications": [],
        }
        for edge, node in self.store.neighbors(requirement_uid, direction="in"):
            if edge.type == RelationType.SATISFIES and node.type == EntityType.FUNCTION:
                buckets["functions"].append(node)
            if edge.type == RelationType.VERIFIES and node.type == EntityType.VERIFICATION_EVENT:
                buckets["verifications"].append(node)
            if edge.type == RelationType.VALIDATES and node.type == EntityType.VALIDATION_EVENT:
                buckets["validations"].append(node)
        # second hop: functions -> logical elements -> parts
        for fn in list(buckets["functions"]):
            for edge, node in self.store.neighbors(fn.uid, direction="in"):
                if edge.type == RelationType.REALIZES and node.type == EntityType.LOGICAL_ELEMENT:
                    buckets["logical_elements"].append(node)
            for edge, node in self.store.neighbors(fn.uid, direction="out"):
                if edge.type == RelationType.ALLOCATED_TO and node.type == EntityType.PART:
                    buckets["parts"].append(node)
        for le in list(buckets["logical_elements"]):
            for edge, node in self.store.neighbors(le.uid, direction="out"):
                if edge.type == RelationType.ALLOCATED_TO and node.type == EntityType.PART:
                    buckets["parts"].append(node)
        for part in list(buckets["parts"]):
            for edge, node in self.store.neighbors(part.uid, direction="in"):
                if edge.type == RelationType.CERTIFIES and node.type == EntityType.CERTIFICATION_EVENT:
                    buckets["certifications"].append(node)
        # dedupe
        for k, lst in buckets.items():
            uniq: dict[str, Node] = {}
            for n in lst:
                uniq[n.uid] = n
            buckets[k] = list(uniq.values())
        return buckets
