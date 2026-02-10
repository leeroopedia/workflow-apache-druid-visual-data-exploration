"""Query source model representing an introspected datasource.

Replicates the QuerySource class from the Druid web console. A QuerySource
captures the base SQL query, its available columns, and auto-detected
measures after datasource introspection.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from src.models.column_meta import ColumnMeta
from src.models.measure import Measure

logger = logging.getLogger(__name__)


@dataclass
class QuerySource:
    """An introspected datasource with columns and measures.

    Built by introspecting a Druid datasource or SQL query to discover
    its output schema and derive sensible default measures.

    Attributes:
        source: The base SQL query or table name.
        columns: List of column metadata from introspection.
        measures: List of available aggregate measures.
    """

    source: str
    columns: list[ColumnMeta] = field(default_factory=list)
    measures: list[Measure] = field(default_factory=list)

    @staticmethod
    def from_datasource(datasource: str, column_metadata: list[dict[str, str]]) -> "QuerySource":
        """Build a QuerySource from a datasource name and its column metadata.

        Auto-generates measures based on column types:

        - ``COUNT(*)`` is always included.
        - Numeric columns get SUM, MIN, MAX, AVG, and COUNT DISTINCT.
        - String columns get COUNT DISTINCT.
        - Timestamp columns get MIN and MAX.

        Args:
            datasource: Druid datasource name.
            column_metadata: List of dicts with ``COLUMN_NAME`` and ``DATA_TYPE``.

        Returns:
            A QuerySource with columns and auto-detected measures.
        """
        columns = [
            ColumnMeta(name=col["COLUMN_NAME"], data_type=col["DATA_TYPE"])
            for col in column_metadata
        ]

        # Auto-generate measures
        measures: list[Measure] = [Measure.count()]
        for col in columns:
            measures.extend(Measure.from_column(col))

        source_sql = f'SELECT * FROM "{datasource}"'

        logger.info(
            "Built QuerySource for '%s': %d columns, %d measures",
            datasource,
            len(columns),
            len(measures),
        )

        return QuerySource(source=source_sql, columns=columns, measures=measures)

    @staticmethod
    def from_introspection(
        source_sql: str, column_metadata: list[dict[str, str]]
    ) -> "QuerySource":
        """Build a QuerySource from a custom SQL query and its introspected columns.

        Args:
            source_sql: The SQL query to use as the source.
            column_metadata: Column metadata from introspection.

        Returns:
            A QuerySource with columns and auto-detected measures.
        """
        columns = [
            ColumnMeta(name=col["COLUMN_NAME"], data_type=col["DATA_TYPE"])
            for col in column_metadata
        ]
        measures: list[Measure] = [Measure.count()]
        for col in columns:
            measures.extend(Measure.from_column(col))

        return QuerySource(source=source_sql, columns=columns, measures=measures)

    def get_column(self, name: str) -> Optional[ColumnMeta]:
        """Look up a column by name.

        Args:
            name: Column name to find.

        Returns:
            The matching ColumnMeta, or None if not found.
        """
        for col in self.columns:
            if col.name == name:
                return col
        return None

    def get_measure(self, name: str) -> Optional[Measure]:
        """Look up a measure by name.

        Args:
            name: Measure name to find.

        Returns:
            The matching Measure, or None if not found.
        """
        for m in self.measures:
            if m.name == name:
                return m
        return None

    @property
    def column_names(self) -> list[str]:
        """List of all column names."""
        return [c.name for c in self.columns]

    @property
    def measure_names(self) -> list[str]:
        """List of all measure names."""
        return [m.name for m in self.measures]

    @property
    def numeric_columns(self) -> list[ColumnMeta]:
        """Columns with numeric data types."""
        return [c for c in self.columns if c.is_numeric]

    @property
    def timestamp_columns(self) -> list[ColumnMeta]:
        """Columns with timestamp data types."""
        return [c for c in self.columns if c.is_timestamp]

    @property
    def string_columns(self) -> list[ColumnMeta]:
        """Columns with string data types."""
        return [c for c in self.columns if c.is_string]

    def __str__(self) -> str:
        return (
            f"QuerySource(source='{self.source[:60]}...', "
            f"columns={len(self.columns)}, measures={len(self.measures)})"
        )
