"""Salesforce connector (CRM).

Maps Account, Contact, Opportunity, OpportunityLineItem and Case
objects to EKG vocabulary. Salesforce REST/Bulk APIs expose these
through standard SObject endpoints; this connector reads an equivalent
JSON fixture.
"""

from __future__ import annotations

from pathlib import Path

from ekg.connectors.base import Connector
from ekg.ontology.core import EKG, Edge, EntityType, Node, RelationType


class SalesforceConnector(Connector):
    system = EKG.SALESFORCE
    DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "data" / "samples" / "salesforce.json"

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        super().__init__(fixture_path or self.DEFAULT_FIXTURE)

    def extract(self) -> tuple[list[Node], list[Edge]]:
        data = self._load_fixture()
        nodes: list[Node] = []
        edges: list[Edge] = []

        # ----- Accounts -> Customer
        for acc in data.get("accounts", []):
            nodes.append(self._node(
                EntityType.CUSTOMER, acc["Id"], name=acc.get("Name", ""),
                industry=acc.get("Industry"), annual_revenue=acc.get("AnnualRevenue"),
                country=acc.get("BillingCountry"),
                erp_customer_id=acc.get("ERP_Customer_Id__c"),
            ))

        # ----- Contacts -> Person
        for ct in data.get("contacts", []):
            ct_uid = self._uid(EntityType.PERSON, ct["Id"])
            nodes.append(self._node(
                EntityType.PERSON, ct["Id"], name=ct.get("Name", ""),
                email=ct.get("Email"), title=ct.get("Title"),
            ))
            if ct.get("AccountId"):
                edges.append(self._edge(
                    ct_uid, self._uid(EntityType.CUSTOMER, ct["AccountId"]),
                    RelationType.OWNED_BY,
                ))

        # ----- Opportunities -> Opportunity
        for opp in data.get("opportunities", []):
            opp_uid = self._uid(EntityType.OPPORTUNITY, opp["Id"])
            nodes.append(self._node(
                EntityType.OPPORTUNITY, opp["Id"], name=opp.get("Name", ""),
                stage=opp.get("StageName"), amount=opp.get("Amount"),
                close_date=opp.get("CloseDate"),
            ))
            if opp.get("AccountId"):
                edges.append(self._edge(
                    opp_uid, self._uid(EntityType.CUSTOMER, opp["AccountId"]),
                    RelationType.PLACED_BY,
                ))
            for line in opp.get("line_items", []):
                # Salesforce Product2 → ERP material via external ID
                erp_mat = line.get("ERP_Material__c")
                if erp_mat:
                    edges.append(self._edge(
                        opp_uid, EKG.uid(EKG.SAP, EntityType.PART, erp_mat),
                        RelationType.QUOTES, qty=line.get("Quantity"), price=line.get("UnitPrice"),
                    ))

        # ----- Cases (post-sale support / customer feedback)
        for case in data.get("cases", []):
            case_uid = self._uid(EntityType.NON_CONFORMANCE, case["Id"])
            nodes.append(self._node(
                EntityType.NON_CONFORMANCE, case["Id"],
                name=case.get("Subject", ""),
                origin=case.get("Origin"), priority=case.get("Priority"),
                status=case.get("Status"),
            ))
            if case.get("AccountId"):
                edges.append(self._edge(
                    case_uid, self._uid(EntityType.CUSTOMER, case["AccountId"]),
                    RelationType.AFFECTS,
                ))

        # ----- ISO tags
        for tag in data.get("iso_tags", []):
            edges.append(self._edge(
                self._uid(EntityType(tag["entity_type"]), tag["native_id"]),
                tag["clause_uid"], RelationType(tag["relation"]),
            ))

        return nodes, edges
