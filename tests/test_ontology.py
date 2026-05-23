"""Ontology shape: every requested node type & ISO standard is wired in."""

from ekg.ontology.core import EntityType, RelationType
from ekg.ontology.iso9001 import ISO9001
from ekg.ontology.iso15288 import ISO15288


REQUIRED_NODE_TYPES = {
    "Requirement",
    "Function",
    "LogicalElement",
    "Part",
    "VerificationEvent",
    "CertificationEvent",
    "ManufacturingStep",
    "ProductDevelopmentProcess",
}


def test_required_entity_types_present():
    values = {e.value for e in EntityType}
    missing = REQUIRED_NODE_TYPES - values
    assert not missing, f"missing required types: {missing}"


def test_se_relations_present():
    values = {r.value for r in RelationType}
    for r in ("realizes", "allocatedTo", "satisfies", "verifies", "validates", "certifies"):
        assert r in values, f"relation {r!r} missing from RelationType"


def test_iso9001_curated_clauses_have_expected_topics():
    codes = {c.code for c in ISO9001.all()}
    # Operational clauses we rely on
    for required in ("8.3", "8.3.6", "8.4", "8.5", "8.5.1", "8.5.2", "8.6", "8.7", "10.2"):
        assert required in codes, f"ISO9001 clause {required} missing"


def test_iso15288_groups_and_processes():
    groups = {p.group for p in ISO15288.all()}
    assert {"Agreement", "Organizational", "Technical Management", "Technical"} <= groups
    # 6.4.9 Verification is critical for the verification-event mapping
    assert ISO15288.get("6.4.9").name == "Verification"
    assert ISO15288.get("6.4.11").name == "Validation"
    assert ISO15288.get("6.1.2").name == "Supply"
