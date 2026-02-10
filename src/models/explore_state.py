"""Explore state model for managing the full exploration configuration.

Mirrors the ExploreState class from the Druid web console. Captures
the selected datasource, active filters, visualization module
configuration, and layout — everything needed to reproduce a specific
exploration view.
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Supported layout configurations (number of visualization tiles)
LAYOUTS = [
    "single",
    "two_by_two",
    "two_rows",
    "three_rows",
    "top_row_two_tiles",
    "bottom_row_two_tiles",
]

LAYOUT_NUM_TILES = {
    "single": 1,
    "two_by_two": 4,
    "two_rows": 2,
    "three_rows": 3,
    "top_row_two_tiles": 3,
    "bottom_row_two_tiles": 3,
}


@dataclass
class ModuleConfig:
    """Configuration for a single visualization module.

    Attributes:
        module_id: The module type identifier (e.g., ``time_chart``).
        parameters: Module-specific parameter values.
    """

    module_id: str = "grouping_table"
    parameters: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a dictionary."""
        return {"module_id": self.module_id, "parameters": self.parameters}

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "ModuleConfig":
        """Deserialize from a dictionary."""
        return ModuleConfig(
            module_id=d.get("module_id", "grouping_table"),
            parameters=d.get("parameters", {}),
        )


@dataclass
class ExploreState:
    """Full state of a visual data exploration session.

    This captures everything needed to reconstruct a visualization:
    the source query, filters, module configurations, and layout.

    Attributes:
        source: SQL query or datasource name.
        where: SQL WHERE clause for filtering (e.g., ``"__time" >= CURRENT_TIMESTAMP - INTERVAL '1' DAY``).
        timezone: Timezone for time-based operations.
        modules: List of visualization module configurations.
        layout: Layout arrangement for modules.
    """

    source: str = ""
    where: str = ""
    timezone: str = "UTC"
    modules: list[ModuleConfig] = field(default_factory=lambda: [ModuleConfig()])
    layout: str = "single"

    def with_source(self, source: str) -> "ExploreState":
        """Return a new state with the source updated."""
        return ExploreState(
            source=source,
            where=self.where,
            timezone=self.timezone,
            modules=self.modules,
            layout=self.layout,
        )

    def with_where(self, where: str) -> "ExploreState":
        """Return a new state with the WHERE clause updated."""
        return ExploreState(
            source=self.source,
            where=where,
            timezone=self.timezone,
            modules=self.modules,
            layout=self.layout,
        )

    def with_module(self, index: int, module: ModuleConfig) -> "ExploreState":
        """Return a new state with the module at ``index`` replaced."""
        modules = list(self.modules)
        while len(modules) <= index:
            modules.append(ModuleConfig())
        modules[index] = module
        return ExploreState(
            source=self.source,
            where=self.where,
            timezone=self.timezone,
            modules=modules,
            layout=self.layout,
        )

    def with_layout(self, layout: str) -> "ExploreState":
        """Return a new state with the layout updated."""
        if layout not in LAYOUTS:
            logger.warning("Unknown layout '%s', using 'single'", layout)
            layout = "single"
        return ExploreState(
            source=self.source,
            where=self.where,
            timezone=self.timezone,
            modules=self.modules,
            layout=layout,
        )

    @property
    def num_tiles(self) -> int:
        """Number of visualization tiles for the current layout."""
        return LAYOUT_NUM_TILES.get(self.layout, 1)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the state to a dictionary."""
        return {
            "source": self.source,
            "where": self.where,
            "timezone": self.timezone,
            "modules": [m.to_dict() for m in self.modules],
            "layout": self.layout,
        }

    def to_json(self) -> str:
        """Serialize the state to a JSON string."""
        return json.dumps(self.to_dict(), indent=2)

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "ExploreState":
        """Deserialize from a dictionary."""
        modules = [ModuleConfig.from_dict(m) for m in d.get("modules", [])]
        if not modules:
            modules = [ModuleConfig()]
        return ExploreState(
            source=d.get("source", ""),
            where=d.get("where", ""),
            timezone=d.get("timezone", "UTC"),
            modules=modules,
            layout=d.get("layout", "single"),
        )

    @staticmethod
    def from_json(s: str) -> "ExploreState":
        """Deserialize from a JSON string."""
        return ExploreState.from_dict(json.loads(s))

    def __str__(self) -> str:
        where_preview = self.where[:50] + "..." if len(self.where) > 50 else self.where
        return (
            f"ExploreState(source='{self.source[:40]}', "
            f"where='{where_preview}', "
            f"modules={len(self.modules)}, layout='{self.layout}')"
        )
