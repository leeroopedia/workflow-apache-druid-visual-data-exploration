#!/usr/bin/env python3
"""
Example: Basic data exploration workflow.

Demonstrates the 6-step visual data exploration process programmatically:

1. Select a datasource
2. Configure filters
3. Choose a visualization module
4. Set dimensions and measures
5. Build and execute the query
6. Format and display results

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
    # --- Step 1: Datasource Selection ---
    print("Step 1: Selecting datasource 'wikipedia'")
    client = DruidClient("http://localhost:8888")
    column_metadata = client.get_column_metadata("wikipedia")
    query_source = QuerySource.from_datasource("wikipedia", column_metadata)
    print(f"  Found {len(query_source.columns)} columns, {len(query_source.measures)} measures\n")

    # --- Step 2: Filter Configuration ---
    print("Step 2: Adding time filter (last 1 day)")
    filters = FilterBuilder()
    filters.add_time_relative("__time", "P1D")
    where = filters.build()
    print(f"  WHERE: {where}\n")

    # --- Step 3: Module Selection ---
    print("Step 3: Using 'grouping_table' module\n")

    # --- Step 4: Dimension and Measure Configuration ---
    print("Step 4: Configuring dimensions and measures")
    split_columns = [ColumnMeta("channel", "VARCHAR")]
    measures = [
        Measure("Edits", "COUNT(*)"),
        Measure("Sum of added", 'SUM("added")'),
    ]
    print(f"  Dimensions: {[c.name for c in split_columns]}")
    print(f"  Measures: {[m.name for m in measures]}\n")

    # --- Step 5: Query Execution ---
    print("Step 5: Building and executing query")
    builder = TableQueryBuilder(
        source=query_source.source,
        where=where,
    )
    query = builder.build(
        split_columns=split_columns,
        measures=measures,
        order_by="Edits",
        order_direction="DESC",
        limit=20,
    )
    print(f"  SQL:\n  {query}\n")

    rows = client.execute_sql(query)

    # --- Step 6: Display Results ---
    print("Step 6: Results\n")
    print(format_results(rows))
    print(f"\n({len(rows)} rows)")


if __name__ == "__main__":
    main()
