"""Per-connector ingest tests — counts, key fields, and ISO links."""

from ekg.connectors import (
    PTCArenaConnector,
    SAPS4HANAConnector,
    SalesforceConnector,
    ToolTrackConnector,
)
from ekg.ontology.core import EntityType, RelationType


def _by_type(nodes, t):
    return [n for n in nodes if n.type == t]


# ---------- SAP S/4HANA ----------------------------------------------------

def test_sap_extracts_materials_customers_orders():
    n, e = SAPS4HANAConnector().fetch()
    assert _by_type(n, EntityType.PART), "expected SAP MARA materials"
    assert _by_type(n, EntityType.CUSTOMER), "expected KNA1 customers"
    assert _by_type(n, EntityType.SUPPLIER), "expected LFA1 suppliers"
    assert _by_type(n, EntityType.SALES_ORDER), "expected VBAK sales orders"
    assert _by_type(n, EntityType.PURCHASE_ORDER), "expected EKKO purchase orders"


def test_sap_sales_order_links_to_customer_and_part():
    nodes, edges = SAPS4HANAConnector().fetch()
    so_edges = [e for e in edges if e.src.endswith("SO-50001")]
    assert any(e.type == RelationType.PLACED_BY for e in so_edges)
    assert any(e.type == RelationType.CONTAINS for e in so_edges)


# ---------- PTC Arena ------------------------------------------------------

def test_arena_emits_requirements_functions_logical_elements():
    n, e = PTCArenaConnector().fetch()
    assert _by_type(n, EntityType.REQUIREMENT)
    assert _by_type(n, EntityType.FUNCTION)
    assert _by_type(n, EntityType.LOGICAL_ELEMENT)
    assert _by_type(n, EntityType.CHANGE_ORDER)
    assert _by_type(n, EntityType.BOM)
    assert _by_type(n, EntityType.PRODUCT_DEVELOPMENT_PROCESS)
    assert _by_type(n, EntityType.PROCESS_STEP)
    assert _by_type(n, EntityType.VERIFICATION_EVENT)
    assert _by_type(n, EntityType.VALIDATION_EVENT)
    assert _by_type(n, EntityType.CERTIFICATION_EVENT)
    assert _by_type(n, EntityType.GATE_REVIEW)


def test_arena_function_satisfies_requirement_edges():
    _, edges = PTCArenaConnector().fetch()
    sats = [e for e in edges if e.type == RelationType.SATISFIES]
    assert sats, "expected SATISFIES edges (Function -> Requirement)"


def test_arena_logical_element_realizes_function():
    _, edges = PTCArenaConnector().fetch()
    realizes = [e for e in edges if e.type == RelationType.REALIZES]
    assert realizes


def test_arena_verification_events_link_to_requirements():
    _, edges = PTCArenaConnector().fetch()
    verifies = [e for e in edges if e.type == RelationType.VERIFIES]
    assert verifies


def test_arena_process_steps_are_ordered():
    _, edges = PTCArenaConnector().fetch()
    precedes = [e for e in edges if e.type == RelationType.PRECEDES]
    assert precedes, "expected PRECEDES edges between PDP steps"


# ---------- ToolTrack ------------------------------------------------------

def test_tool_track_work_orders_and_manufacturing_steps():
    n, e = ToolTrackConnector().fetch()
    assert _by_type(n, EntityType.WORK_ORDER)
    assert _by_type(n, EntityType.MANUFACTURING_STEP)
    assert _by_type(n, EntityType.MACHINE)
    assert _by_type(n, EntityType.INSPECTION)
    assert _by_type(n, EntityType.LOT)
    assert _by_type(n, EntityType.NON_CONFORMANCE)


def test_tool_track_steps_are_routed_and_machine_attached():
    _, edges = ToolTrackConnector().fetch()
    assert any(e.type == RelationType.PRECEDES for e in edges)
    assert any(e.type == RelationType.PERFORMED_AT for e in edges)
    # MES fulfils ERP sales orders
    assert any(e.type == RelationType.FULFILLS for e in edges)


# ---------- Salesforce ----------------------------------------------------

def test_salesforce_accounts_opportunities_and_external_ids():
    nodes, edges = SalesforceConnector().fetch()
    accs = _by_type(nodes, EntityType.CUSTOMER)
    assert accs and all(n.source_system == "sfdc" for n in accs)
    # at least one account carries an ERP cross-reference
    assert any(a.properties.get("erp_customer_id") for a in accs)
    # opportunities quote ERP materials
    assert any(e.type == RelationType.QUOTES for e in edges)


# ---------- ISO tag coverage ---------------------------------------------

def test_every_connector_emits_iso_tags():
    for conn in (SAPS4HANAConnector(), PTCArenaConnector(),
                 ToolTrackConnector(), SalesforceConnector()):
        _, edges = conn.fetch()
        compliance = [e for e in edges
                      if e.type in {RelationType.GOVERNED_BY, RelationType.EVIDENCES, RelationType.IMPLEMENTS}]
        assert compliance, f"{conn.system} produced no ISO tags"
