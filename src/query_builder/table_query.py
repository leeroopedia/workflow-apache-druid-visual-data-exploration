"""SQL query builder for table-based visualizations.

Mirrors the ``makeTableQueryAndHints()`` function from the Druid web console's
``table-query.ts``. Constructs SELECT queries with GROUP BY, WHERE, ORDER BY,
and LIMIT clauses from exploration parameters.
"""

import logging
from typing import Optional

from src.models.column_meta import ColumnMeta
from src.models.measure import Measure

logger = logging.getLogger(__name__)

# Default maximum rows returned in a single query
DEFAULT_MAX_ROWS = 10000


class TableQueryBuilder:
    """Builds Druid SQL queries from exploration parameters.

    Translates the visual exploration state — source, filters, split columns
    (dimensions), and measures — into executable SQL.

    Args:
        source: Base SQL source (e.g., ``SELECT * FROM "wikipedia"``).
        where: Optional WHERE clause expression.
        timezone: Timezone string (e.g., ``UTC``, ``America/New_York``).

    Example::

        builder = TableQueryBuilder(
            source='SELECT * FROM "wikipedia"',
            where='"__time" >= CURRENT_TIMESTAMP - INTERVAL \\'1\\' DAY',
            timezone="UTC",
        )
        sql = builder.build(
            split_columns=[ColumnMeta("channel", "VARCHAR")],
            measures=[Measure("Count", "COUNT(*)")],
            order_by="Count",
            order_direction="DESC",
            limit=100,
        )
    """

    def __init__(
        self,
        source: str,
        where: Optional[str] = None,
        timezone: str = "UTC",
    ) -> None:
        self.source = source
        self.where = where
        self.timezone = timezone

    def build(
        self,
        split_columns: Optional[list[ColumnMeta]] = None,
        show_columns: Optional[list[ColumnMeta]] = None,
        measures: Optional[list[Measure]] = None,
        time_bucket: Optional[str] = None,
        order_by: Optional[str] = None,
        order_direction: str = "DESC",
        limit: int = DEFAULT_MAX_ROWS,
    ) -> str:
        """Build a SQL query from exploration parameters.

        Args:
            split_columns: Columns to GROUP BY (dimensions).
            show_columns: Columns to display without aggregation (uses LATEST).
            measures: Aggregate expressions to compute.
            time_bucket: ISO 8601 duration for TIME_FLOOR bucketing (e.g., ``PT1H``).
            order_by: Column or measure name to sort by.
            order_direction: Sort direction (``ASC`` or ``DESC``).
            limit: Maximum number of result rows.

        Returns:
            Executable SQL query string.
        """
        split_columns = split_columns or []
        show_columns = show_columns or []
        measures = measures or []

        select_parts: list[str] = []
        group_by_parts: list[str] = []

        # Build split (GROUP BY) columns
        for i, col in enumerate(split_columns, start=1):
            if col.is_timestamp and time_bucket:
                expr = f'TIME_FLOOR({col.sql_ref}, \'{time_bucket}\')'
                select_parts.append(f'{expr} AS "{col.name}"')
            else:
                select_parts.append(f'{col.sql_ref} AS "{col.name}"')
            group_by_parts.append(str(i))

        # Build show columns (non-aggregated, use LATEST for grouped queries)
        for col in show_columns:
            if group_by_parts:
                select_parts.append(f'LATEST({col.sql_ref}) AS "{col.name}"')
            else:
                select_parts.append(f'{col.sql_ref} AS "{col.name}"')

        # Build measure expressions
        for measure in measures:
            select_parts.append(f'{measure.expression} AS "{measure.name}"')

        # If nothing selected, select all
        if not select_parts:
            select_parts.append("*")

        # Assemble query
        sql_parts = [f"SELECT\n  {',\n  '.join(select_parts)}"]
        sql_parts.append(f"FROM ({self.source}) AS t")

        if self.where:
            sql_parts.append(f"WHERE {self.where}")

        if group_by_parts:
            sql_parts.append(f"GROUP BY {', '.join(group_by_parts)}")

        if order_by:
            direction = order_direction.upper()
            if direction not in ("ASC", "DESC"):
                direction = "DESC"
            sql_parts.append(f'ORDER BY "{order_by}" {direction}')

        sql_parts.append(f"LIMIT {limit}")

        query = "\n".join(sql_parts)
        logger.debug("Built exploration query:\n%s", query)
        return query

    def build_record_query(
        self,
        columns: Optional[list[ColumnMeta]] = None,
        limit: int = 200,
    ) -> str:
        """Build a query for the record table module (no aggregation).

        Args:
            columns: Specific columns to select, or None for all.
            limit: Maximum number of rows.

        Returns:
            SQL query string.
        """
        if columns:
            select_expr = ", ".join(f'{c.sql_ref} AS "{c.name}"' for c in columns)
        else:
            select_expr = "*"

        sql_parts = [f"SELECT {select_expr}"]
        sql_parts.append(f"FROM ({self.source}) AS t")

        if self.where:
            sql_parts.append(f"WHERE {self.where}")

        sql_parts.append(f"LIMIT {limit}")

        return "\n".join(sql_parts)

    def build_time_compare_query(
        self,
        split_columns: list[ColumnMeta],
        measures: list[Measure],
        time_bucket: str,
        compare_periods: Optional[list[str]] = None,
        limit: int = DEFAULT_MAX_ROWS,
    ) -> str:
        """Build a query with period-over-period time comparisons.

        Uses FILTER-based comparison strategy where each compare period
        adds filtered aggregate expressions to the same query.

        Args:
            split_columns: Columns to GROUP BY.
            measures: Aggregate measures.
            time_bucket: ISO 8601 duration for time bucketing.
            compare_periods: ISO 8601 durations to compare (e.g., ``["P1D", "P1W"]``).
            limit: Maximum result rows.

        Returns:
            SQL query string with comparison columns.
        """
        compare_periods = compare_periods or []

        select_parts: list[str] = []
        group_by_parts: list[str] = []

        # Split columns with time bucketing
        for i, col in enumerate(split_columns, start=1):
            if col.is_timestamp and time_bucket:
                expr = f"TIME_FLOOR({col.sql_ref}, '{time_bucket}')"
                select_parts.append(f'{expr} AS "{col.name}"')
            else:
                select_parts.append(f'{col.sql_ref} AS "{col.name}"')
            group_by_parts.append(str(i))

        # Main measures
        for measure in measures:
            select_parts.append(f'{measure.expression} AS "{measure.name}"')

        # Compare measures (using FILTER)
        for period in compare_periods:
            for measure in measures:
                col_name = f"{measure.name}:compare:{period}"
                filtered = (
                    f'{measure.expression} FILTER '
                    f'(WHERE "__time" >= CURRENT_TIMESTAMP - INTERVAL \'{period}\' '
                    f'AND "__time" < CURRENT_TIMESTAMP)'
                )
                select_parts.append(f'{filtered} AS "{col_name}"')

        sql_parts = [f"SELECT\n  {',\n  '.join(select_parts)}"]
        sql_parts.append(f"FROM ({self.source}) AS t")

        if self.where:
            sql_parts.append(f"WHERE {self.where}")

        if group_by_parts:
            sql_parts.append(f"GROUP BY {', '.join(group_by_parts)}")

        sql_parts.append(f"LIMIT {limit}")

        return "\n".join(sql_parts)
