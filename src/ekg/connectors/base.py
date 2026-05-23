"""Connector interface and shared helpers."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ekg.ontology.core import EKG, Edge, EntityType, Node, RelationType


class Connector(ABC):
    """Adapter from a vendor schema to the canonical EKG vocabulary.

    Concrete connectors override :meth:`extract` and (optionally) override
    :attr:`system` to identify their source-system namespace.
    """

    system: str = "unknown"
    fixture_path: Path | None = None

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        if fixture_path is not None:
            self.fixture_path = Path(fixture_path)

    # ------------------------------------------------------------ utilities
    def _uid(self, entity_type: EntityType, native_id: str) -> str:
        return EKG.uid(self.system, entity_type, native_id)

    def _node(
        self,
        entity_type: EntityType,
        native_id: str,
        name: str = "",
        **properties: Any,
    ) -> Node:
        return Node(
            uid=self._uid(entity_type, native_id),
            type=entity_type,
            source_system=self.system,
            native_id=native_id,
            name=name,
            properties=properties,
        )

    def _edge(
        self,
        src: str,
        dst: str,
        rel: RelationType,
        **properties: Any,
    ) -> Edge:
        return Edge(src=src, dst=dst, type=rel, properties=properties)

    def _load_fixture(self) -> dict[str, Any]:
        if self.fixture_path is None or not self.fixture_path.exists():
            return {}
        return json.loads(self.fixture_path.read_text())

    # ------------------------------------------------------------ contract
    @abstractmethod
    def extract(self) -> tuple[list[Node], list[Edge]]:
        """Pull records from the source system and map them to EKG types."""

    # convenience for callers
    def fetch(self) -> tuple[list[Node], list[Edge]]:
        return self.extract()

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<{self.__class__.__name__} system={self.system!r}>"


def merge(*pairs: Iterable[tuple[list[Node], list[Edge]]]) -> tuple[list[Node], list[Edge]]:
    """Concatenate multiple (nodes, edges) results."""
    nodes: list[Node] = []
    edges: list[Edge] = []
    for n, e in pairs:
        nodes.extend(n)
        edges.extend(e)
    return nodes, edges
