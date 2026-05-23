"""Identity-resolution rule behaviour."""

from ekg.graph.store import GraphStore
from ekg.mapping.mappers import IdentityResolver
from ekg.ontology.core import EKG, EntityType, Node, RelationType


def _seed():
    s = GraphStore()
    # SAP customer
    s.upsert_node(Node(EKG.uid(EKG.SAP, EntityType.CUSTOMER, "CUS-1"),
                       EntityType.CUSTOMER, EKG.SAP, "CUS-1", "Acme"))
    # Salesforce account that points at SAP via external id
    s.upsert_node(Node(EKG.uid(EKG.SALESFORCE, EntityType.CUSTOMER, "0011"),
                       EntityType.CUSTOMER, EKG.SALESFORCE, "0011", "Acme",
                       {"erp_customer_id": "CUS-1"}))
    # SAP & Arena parts share a name
    s.upsert_node(Node(EKG.uid(EKG.SAP, EntityType.PART, "MAT-1"),
                       EntityType.PART, EKG.SAP, "MAT-1", "Widget"))
    s.upsert_node(Node(EKG.uid(EKG.ARENA, EntityType.PART, "MAT-1"),
                       EntityType.PART, EKG.ARENA, "MAT-1", "Widget"))
    return s


def test_resolver_creates_same_as_edges():
    s = _seed()
    edges = IdentityResolver().link(s)
    assert any(e.type == RelationType.SAME_AS for e in edges)
    # Salesforce-to-SAP customer link
    sf = EKG.uid(EKG.SALESFORCE, EntityType.CUSTOMER, "0011")
    sap = EKG.uid(EKG.SAP, EntityType.CUSTOMER, "CUS-1")
    same = [e for e in s.edges(type=RelationType.SAME_AS)
            if {e.src, e.dst} == {sf, sap}]
    assert same
    assert "reason" in same[0].properties


def test_resolver_is_idempotent_per_pair():
    s = _seed()
    e1 = IdentityResolver().link(s)
    # second pass on the same store should not duplicate pairs
    e2 = IdentityResolver().link(s)
    seen = {tuple(sorted((e.src, e.dst))) for e in e1}
    new_keys = {tuple(sorted((e.src, e.dst))) for e in e2}
    # all "new" links from the second pass already exist
    assert new_keys <= seen
