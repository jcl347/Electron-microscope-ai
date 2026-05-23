"""SAP S/4HANA connector (ERP).

Maps the canonical S/4HANA business objects -- materials (MARA), sales
orders (VBAK/VBAP), purchase orders (EKKO/EKPO), customers (KNA1) and
suppliers (LFA1) -- onto EKG nodes/edges. Real S/4HANA installations
expose these via OData (API_PRODUCT_SRV, API_SALES_ORDER_SRV, etc.) or
CDS views; this connector reads a JSON fixture that mirrors the same
field semantics.
"""

from __future__ import annotations

from pathlib import Path

from ekg.connectors.base import Connector
from ekg.ontology.core import EKG, Edge, EntityType, Node, RelationType


class SAPS4HANAConnector(Connector):
    system = EKG.SAP

    DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "data" / "samples" / "sap_s4hana.json"

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        super().__init__(fixture_path or self.DEFAULT_FIXTURE)

    def extract(self) -> tuple[list[Node], list[Edge]]:
        data = self._load_fixture()
        nodes: list[Node] = []
        edges: list[Edge] = []

        # Materials (MARA) -> Part
        for m in data.get("materials", []):
            nodes.append(self._node(
                EntityType.PART, m["MATNR"], name=m["MAKTX"],
                uom=m.get("MEINS"), material_group=m.get("MATKL"),
                unit_cost=m.get("STPRS"), plant=m.get("WERKS"),
            ))

        # Customers (KNA1)
        for c in data.get("customers", []):
            nodes.append(self._node(
                EntityType.CUSTOMER, c["KUNNR"], name=c["NAME1"],
                country=c.get("LAND1"), industry=c.get("BRSCH"),
            ))

        # Suppliers (LFA1)
        for s in data.get("suppliers", []):
            nodes.append(self._node(
                EntityType.SUPPLIER, s["LIFNR"], name=s["NAME1"],
                country=s.get("LAND1"),
            ))

        # Sales orders (VBAK + VBAP line items)
        for so in data.get("sales_orders", []):
            so_uid = self._uid(EntityType.SALES_ORDER, so["VBELN"])
            nodes.append(self._node(
                EntityType.SALES_ORDER, so["VBELN"], name=f"SO {so['VBELN']}",
                doc_type=so.get("AUART"), net_value=so.get("NETWR"),
                currency=so.get("WAERK"), created_on=so.get("ERDAT"),
            ))
            edges.append(self._edge(so_uid, self._uid(EntityType.CUSTOMER, so["KUNNR"]),
                                    RelationType.PLACED_BY))
            for line in so.get("items", []):
                edges.append(self._edge(
                    so_uid, self._uid(EntityType.PART, line["MATNR"]),
                    RelationType.CONTAINS, qty=line.get("KWMENG"), pos=line.get("POSNR"),
                ))

        # Purchase orders (EKKO + EKPO)
        for po in data.get("purchase_orders", []):
            po_uid = self._uid(EntityType.PURCHASE_ORDER, po["EBELN"])
            nodes.append(self._node(
                EntityType.PURCHASE_ORDER, po["EBELN"], name=f"PO {po['EBELN']}",
                doc_type=po.get("BSART"), net_value=po.get("NETWR"),
            ))
            edges.append(self._edge(po_uid, self._uid(EntityType.SUPPLIER, po["LIFNR"]),
                                    RelationType.PLACED_BY))
            for line in po.get("items", []):
                edges.append(self._edge(
                    po_uid, self._uid(EntityType.PART, line["MATNR"]),
                    RelationType.CONTAINS, qty=line.get("MENGE"), pos=line.get("EBELP"),
                ))

        # Plants -> Site
        for plant in data.get("plants", []):
            nodes.append(self._node(
                EntityType.SITE, plant["WERKS"], name=plant.get("NAME1", plant["WERKS"]),
                country=plant.get("LAND1"),
            ))

        # ISO compliance tags (e.g. POs implement ISO 9001 8.4)
        for tag in data.get("iso_tags", []):
            src_uid = self._uid(EntityType(tag["entity_type"]), tag["native_id"])
            tgt_uid = tag["clause_uid"]
            edges.append(self._edge(src_uid, tgt_uid, RelationType(tag["relation"])))

        return nodes, edges
