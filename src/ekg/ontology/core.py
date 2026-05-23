"""Core ontology: entity and relation types shared across source systems.

The canonical concept set is small on purpose. Each source system maps
its proprietary tables/objects onto these types so the graph stays
queryable without leaking vendor-specific schemas into business logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Canonical entity (node) types
# ---------------------------------------------------------------------------


class EntityType(str, Enum):
    # ----- Systems-engineering / product definition (MBSE-style) -----
    PRODUCT = "Product"                       # marketable system / SKU
    PART = "Part"                             # physical realised component
    BOM = "BillOfMaterials"
    DOCUMENT = "Document"
    CHANGE_ORDER = "ChangeOrder"              # ECO/ECN
    REQUIREMENT = "Requirement"               # stakeholder / system / derived
    FUNCTION = "Function"                     # functional element ("what the system does")
    LOGICAL_ELEMENT = "LogicalElement"        # logical/architectural block realising functions
    INTERFACE = "Interface"                   # interaction between logical elements

    # ----- Product-development & lifecycle processes -----
    PRODUCT_DEVELOPMENT_PROCESS = "ProductDevelopmentProcess"
    PROCESS_STEP = "ProcessStep"
    GATE_REVIEW = "GateReview"                # phase-gate / stage-gate decision

    # ----- Manufacturing & quality events -----
    WORK_ORDER = "WorkOrder"
    OPERATION = "Operation"
    MANUFACTURING_STEP = "ManufacturingStep"  # routing step on the shop floor
    MACHINE = "Machine"
    LOT = "Lot"
    INSPECTION = "Inspection"
    VERIFICATION_EVENT = "VerificationEvent"  # 15288 6.4.9 — design/build verification
    VALIDATION_EVENT = "ValidationEvent"      # 15288 6.4.11 — customer/field validation
    CERTIFICATION_EVENT = "CertificationEvent"  # regulatory / accreditation cert
    NON_CONFORMANCE = "NonConformance"

    # ----- Commercial / supply -----
    CUSTOMER = "Customer"
    OPPORTUNITY = "Opportunity"
    SALES_ORDER = "SalesOrder"
    PURCHASE_ORDER = "PurchaseOrder"
    SUPPLIER = "Supplier"
    INVOICE = "Invoice"

    # ----- Organization -----
    PERSON = "Person"
    ROLE = "Role"
    SITE = "Site"

    # ----- Compliance / standards -----
    ISO9001_CLAUSE = "ISO9001Clause"
    ISO15288_PROCESS = "ISO15288Process"


class RelationType(str, Enum):
    # ----- Structural -----
    CONTAINS = "contains"
    PART_OF = "partOf"
    REVISION_OF = "revisionOf"
    DESCRIBED_BY = "describedBy"

    # ----- Systems-engineering traceability -----
    REALIZES = "realizes"             # LogicalElement realizes Function
    ALLOCATED_TO = "allocatedTo"      # Function allocated to LogicalElement/Part
    SATISFIES = "satisfies"           # design artifact satisfies a Requirement
    VERIFIES = "verifies"             # VerificationEvent verifies Requirement / Function
    VALIDATES = "validates"           # ValidationEvent validates stakeholder need
    CERTIFIES = "certifies"           # CertificationEvent certifies Product/Part

    # ----- Lifecycle / transactional -----
    AFFECTS = "affects"
    PRODUCES = "produces"
    CONSUMES = "consumes"
    SCHEDULED_AT = "scheduledAt"
    PERFORMED_AT = "performedAt"
    APPROVED_BY = "approvedBy"
    OWNED_BY = "ownedBy"
    PRECEDES = "precedes"             # ordering between process / manufacturing steps

    # ----- Commercial -----
    PLACED_BY = "placedBy"
    FULFILLS = "fulfills"
    SUPPLIES = "supplies"
    QUOTES = "quotes"

    # ----- Compliance -----
    GOVERNED_BY = "governedBy"
    IMPLEMENTS = "implements"
    EVIDENCES = "evidences"
    DERIVED_FROM = "derivedFrom"

    # ----- Cross-system identity bridge -----
    SAME_AS = "sameAs"


@dataclass
class Node:
    """A single semantic node in the knowledge graph.

    `uid` is the EKG-internal identifier (``<system>:<type>:<native_id>``)
    so duplicates from the same source are stable across reloads.
    """

    uid: str
    type: EntityType
    source_system: str
    native_id: str
    name: str = ""
    properties: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def label(self) -> str:
        return self.name or self.native_id


@dataclass
class Edge:
    """A typed semantic relationship between two nodes."""

    src: str
    dst: str
    type: RelationType
    properties: dict[str, Any] = field(default_factory=dict)

    def key(self) -> tuple[str, str, str]:
        return (self.src, self.dst, self.type.value)


# ---------------------------------------------------------------------------
# Compliance reference types (ISO clauses / processes are themselves nodes)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ISO9001Clause:
    """A single clause from ISO 9001:2015 (Quality Management Systems)."""

    code: str           # e.g. "8.3"
    title: str          # e.g. "Design and development of products and services"
    parent: str | None = None
    description: str = ""

    @property
    def uid(self) -> str:
        return f"iso9001:Clause:{self.code}"


@dataclass(frozen=True)
class ISO15288Process:
    """A process from ISO/IEC/IEEE 15288:2023 (Systems Engineering Lifecycle)."""

    code: str           # e.g. "6.4.1"
    name: str           # e.g. "Business or Mission Analysis"
    group: str          # Agreement / Organizational / Technical Mgmt / Technical
    description: str = ""

    @property
    def uid(self) -> str:
        return f"iso15288:Process:{self.code}"


# ---------------------------------------------------------------------------
# Namespace / URI helpers (mirrors the RDF view of the graph)
# ---------------------------------------------------------------------------


class EKG:
    """Namespace constants for the EKG vocabulary and source systems."""

    NS = "https://ekg.enterprise/ontology#"
    SAP = "sap"
    ARENA = "arena"
    TOOLTRACK = "tooltrack"
    SALESFORCE = "sfdc"

    @staticmethod
    def uid(system: str, entity_type: EntityType | str, native_id: str) -> str:
        t = entity_type.value if isinstance(entity_type, EntityType) else entity_type
        return f"{system}:{t}:{native_id}"
