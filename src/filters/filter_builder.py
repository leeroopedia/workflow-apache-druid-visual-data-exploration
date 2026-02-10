"""Filter builder for constructing SQL WHERE clauses.

Mirrors the FilterMenu component from the Druid web console. Supports
time-relative filters, value matching, numeric ranges, regex, and
contains patterns.
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Union

from src.models.column_meta import ColumnMeta

logger = logging.getLogger(__name__)


class FilterType(Enum):
    """Supported filter pattern types."""

    VALUES = "values"
    CONTAINS = "contains"
    REGEXP = "regexp"
    NUMBER_RANGE = "number_range"
    TIME_RELATIVE = "time_relative"
    TIME_INTERVAL = "time_interval"
    CUSTOM = "custom"


@dataclass
class FilterPattern:
    """A single filter condition.

    Attributes:
        column: Column to filter on.
        filter_type: Type of filter pattern.
        negate: Whether to negate the condition (NOT).
        values: For VALUES filter — list of allowed values.
        pattern: For CONTAINS or REGEXP — the search pattern.
        range_min: For NUMBER_RANGE — minimum value (inclusive).
        range_max: For NUMBER_RANGE — maximum value (inclusive).
        duration: For TIME_RELATIVE — ISO 8601 duration (e.g., ``P1D``).
        start_time: For TIME_INTERVAL — interval start.
        end_time: For TIME_INTERVAL — interval end.
        expression: For CUSTOM — raw SQL expression.
    """

    column: ColumnMeta
    filter_type: FilterType
    negate: bool = False
    values: Optional[list[Union[str, int, float]]] = None
    pattern: Optional[str] = None
    range_min: Optional[float] = None
    range_max: Optional[float] = None
    duration: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    expression: Optional[str] = None


class FilterBuilder:
    """Build SQL WHERE clauses from filter patterns.

    Converts high-level filter patterns into SQL expressions that can be
    combined into a WHERE clause.

    Example::

        builder = FilterBuilder()
        builder.add_time_relative("__time", "P1D")
        builder.add_values("channel", ["#en.wikipedia", "#de.wikipedia"])
        where = builder.build()
    """

    def __init__(self) -> None:
        self._patterns: list[FilterPattern] = []

    def add_pattern(self, pattern: FilterPattern) -> "FilterBuilder":
        """Add a filter pattern.

        Args:
            pattern: The filter pattern to add.

        Returns:
            Self for chaining.
        """
        self._patterns.append(pattern)
        return self

    def add_time_relative(
        self, column_name: str, duration: str, negate: bool = False
    ) -> "FilterBuilder":
        """Add a time-relative filter (e.g., last 1 day).

        Args:
            column_name: Name of the timestamp column.
            duration: ISO 8601 duration (e.g., ``P1D``, ``PT6H``).
            negate: Whether to negate the filter.

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta(column_name, "TIMESTAMP"),
                filter_type=FilterType.TIME_RELATIVE,
                negate=negate,
                duration=duration,
            )
        )
        return self

    def add_time_interval(
        self,
        column_name: str,
        start_time: str,
        end_time: str,
        negate: bool = False,
    ) -> "FilterBuilder":
        """Add an absolute time interval filter.

        Args:
            column_name: Name of the timestamp column.
            start_time: Interval start (ISO 8601 timestamp).
            end_time: Interval end (ISO 8601 timestamp).
            negate: Whether to negate.

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta(column_name, "TIMESTAMP"),
                filter_type=FilterType.TIME_INTERVAL,
                negate=negate,
                start_time=start_time,
                end_time=end_time,
            )
        )
        return self

    def add_values(
        self,
        column_name: str,
        values: list[Union[str, int, float]],
        data_type: str = "VARCHAR",
        negate: bool = False,
    ) -> "FilterBuilder":
        """Add a values filter (IN clause).

        Args:
            column_name: Column to filter.
            values: Allowed values.
            data_type: Column data type.
            negate: Whether to negate (NOT IN).

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta(column_name, data_type),
                filter_type=FilterType.VALUES,
                negate=negate,
                values=values,
            )
        )
        return self

    def add_contains(
        self, column_name: str, pattern: str, negate: bool = False
    ) -> "FilterBuilder":
        """Add a substring contains filter.

        Args:
            column_name: Column to filter.
            pattern: Substring to search for.
            negate: Whether to negate (NOT LIKE).

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta(column_name, "VARCHAR"),
                filter_type=FilterType.CONTAINS,
                negate=negate,
                pattern=pattern,
            )
        )
        return self

    def add_regexp(
        self, column_name: str, pattern: str, negate: bool = False
    ) -> "FilterBuilder":
        """Add a regex filter.

        Args:
            column_name: Column to filter.
            pattern: Regular expression pattern.
            negate: Whether to negate.

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta(column_name, "VARCHAR"),
                filter_type=FilterType.REGEXP,
                negate=negate,
                pattern=pattern,
            )
        )
        return self

    def add_number_range(
        self,
        column_name: str,
        range_min: Optional[float] = None,
        range_max: Optional[float] = None,
        data_type: str = "BIGINT",
        negate: bool = False,
    ) -> "FilterBuilder":
        """Add a numeric range filter.

        Args:
            column_name: Column to filter.
            range_min: Minimum value (inclusive), or None for unbounded.
            range_max: Maximum value (inclusive), or None for unbounded.
            data_type: Numeric data type.
            negate: Whether to negate.

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta(column_name, data_type),
                filter_type=FilterType.NUMBER_RANGE,
                negate=negate,
                range_min=range_min,
                range_max=range_max,
            )
        )
        return self

    def add_custom(self, expression: str) -> "FilterBuilder":
        """Add a raw SQL expression filter.

        Args:
            expression: SQL boolean expression.

        Returns:
            Self for chaining.
        """
        self._patterns.append(
            FilterPattern(
                column=ColumnMeta("__custom__", "VARCHAR"),
                filter_type=FilterType.CUSTOM,
                expression=expression,
            )
        )
        return self

    def build(self) -> str:
        """Build a combined SQL WHERE clause from all added patterns.

        Returns:
            SQL WHERE clause string (without the ``WHERE`` keyword).
            Returns empty string if no patterns were added.
        """
        if not self._patterns:
            return ""

        clauses = []
        for pattern in self._patterns:
            clause = _pattern_to_sql(pattern)
            if clause:
                clauses.append(clause)

        if not clauses:
            return ""

        return " AND ".join(f"({c})" for c in clauses)

    def clear(self) -> "FilterBuilder":
        """Remove all filter patterns.

        Returns:
            Self for chaining.
        """
        self._patterns.clear()
        return self

    @property
    def patterns(self) -> list[FilterPattern]:
        """Current filter patterns."""
        return list(self._patterns)


def _pattern_to_sql(pattern: FilterPattern) -> str:
    """Convert a filter pattern to a SQL expression."""
    col_ref = pattern.column.sql_ref
    negate_prefix = "NOT " if pattern.negate else ""

    if pattern.filter_type == FilterType.TIME_RELATIVE:
        duration = pattern.duration or "P1D"
        expr = f'{col_ref} >= CURRENT_TIMESTAMP - INTERVAL \'{duration}\''
        return f"NOT ({expr})" if pattern.negate else expr

    if pattern.filter_type == FilterType.TIME_INTERVAL:
        start = pattern.start_time or "2000-01-01T00:00:00Z"
        end = pattern.end_time or "2100-01-01T00:00:00Z"
        expr = f"{col_ref} >= TIMESTAMP '{start}' AND {col_ref} < TIMESTAMP '{end}'"
        return f"NOT ({expr})" if pattern.negate else expr

    if pattern.filter_type == FilterType.VALUES:
        if not pattern.values:
            return ""
        formatted_values = []
        for v in pattern.values:
            if isinstance(v, str):
                escaped = v.replace("'", "''")
                formatted_values.append(f"'{escaped}'")
            else:
                formatted_values.append(str(v))
        values_str = ", ".join(formatted_values)
        op = "NOT IN" if pattern.negate else "IN"
        return f"{col_ref} {op} ({values_str})"

    if pattern.filter_type == FilterType.CONTAINS:
        escaped = (pattern.pattern or "").replace("'", "''").replace("%", "\\%")
        op = "NOT LIKE" if pattern.negate else "LIKE"
        return f"{col_ref} {op} '%{escaped}%'"

    if pattern.filter_type == FilterType.REGEXP:
        escaped = (pattern.pattern or "").replace("'", "''")
        expr = f"REGEXP_LIKE({col_ref}, '{escaped}')"
        return f"NOT {expr}" if pattern.negate else expr

    if pattern.filter_type == FilterType.NUMBER_RANGE:
        conditions = []
        if pattern.range_min is not None:
            conditions.append(f"{col_ref} >= {pattern.range_min}")
        if pattern.range_max is not None:
            conditions.append(f"{col_ref} <= {pattern.range_max}")
        if not conditions:
            return ""
        expr = " AND ".join(conditions)
        return f"NOT ({expr})" if pattern.negate else expr

    if pattern.filter_type == FilterType.CUSTOM:
        return pattern.expression or ""

    return ""
