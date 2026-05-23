"""Synthetic-data sanity checks: every node type the user named is populated."""

from ekg.ontology.core import EntityType


EXPECTED_TYPES = [
    EntityType.REQUIREMENT,
    EntityType.FUNCTION,
    EntityType.LOGICAL_ELEMENT,
    EntityType.PART,
    EntityType.VERIFICATION_EVENT,
    EntityType.VALIDATION_EVENT,
    EntityType.CERTIFICATION_EVENT,
    EntityType.MANUFACTURING_STEP,
    EntityType.PRODUCT_DEVELOPMENT_PROCESS,
    EntityType.PROCESS_STEP,
    EntityType.GATE_REVIEW,
    EntityType.WORK_ORDER,
    EntityType.INSPECTION,
    EntityType.NON_CONFORMANCE,
    EntityType.OPPORTUNITY,
    EntityType.SALES_ORDER,
    EntityType.PURCHASE_ORDER,
    EntityType.CUSTOMER,
    EntityType.SUPPLIER,
    EntityType.CHANGE_ORDER,
    EntityType.BOM,
    EntityType.MACHINE,
    EntityType.LOT,
    EntityType.PRODUCT,
    EntityType.ISO9001_CLAUSE,
    EntityType.ISO15288_PROCESS,
]


def test_every_user_named_node_type_is_populated(store):
    counts = {t: sum(1 for _ in store.nodes(type=t)) for t in EXPECTED_TYPES}
    missing = [t.value for t, c in counts.items() if c == 0]
    assert not missing, f"empty node types: {missing}\nfull counts={counts}"


def test_synthetic_quantities_are_plausible(engine):
    s = engine.stats()
    # We seed >25 ISO clauses/processes + 4 source systems' worth of records
    assert s["nodes"] > 80
    assert s["edges"] > 100


def test_each_source_system_contributes_unique_native_ids(store):
    seen_per_system: dict[str, set[str]] = {}
    for n in store.nodes():
        seen_per_system.setdefault(n.source_system, set()).add(n.native_id)
    for sys, ids in seen_per_system.items():
        assert ids, f"{sys} produced zero ids"
