"""ToolTrack connector (MES).

ToolTrack manages shop-floor work orders, routings (manufacturing
steps), operations, machine assignments, lots and inspections. This
connector maps those into EKG vocabulary, including
``ManufacturingStep`` nodes that the user explicitly called out.
"""

from __future__ import annotations

from pathlib import Path

from ekg.connectors.base import Connector
from ekg.ontology.core import EKG, Edge, EntityType, Node, RelationType


class ToolTrackConnector(Connector):
    system = EKG.TOOLTRACK
    DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "data" / "samples" / "tool_track.json"

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        super().__init__(fixture_path or self.DEFAULT_FIXTURE)

    def extract(self) -> tuple[list[Node], list[Edge]]:
        data = self._load_fixture()
        nodes: list[Node] = []
        edges: list[Edge] = []

        # ----- Machines / tooling
        for m in data.get("machines", []):
            nodes.append(self._node(
                EntityType.MACHINE, m["id"], name=m.get("name", m["id"]),
                kind=m.get("kind"), calibration_due=m.get("calibration_due"),
                site=m.get("site"),
            ))

        # ----- Work orders + routing steps (manufacturing steps)
        for wo in data.get("work_orders", []):
            wo_uid = self._uid(EntityType.WORK_ORDER, wo["id"])
            nodes.append(self._node(
                EntityType.WORK_ORDER, wo["id"], name=f"WO {wo['id']}",
                status=wo.get("status"), qty=wo.get("qty"),
                planned_start=wo.get("planned_start"), planned_end=wo.get("planned_end"),
            ))
            # WO produces a Part. MES doesn't own material masters, so it
            # references the SAP MARA entry; identity resolution will link
            # this to PLM via sameAs.
            edges.append(self._edge(
                wo_uid,
                EKG.uid(EKG.SAP, EntityType.PART, wo["part_number"]),
                RelationType.PRODUCES,
            ))

            previous_step_uid: str | None = None
            for step in wo.get("manufacturing_steps", []):
                step_uid = self._uid(EntityType.MANUFACTURING_STEP, step["id"])
                nodes.append(self._node(
                    EntityType.MANUFACTURING_STEP, step["id"], name=step.get("name", ""),
                    op_no=step.get("op_no"), std_minutes=step.get("std_minutes"),
                    instructions_doc=step.get("instructions_doc"),
                ))
                edges.append(self._edge(wo_uid, step_uid, RelationType.CONTAINS))
                if previous_step_uid:
                    edges.append(self._edge(previous_step_uid, step_uid, RelationType.PRECEDES))
                previous_step_uid = step_uid
                if step.get("machine"):
                    edges.append(self._edge(
                        step_uid, self._uid(EntityType.MACHINE, step["machine"]),
                        RelationType.PERFORMED_AT,
                    ))
                if step.get("operator"):
                    op_uid = self._uid(EntityType.PERSON, step["operator"])
                    nodes.append(self._node(EntityType.PERSON, step["operator"], name=step["operator"]))
                    edges.append(self._edge(step_uid, op_uid, RelationType.OWNED_BY))

            # cross-system link: WO fulfils an ERP sales-order line
            if wo.get("fulfills_sales_order"):
                edges.append(self._edge(
                    wo_uid,
                    EKG.uid(EKG.SAP, EntityType.SALES_ORDER, wo["fulfills_sales_order"]),
                    RelationType.FULFILLS,
                ))

        # ----- Lots / serialized output
        for lot in data.get("lots", []):
            lot_uid = self._uid(EntityType.LOT, lot["id"])
            nodes.append(self._node(
                EntityType.LOT, lot["id"], name=f"Lot {lot['id']}",
                qty=lot.get("qty"), produced_on=lot.get("produced_on"),
            ))
            edges.append(self._edge(
                self._uid(EntityType.WORK_ORDER, lot["work_order"]), lot_uid,
                RelationType.PRODUCES,
            ))

        # ----- Inspections
        for ins in data.get("inspections", []):
            ins_uid = self._uid(EntityType.INSPECTION, ins["id"])
            nodes.append(self._node(
                EntityType.INSPECTION, ins["id"], name=ins.get("name", ins["id"]),
                result=ins.get("result"), inspector=ins.get("inspector"),
                measurement=ins.get("measurement"), spec=ins.get("spec"),
            ))
            if ins.get("lot"):
                edges.append(self._edge(
                    ins_uid, self._uid(EntityType.LOT, ins["lot"]), RelationType.DESCRIBED_BY,
                ))

        # ----- Non-conformances
        for nc in data.get("non_conformances", []):
            nc_uid = self._uid(EntityType.NON_CONFORMANCE, nc["id"])
            nodes.append(self._node(
                EntityType.NON_CONFORMANCE, nc["id"], name=nc.get("title", nc["id"]),
                severity=nc.get("severity"), disposition=nc.get("disposition"),
            ))
            if nc.get("lot"):
                edges.append(self._edge(
                    nc_uid, self._uid(EntityType.LOT, nc["lot"]), RelationType.AFFECTS,
                ))

        # ----- ISO tags
        for tag in data.get("iso_tags", []):
            edges.append(self._edge(
                self._uid(EntityType(tag["entity_type"]), tag["native_id"]),
                tag["clause_uid"], RelationType(tag["relation"]),
            ))

        return nodes, edges
