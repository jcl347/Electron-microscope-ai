"""Shared pytest fixtures."""

from __future__ import annotations

import pytest

from ekg.connectors import (
    PTCArenaConnector,
    SAPS4HANAConnector,
    SalesforceConnector,
    ToolTrackConnector,
)
from ekg.federation.engine import FederationEngine


@pytest.fixture(scope="session")
def engine() -> FederationEngine:
    eng = FederationEngine([
        SAPS4HANAConnector(),
        PTCArenaConnector(),
        ToolTrackConnector(),
        SalesforceConnector(),
    ])
    eng.build()
    return eng


@pytest.fixture(scope="session")
def store(engine):
    return engine.store
