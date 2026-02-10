#!/usr/bin/env python3
"""
Example: Data exploration with multiple filter types.

Demonstrates the filter builder with various filter patterns:
time-relative, values (IN), contains, regexp, and numeric range.

Prerequisites:
    - A running Druid cluster at http://localhost:8888
    - The 'wikipedia' example datasource loaded
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.client.druid_client import DruidClient
from src.filters.filter_builder import FilterBuilder
from src.models.column_meta import ColumnMeta
from src.models.measure import Measure
from src.models.query_source import QuerySource
from src.query_builder.table_query import TableQueryBuilder
from src.utils.formatter import format_results


def main() -> None:
    client = DruidClient("http://localhost:8888")
    column_metadata = client.get_column_metadata("wikipedia")
    query_source = QuerySource.from_datasource("wikipedia", column_metadata)

    # Build complex filter
    filters = FilterBuilder()
    filters.add_time_relative("__time", "P7D")
    filters.add_values("channel", ["#en.wikipedia", "#de.wikipedia", "#fr.wikipedia"])
    filters.add_number_range("added", range_min=10)

    print("Filter WHERE clause:")
    print(f"  {filters.build()}\n")

    builder = TableQueryBuilder(
        source=query_source.source,
        where=filters.build(),
    )

    query = builder.build(
        split_columns=[
            ColumnMeta("channel", "VARCHAR"),
            ColumnMeta("namespace", "VARCHAR"),
        ],
        measures=[
            Measure("Edits", "COUNT(*)"),
            Measure("Sum added", 'SUM("added")'),
            Measure("Unique pages", 'APPROX_COUNT_DISTINCT("page")'),
        ],
        order_by="Edits",
        order_direction="DESC",
        limit=50,
    )

    print("Filtered Query:")
    print(query)
    print()

    rows = client.execute_sql(query)
    print(format_results(rows))
    print(f"\n({len(rows)} rows)")


if __name__ == "__main__":
    main()
