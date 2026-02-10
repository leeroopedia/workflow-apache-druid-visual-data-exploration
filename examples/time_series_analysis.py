#!/usr/bin/env python3
"""
Example: Time series exploration with hourly buckets.

Demonstrates using the time_chart module parameters to explore
temporal patterns in Druid data with configurable time granularity.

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

    # Filter to last 7 days
    filters = FilterBuilder()
    filters.add_time_relative("__time", "P7D")

    # Build time-bucketed query
    builder = TableQueryBuilder(
        source=query_source.source,
        where=filters.build(),
    )

    query = builder.build(
        split_columns=[ColumnMeta("__time", "TIMESTAMP")],
        measures=[
            Measure("Edits", "COUNT(*)"),
            Measure("Editors", 'APPROX_COUNT_DISTINCT("user")'),
            Measure("Sum added", 'SUM("added")'),
        ],
        time_bucket="PT1H",
        order_by="__time",
        order_direction="ASC",
        limit=500,
    )

    print("Time Series Query:")
    print(query)
    print()

    rows = client.execute_sql(query)
    print(format_results(rows))
    print(f"\n({len(rows)} rows)")


if __name__ == "__main__":
    main()
