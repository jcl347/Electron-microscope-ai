"""End-to-end federation: cross-system traversal, identity resolution, compliance."""

from ekg.ontology.core import EKG, EntityType, RelationType


def test_engine_seeds_iso_standards(engine):
    clauses = list(engine.store.nodes(type=EntityType.ISO9001_CLAUSE))
    procs = list(engine.store.nodes(type=EntityType.ISO15288_PROCESS))
    assert len(clauses) > 10
    assert len(procs) > 20


def test_all_four_systems_loaded(engine):
    by_sys = engine.stats()["nodes_by_system"]
    for sys in (EKG.SAP, EKG.ARENA, EKG.TOOLTRACK, EKG.SALESFORCE):
        assert by_sys.get(sys, 0) > 0, f"{sys} produced no nodes"


def test_identity_resolver_links_salesforce_to_sap(engine):
    sf = EKG.uid(EKG.SALESFORCE, EntityType.CUSTOMER, "0011A001")
    sap = EKG.uid(EKG.SAP, EntityType.CUSTOMER, "CUS-1001")
    same = [e for e in engine.store.edges(type=RelationType.SAME_AS)
            if {e.src, e.dst} == {sf, sap}]
    assert same, "Salesforce account ↔ SAP KUNNR sameAs link missing"


def test_identity_resolver_links_arena_parts_to_sap(engine):
    arena = EKG.uid(EKG.ARENA, EntityType.PART, "EM-LENS-010")
    sap = EKG.uid(EKG.SAP, EntityType.PART, "EM-LENS-010")
    same = [e for e in engine.store.edges(type=RelationType.SAME_AS)
            if {e.src, e.dst} == {arena, sap}]
    assert same


def test_path_from_crm_opportunity_to_sap_sales_order(engine):
    opp = EKG.uid(EKG.SALESFORCE, EntityType.OPPORTUNITY, "0061O001")
    so = EKG.uid(EKG.SAP, EntityType.SALES_ORDER, "SO-50001")
    p = engine.query.path(opp, so, max_depth=8)
    assert p is not None, "no graph path from CRM Opportunity to ERP Sales Order"


def test_path_from_sales_order_to_mes_work_order(engine):
    so = EKG.uid(EKG.SAP, EntityType.SALES_ORDER, "SO-50001")
    wo = EKG.uid(EKG.TOOLTRACK, EntityType.WORK_ORDER, "WO-30001")
    p = engine.query.path(so, wo, max_depth=6)
    assert p is not None


def test_path_from_requirement_to_manufactured_part(engine):
    """Full lifecycle: Requirement -> Function -> LE -> Arena Part -> sameAs -> SAP Part -> WO."""
    req = EKG.uid(EKG.ARENA, EntityType.REQUIREMENT, "REQ-SYS-103")
    wo = EKG.uid(EKG.TOOLTRACK, EntityType.WORK_ORDER, "WO-30001")
    p = engine.query.path(req, wo, max_depth=10)
    assert p is not None, f"no path Requirement→WorkOrder: {p}"


def test_compliance_evidence_for_iso9001_8_5_1(engine):
    ev = engine.query.compliance_evidence("iso9001:Clause:8.5.1")
    assert any(n.type == EntityType.WORK_ORDER for n in ev), \
        "expected MES Work Orders linked to ISO 9001 8.5.1 (production controls)"


def test_compliance_evidence_for_iso9001_8_3_6_change_control(engine):
    ev = engine.query.compliance_evidence("iso9001:Clause:8.3.6")
    assert any(n.type == EntityType.CHANGE_ORDER for n in ev), \
        "expected PLM Change Orders linked to ISO 9001 8.3.6"


def test_compliance_evidence_for_iso15288_verification(engine):
    ev = engine.query.compliance_evidence("iso15288:Process:6.4.9")
    assert any(n.type == EntityType.VERIFICATION_EVENT for n in ev) or \
           any(n.type == EntityType.INSPECTION for n in ev)


def test_requirement_trace_returns_full_chain(engine):
    req = EKG.uid(EKG.ARENA, EntityType.REQUIREMENT, "REQ-STK-001")
    buckets = engine.query.trace_requirement_to_evidence(req)
    assert buckets["functions"], "expected Functions satisfying REQ-STK-001"
    assert buckets["logical_elements"], "expected LogicalElements realizing those Functions"
    assert buckets["parts"], "expected Parts allocated from those LogicalElements"
    assert buckets["verifications"], "expected Verification events for REQ-STK-001"


def test_compliance_report_has_evidence_for_majority_of_clauses(engine):
    report = engine.compliance_report()
    # we expect coverage across several ISO 9001 + 15288 buckets
    iso9001_codes = {k for k in report if k.startswith("ISO9001")}
    iso15288_codes = {k for k in report if k.startswith("ISO15288")}
    assert len(iso9001_codes) >= 5
    assert len(iso15288_codes) >= 3
