"""Storage layer: upsert, edge integrity, query helpers."""

import pytest

from ekg.graph.store import GraphStore
from ekg.ontology.core import EntityType, Edge, Node, RelationType


def _mk_store():
    s = GraphStore()
    s.upsert_node(Node("a:Part:1", EntityType.PART, "a", "1", "Lens"))
    s.upsert_node(Node("b:Part:1", EntityType.PART, "b", "1", "Lens"))
    s.upsert_node(Node("a:Product:X", EntityType.PRODUCT, "a", "X", "Scope"))
    s.add_edge(Edge("a:Product:X", "a:Part:1", RelationType.CONTAINS, {"qty": 2}))
    return s


def test_upsert_idempotent_merges_properties():
    s = GraphStore()
    s.upsert_node(Node("x", EntityType.PART, "a", "1", "Lens", {"rev": "A"}))
    s.upsert_node(Node("x", EntityType.PART, "a", "1", "", {"color": "black"}))
    n = s.get_node("x")
    assert n.properties == {"rev": "A", "color": "black"}
    assert n.name == "Lens"  # name not blanked by second upsert


def test_edge_endpoints_must_exist():
    s = GraphStore()
    s.upsert_node(Node("a", EntityType.PART, "a", "1"))
    with pytest.raises(KeyError):
        s.add_edge(Edge("a", "missing", RelationType.CONTAINS))


def test_nodes_filter_by_type_and_system():
    s = _mk_store()
    parts = list(s.nodes(type=EntityType.PART))
    assert {n.uid for n in parts} == {"a:Part:1", "b:Part:1"}
    from_a = list(s.nodes(source_system="a"))
    assert {n.uid for n in from_a} == {"a:Part:1", "a:Product:X"}


def test_neighbors_directions():
    s = _mk_store()
    out = s.neighbors("a:Product:X", direction="out")
    assert {n.uid for _, n in out} == {"a:Part:1"}
    inc = s.neighbors("a:Part:1", direction="in")
    assert {n.uid for _, n in inc} == {"a:Product:X"}


def test_stats_counts():
    s = _mk_store()
    st = s.stats()
    assert st["nodes"] == 3
    assert st["edges"] == 1
    assert st["edges_by_type"]["contains"] == 1


def test_roundtrip_json(tmp_path):
    s = _mk_store()
    p = tmp_path / "g.json"
    s.save_json(p)
    s2 = GraphStore()
    s2.load_json(p)
    assert s2.stats()["nodes"] == 3
    assert s2.stats()["edges"] == 1


def test_to_rdf_minimum_triples():
    s = _mk_store()
    g = s.to_rdf()
    # 3 nodes × at least (type + sourceSystem + nativeId) = 9 triples, plus edge.
    assert len(g) >= 9
