"""Source-system connectors.

Each connector exposes a ``fetch()`` method that returns canonical
:class:`Node` / :class:`Edge` objects. Real deployments would back this
with the vendor's SDK/REST/OData endpoint; the connectors shipped here
use embedded JSON fixtures so the system runs end-to-end out of the box.
"""

from ekg.connectors.base import Connector
from ekg.connectors.sap_s4hana import SAPS4HANAConnector
from ekg.connectors.ptc_arena import PTCArenaConnector
from ekg.connectors.tool_track import ToolTrackConnector
from ekg.connectors.salesforce import SalesforceConnector

__all__ = [
    "Connector",
    "SAPS4HANAConnector",
    "PTCArenaConnector",
    "ToolTrackConnector",
    "SalesforceConnector",
]
