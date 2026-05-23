"""In-memory graph store backed by networkx.

The store is intentionally generic: nodes and edges carry semantic types
from :mod:`ekg.ontology.core`, so the same backend handles MES, ERP, PLM,
CRM and ISO-standard concepts uniformly. Swap in Neo4j/Memgraph/RDFlib
later by reimplementing the same public surface.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

import networkx as nx

from ekg.ontology.core import EntityType, Edge, Node, RelationType


class GraphStore:
    """Typed multi-graph store keyed by stable EKG node UIDs."""

    def __init__(self) -> None:
        self._g: nx.MultiDiGraph = nx.MultiDiGraph()

    # ---------------------------------------------------------------- nodes
    def upsert_node(self, node: Node) -> None:
        existing = self._g.nodes.get(node.uid)
        if existing is None:
            self._g.add_node(
                node.uid,
                type=node.type.value,
                source_system=node.source_system,
                native_id=node.native_id,
                name=node.name,
                properties=dict(node.properties),
            )
        else:
            # merge properties; never silently change canonical type
            existing["properties"].update(node.properties)
            if node.name and not existing.get("name"):
                existing["name"] = node.name

    def get_node(self, uid: str) -> Node | None:
        d = self._g.nodes.get(uid)
        if d is None:
            return None
        return Node(
            uid=uid,
            type=EntityType(d["type"]),
            source_system=d["source_system"],
            native_id=d["native_id"],
            name=d.get("name", ""),
            properties=dict(d.get("properties", {})),
        )

    def nodes(self, type: EntityType | None = None, source_system: str | None = None) -> Iterator[Node]:
        for uid, attrs in self._g.nodes(data=True):
            if type and attrs["type"] != type.value:
                continue
            if source_system and attrs["source_system"] != source_system:
                continue
            yield Node(
                uid=uid,
                type=EntityType(attrs["type"]),
                source_system=attrs["source_system"],
                native_id=attrs["native_id"],
                name=attrs.get("name", ""),
                properties=dict(attrs.get("properties", {})),
            )

    # ---------------------------------------------------------------- edges
    def add_edge(self, edge: Edge) -> None:
        if edge.src not in self._g.nodes or edge.dst not in self._g.nodes:
            raise KeyError(f"Edge endpoints missing: {edge.src} -> {edge.dst}")
        self._g.add_edge(edge.src, edge.dst, key=edge.type.value, type=edge.type.value, **edge.properties)

    def edges(
        self,
        src: str | None = None,
        dst: str | None = None,
        type: RelationType | None = None,
    ) -> Iterator[Edge]:
        for u, v, k, data in self._g.edges(keys=True, data=True):
            if src and u != src:
                continue
            if dst and v != dst:
                continue
            if type and k != type.value:
                continue
            props = {pk: pv for pk, pv in data.items() if pk != "type"}
            yield Edge(src=u, dst=v, type=RelationType(k), properties=props)

    def neighbors(
        self, uid: str, type: RelationType | None = None, direction: str = "out"
    ) -> list[tuple[Edge, Node]]:
        out: list[tuple[Edge, Node]] = []
        if direction in ("out", "both"):
            for _, v, k, data in self._g.out_edges(uid, keys=True, data=True):
                if type and k != type.value:
                    continue
                node = self.get_node(v)
                if node:
                    out.append((Edge(uid, v, RelationType(k), {pk: pv for pk, pv in data.items() if pk != "type"}), node))
        if direction in ("in", "both"):
            for u, _, k, data in self._g.in_edges(uid, keys=True, data=True):
                if type and k != type.value:
                    continue
                node = self.get_node(u)
                if node:
                    out.append((Edge(u, uid, RelationType(k), {pk: pv for pk, pv in data.items() if pk != "type"}), node))
        return out

    # ---------------------------------------------------------------- stats
    def stats(self) -> dict[str, Any]:
        by_type: dict[str, int] = {}
        by_system: dict[str, int] = {}
        for _, attrs in self._g.nodes(data=True):
            by_type[attrs["type"]] = by_type.get(attrs["type"], 0) + 1
            by_system[attrs["source_system"]] = by_system.get(attrs["source_system"], 0) + 1
        rel_counts: dict[str, int] = {}
        for _, _, k in self._g.edges(keys=True):
            rel_counts[k] = rel_counts.get(k, 0) + 1
        return {
            "nodes": self._g.number_of_nodes(),
            "edges": self._g.number_of_edges(),
            "nodes_by_type": dict(sorted(by_type.items())),
            "nodes_by_system": dict(sorted(by_system.items())),
            "edges_by_type": dict(sorted(rel_counts.items())),
        }

    # ---------------------------------------------------------------- I/O
    def to_dict(self) -> dict[str, Any]:
        nodes = [
            {"uid": uid, **{k: v for k, v in attrs.items()}}
            for uid, attrs in self._g.nodes(data=True)
        ]
        edges = [
            {"src": u, "dst": v, "type": k, "properties": {pk: pv for pk, pv in d.items() if pk != "type"}}
            for u, v, k, d in self._g.edges(keys=True, data=True)
        ]
        return {"nodes": nodes, "edges": edges}

    def save_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), default=str, indent=2))

    def load_json(self, path: str | Path) -> None:
        data = json.loads(Path(path).read_text())
        for n in data["nodes"]:
            self.upsert_node(
                Node(
                    uid=n["uid"],
                    type=EntityType(n["type"]),
                    source_system=n["source_system"],
                    native_id=n["native_id"],
                    name=n.get("name", ""),
                    properties=n.get("properties", {}),
                )
            )
        for e in data["edges"]:
            self.add_edge(Edge(e["src"], e["dst"], RelationType(e["type"]), e.get("properties", {})))

    def to_rdf(self):
        """Materialize the graph as RDF for SPARQL-style federation.

        Imported lazily so ``rdflib`` stays optional for users that only
        want the networkx view.
        """
        from rdflib import Graph as RDFGraph, Literal, Namespace, URIRef
        from rdflib.namespace import RDF, RDFS

        EKG_NS = Namespace("https://ekg.enterprise/ontology#")
        g = RDFGraph()
        g.bind("ekg", EKG_NS)

        def uri(uid: str) -> URIRef:
            return URIRef(f"https://ekg.enterprise/resource/{uid.replace(':', '/')}")

        for uid, attrs in self._g.nodes(data=True):
            n = uri(uid)
            g.add((n, RDF.type, EKG_NS[attrs["type"]]))
            g.add((n, EKG_NS.sourceSystem, Literal(attrs["source_system"])))
            g.add((n, EKG_NS.nativeId, Literal(attrs["native_id"])))
            if attrs.get("name"):
                g.add((n, RDFS.label, Literal(attrs["name"])))
            for k, v in (attrs.get("properties") or {}).items():
                g.add((n, EKG_NS[f"p_{k}"], Literal(v)))
        for u, v, k in self._g.edges(keys=True):
            g.add((uri(u), EKG_NS[k], uri(v)))
        return g

    # ---------------------------------------------------------------- bulk
    def bulk_load(self, nodes: Iterable[Node], edges: Iterable[Edge]) -> None:
        for n in nodes:
            self.upsert_node(n)
        for e in edges:
            self.add_edge(e)
