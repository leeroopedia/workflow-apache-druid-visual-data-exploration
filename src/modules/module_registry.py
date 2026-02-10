"""Module registry for visualization types.

Mirrors the ``ModuleRepository`` from the Druid web console. Each module
defines a visualization type with its required parameters and output
formatter.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class ParameterDef:
    """Definition of a module parameter.

    Attributes:
        name: Parameter identifier.
        label: Human-readable label.
        param_type: Type of the parameter (``expression``, ``expressions``,
            ``measure``, ``measures``, ``option``, ``number``, ``boolean``).
        required: Whether the parameter must be provided.
        default: Default value if not specified.
        description: Help text for the parameter.
    """

    name: str
    label: str
    param_type: str
    required: bool = False
    default: Any = None
    description: str = ""


@dataclass
class ModuleDefinition:
    """A visualization module type.

    Attributes:
        module_id: Unique identifier (e.g., ``time_chart``).
        title: Display title.
        description: Short description of the visualization.
        parameters: Ordered list of parameter definitions.
    """

    module_id: str
    title: str
    description: str
    parameters: list[ParameterDef] = field(default_factory=list)


class ModuleRegistry:
    """Static registry for visualization modules.

    Provides lookup and discovery of available visualization types.
    All six standard Druid Explore modules are registered at import time.
    """

    _modules: dict[str, ModuleDefinition] = {}

    @classmethod
    def register(cls, module: ModuleDefinition) -> None:
        """Register a module definition.

        Args:
            module: The module to register.

        Raises:
            ValueError: If a module with the same ID is already registered.
        """
        if module.module_id in cls._modules:
            raise ValueError(f"Module '{module.module_id}' already registered")
        cls._modules[module.module_id] = module
        logger.debug("Registered module: %s", module.module_id)

    @classmethod
    def get(cls, module_id: str) -> Optional[ModuleDefinition]:
        """Look up a module by ID.

        Args:
            module_id: Module identifier.

        Returns:
            The module definition, or None if not found.
        """
        return cls._modules.get(module_id)

    @classmethod
    def list_modules(cls) -> list[ModuleDefinition]:
        """Return all registered modules."""
        return list(cls._modules.values())

    @classmethod
    def list_ids(cls) -> list[str]:
        """Return all registered module IDs."""
        return list(cls._modules.keys())


# Register the standard Druid Explore visualization modules

ModuleRegistry.register(
    ModuleDefinition(
        module_id="time_chart",
        title="Time Chart",
        description="Time-series line/area chart for temporal analysis.",
        parameters=[
            ParameterDef("split_column", "Time column", "expression", required=True,
                         description="Timestamp column for the x-axis."),
            ParameterDef("time_bucket", "Time bucket", "option", required=True,
                         default="PT1H",
                         description="Time bucketing granularity (ISO 8601 duration)."),
            ParameterDef("measures", "Measures", "measures", required=True,
                         description="Aggregate measures to plot on the y-axis."),
            ParameterDef("show_columns", "Show columns", "expressions",
                         description="Additional columns to display."),
        ],
    )
)

ModuleRegistry.register(
    ModuleDefinition(
        module_id="bar_chart",
        title="Bar Chart",
        description="Categorical bar chart for comparing values across groups.",
        parameters=[
            ParameterDef("split_column", "Category column", "expression", required=True,
                         description="Column defining the bar categories."),
            ParameterDef("measure", "Measure", "measure", required=True,
                         description="Aggregate measure for bar heights."),
            ParameterDef("limit", "Max bars", "number", default=50,
                         description="Maximum number of bars to display."),
        ],
    )
)

ModuleRegistry.register(
    ModuleDefinition(
        module_id="pie_chart",
        title="Pie Chart",
        description="Pie/donut chart for showing proportional breakdowns.",
        parameters=[
            ParameterDef("split_column", "Category column", "expression", required=True,
                         description="Column defining the pie slices."),
            ParameterDef("measure", "Measure", "measure", required=True,
                         description="Aggregate measure for slice sizes."),
            ParameterDef("limit", "Max slices", "number", default=20,
                         description="Maximum number of slices to display."),
        ],
    )
)

ModuleRegistry.register(
    ModuleDefinition(
        module_id="grouping_table",
        title="Grouping Table",
        description="Pivot-style aggregation table with GROUP BY dimensions.",
        parameters=[
            ParameterDef("split_columns", "Split columns", "expressions", required=True,
                         description="Columns to GROUP BY (dimensions)."),
            ParameterDef("show_columns", "Show columns", "expressions",
                         description="Non-aggregated columns to display."),
            ParameterDef("measures", "Measures", "measures", required=True,
                         description="Aggregate measures to compute."),
            ParameterDef("order_by", "Order by", "option",
                         description="Column or measure to sort by."),
            ParameterDef("order_direction", "Direction", "option", default="DESC",
                         description="Sort direction (ASC or DESC)."),
            ParameterDef("limit", "Max rows", "number", default=200,
                         description="Maximum rows to return."),
        ],
    )
)

ModuleRegistry.register(
    ModuleDefinition(
        module_id="record_table",
        title="Record Table",
        description="Raw record display without aggregation.",
        parameters=[
            ParameterDef("columns", "Columns", "expressions",
                         description="Columns to display (empty for all)."),
            ParameterDef("limit", "Max rows", "number", default=200,
                         description="Maximum rows to return."),
        ],
    )
)

ModuleRegistry.register(
    ModuleDefinition(
        module_id="multi_axis_chart",
        title="Multi-Axis Chart",
        description="Time chart with multiple y-axes for comparing different scales.",
        parameters=[
            ParameterDef("split_column", "Time column", "expression", required=True,
                         description="Timestamp column for the x-axis."),
            ParameterDef("time_bucket", "Time bucket", "option", required=True,
                         default="PT1H",
                         description="Time bucketing granularity."),
            ParameterDef("measures", "Measures", "measures", required=True,
                         description="Measures to plot (each gets its own y-axis)."),
        ],
    )
)
