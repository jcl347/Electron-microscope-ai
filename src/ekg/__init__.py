"""Enterprise Knowledge Graph (EKG).

A semantic graph layer that unifies ERP (SAP S/4HANA), PLM (PTC Arena),
MES (ToolTrack), and CRM (Salesforce) records against ISO 9001 and
ISO 15288 reference ontologies, enabling federated cross-system queries
and process-alignment audits.
"""

from ekg.graph.store import GraphStore
from ekg.federation.engine import FederationEngine
from ekg.ontology.core import EKG, Node, Edge

__all__ = ["GraphStore", "FederationEngine", "EKG", "Node", "Edge"]
__version__ = "0.1.0"
