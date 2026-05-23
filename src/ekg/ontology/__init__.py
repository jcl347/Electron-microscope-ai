"""EKG ontology package.

Defines the canonical concept set against which records from any source
system (SAP S/4HANA, PTC Arena, ToolTrack, Salesforce) are mapped, and
the ISO 9001 / ISO 15288 process taxonomies used for compliance checks.
"""

from ekg.ontology.core import (
    EKG,
    EntityType,
    RelationType,
    Node,
    Edge,
    ISO9001Clause,
    ISO15288Process,
)
from ekg.ontology.iso9001 import ISO9001
from ekg.ontology.iso15288 import ISO15288

__all__ = [
    "EKG",
    "EntityType",
    "RelationType",
    "Node",
    "Edge",
    "ISO9001Clause",
    "ISO15288Process",
    "ISO9001",
    "ISO15288",
]
