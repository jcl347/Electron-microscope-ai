"""PTC Arena connector (PLM).

Maps Arena items, BOMs, change orders, requirements, and quality
records onto EKG nodes/edges. Arena's REST API exposes ``items``,
``boms``, ``changes``, ``requirements`` and ``files``; this connector
reads an equivalent JSON fixture.

It also emits the MBSE-style nodes the user requested -- Functions,
LogicalElements, VerificationEvents, ValidationEvents, and
CertificationEvents -- which Arena hosts as typed item categories in
many real deployments.
"""

from __future__ import annotations

from pathlib import Path

from ekg.connectors.base import Connector
from ekg.ontology.core import EKG, Edge, EntityType, Node, RelationType


class PTCArenaConnector(Connector):
    system = EKG.ARENA
    DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "data" / "samples" / "ptc_arena.json"

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        super().__init__(fixture_path or self.DEFAULT_FIXTURE)

    def extract(self) -> tuple[list[Node], list[Edge]]:
        data = self._load_fixture()
        nodes: list[Node] = []
        edges: list[Edge] = []

        # ----- Products & parts (Arena "items")
        for item in data.get("items", []):
            etype = EntityType(item.get("ekg_type", "Part"))
            nodes.append(self._node(
                etype, item["number"], name=item.get("name", ""),
                revision=item.get("revision"), lifecycle=item.get("lifecycle_phase"),
                category=item.get("category"),
            ))

        # ----- BOMs
        for bom in data.get("boms", []):
            bom_uid = self._uid(EntityType.BOM, bom["id"])
            nodes.append(self._node(
                EntityType.BOM, bom["id"], name=f"BOM {bom['parent_number']}",
                revision=bom.get("revision"),
            ))
            parent_uid = self._uid(EntityType.PRODUCT, bom["parent_number"])
            edges.append(self._edge(bom_uid, parent_uid, RelationType.DESCRIBED_BY))
            for line in bom.get("lines", []):
                child_uid = self._uid(EntityType.PART, line["child_number"])
                edges.append(self._edge(
                    bom_uid, child_uid, RelationType.CONTAINS,
                    qty=line.get("quantity"), ref_des=line.get("reference_designator"),
                ))

        # ----- Engineering change orders
        for co in data.get("change_orders", []):
            co_uid = self._uid(EntityType.CHANGE_ORDER, co["number"])
            nodes.append(self._node(
                EntityType.CHANGE_ORDER, co["number"], name=co.get("title", ""),
                status=co.get("status"), reason=co.get("reason"),
            ))
            for affected in co.get("affected_items", []):
                edges.append(self._edge(co_uid, self._uid(EntityType.PART, affected),
                                        RelationType.AFFECTS))
            if co.get("approver"):
                approver_uid = self._uid(EntityType.PERSON, co["approver"])
                nodes.append(self._node(EntityType.PERSON, co["approver"], name=co["approver"]))
                edges.append(self._edge(co_uid, approver_uid, RelationType.APPROVED_BY))

        # ----- Requirements
        for r in data.get("requirements", []):
            r_uid = self._uid(EntityType.REQUIREMENT, r["id"])
            nodes.append(self._node(
                EntityType.REQUIREMENT, r["id"], name=r.get("title", ""),
                kind=r.get("kind"), priority=r.get("priority"), text=r.get("text"),
            ))
            for parent in r.get("derived_from", []):
                edges.append(self._edge(
                    r_uid, self._uid(EntityType.REQUIREMENT, parent),
                    RelationType.DERIVED_FROM,
                ))

        # ----- Functions / logical elements (MBSE)
        for f in data.get("functions", []):
            f_uid = self._uid(EntityType.FUNCTION, f["id"])
            nodes.append(self._node(EntityType.FUNCTION, f["id"], name=f.get("name", "")))
            for rid in f.get("satisfies", []):
                edges.append(self._edge(
                    f_uid, self._uid(EntityType.REQUIREMENT, rid), RelationType.SATISFIES,
                ))

        for le in data.get("logical_elements", []):
            le_uid = self._uid(EntityType.LOGICAL_ELEMENT, le["id"])
            nodes.append(self._node(
                EntityType.LOGICAL_ELEMENT, le["id"], name=le.get("name", ""),
            ))
            for fid in le.get("realizes", []):
                edges.append(self._edge(
                    le_uid, self._uid(EntityType.FUNCTION, fid), RelationType.REALIZES,
                ))
            for part_no in le.get("allocated_to_parts", []):
                edges.append(self._edge(
                    le_uid, self._uid(EntityType.PART, part_no), RelationType.ALLOCATED_TO,
                ))

        # ----- Product development processes & gate reviews
        for pdp in data.get("product_development_processes", []):
            pdp_uid = self._uid(EntityType.PRODUCT_DEVELOPMENT_PROCESS, pdp["id"])
            nodes.append(self._node(
                EntityType.PRODUCT_DEVELOPMENT_PROCESS, pdp["id"], name=pdp.get("name", ""),
                methodology=pdp.get("methodology"),
            ))
            previous_step_uid: str | None = None
            for step in pdp.get("steps", []):
                step_uid = self._uid(EntityType.PROCESS_STEP, step["id"])
                nodes.append(self._node(
                    EntityType.PROCESS_STEP, step["id"], name=step.get("name", ""),
                    phase=step.get("phase"),
                ))
                edges.append(self._edge(pdp_uid, step_uid, RelationType.CONTAINS))
                if previous_step_uid:
                    edges.append(self._edge(previous_step_uid, step_uid, RelationType.PRECEDES))
                previous_step_uid = step_uid
                for iso_code in step.get("implements_iso15288", []):
                    edges.append(self._edge(
                        step_uid, f"iso15288:Process:{iso_code}", RelationType.IMPLEMENTS,
                    ))
            for gate in pdp.get("gates", []):
                g_uid = self._uid(EntityType.GATE_REVIEW, gate["id"])
                nodes.append(self._node(
                    EntityType.GATE_REVIEW, gate["id"], name=gate.get("name", ""),
                    decision=gate.get("decision"),
                ))
                edges.append(self._edge(pdp_uid, g_uid, RelationType.CONTAINS))

        # ----- Verification / validation / certification events
        for ev in data.get("verification_events", []):
            ev_uid = self._uid(EntityType.VERIFICATION_EVENT, ev["id"])
            nodes.append(self._node(
                EntityType.VERIFICATION_EVENT, ev["id"], name=ev.get("name", ""),
                method=ev.get("method"), result=ev.get("result"), date=ev.get("date"),
            ))
            for rid in ev.get("verifies_requirements", []):
                edges.append(self._edge(
                    ev_uid, self._uid(EntityType.REQUIREMENT, rid), RelationType.VERIFIES,
                ))

        for ev in data.get("validation_events", []):
            ev_uid = self._uid(EntityType.VALIDATION_EVENT, ev["id"])
            nodes.append(self._node(
                EntityType.VALIDATION_EVENT, ev["id"], name=ev.get("name", ""),
                method=ev.get("method"), result=ev.get("result"),
            ))
            for rid in ev.get("validates_requirements", []):
                edges.append(self._edge(
                    ev_uid, self._uid(EntityType.REQUIREMENT, rid), RelationType.VALIDATES,
                ))

        for cert in data.get("certification_events", []):
            c_uid = self._uid(EntityType.CERTIFICATION_EVENT, cert["id"])
            nodes.append(self._node(
                EntityType.CERTIFICATION_EVENT, cert["id"], name=cert.get("name", ""),
                authority=cert.get("authority"), standard=cert.get("standard"),
                certificate_no=cert.get("certificate_no"), valid_until=cert.get("valid_until"),
            ))
            for part_no in cert.get("certifies_parts", []):
                edges.append(self._edge(
                    c_uid, self._uid(EntityType.PART, part_no), RelationType.CERTIFIES,
                ))
            for prod_no in cert.get("certifies_products", []):
                edges.append(self._edge(
                    c_uid, self._uid(EntityType.PRODUCT, prod_no), RelationType.CERTIFIES,
                ))

        # ----- Compliance tags (ISO 9001 / 15288)
        for tag in data.get("iso_tags", []):
            edges.append(self._edge(
                self._uid(EntityType(tag["entity_type"]), tag["native_id"]),
                tag["clause_uid"], RelationType(tag["relation"]),
            ))

        return nodes, edges
