#!/usr/bin/env python3
"""
Interactive Druid visual data exploration from the command line.

Connects to a Druid broker, introspects a datasource, builds a SQL
query from exploration parameters, executes it, and displays the results.

Usage:
    python scripts/explore.py --datasource wikipedia
    python scripts/explore.py --datasource wikipedia --module grouping_table \
        --split channel --measure "COUNT(*)" --limit 20
    python scripts/explore.py --datasource wikipedia --module time_chart \
        --split __time --time-bucket PT1H --measure "COUNT(*)" --time-filter P1D
    python scripts/explore.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.client.druid_client import DruidClient, DruidQueryError
from src.filters.filter_builder import FilterBuilder
from src.macros.aggregate import rewrite_aggregate
from src.macros.max_data_time import rewrite_max_data_time
from src.models.column_meta import ColumnMeta
from src.models.measure import Measure
from src.models.query_source import QuerySource
from src.modules.module_registry import ModuleRegistry
from src.query_builder.table_query import TableQueryBuilder
from src.utils.config import load_config
from src.utils.formatter import format_results

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to YAML config file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--broker-url",
        default=None,
        help="Druid broker URL (overrides config)",
    )
    parser.add_argument(
        "--datasource",
        required=True,
        help="Druid datasource name to explore",
    )
    parser.add_argument(
        "--module",
        default="grouping_table",
        choices=ModuleRegistry.list_ids(),
        help="Visualization module type (default: grouping_table)",
    )
    parser.add_argument(
        "--split",
        nargs="*",
        default=[],
        help="Column(s) to GROUP BY (dimensions)",
    )
    parser.add_argument(
        "--measure",
        nargs="*",
        default=["COUNT(*)"],
        help='Aggregate measure expression(s) (default: "COUNT(*)")',
    )
    parser.add_argument(
        "--time-bucket",
        default=None,
        help="Time bucket granularity for time columns (ISO 8601 duration, e.g., PT1H)",
    )
    parser.add_argument(
        "--time-filter",
        default=None,
        help="Relative time filter duration (ISO 8601, e.g., P1D for last day)",
    )
    parser.add_argument(
        "--where",
        default=None,
        help="Additional SQL WHERE clause expression",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum rows to return (overrides config)",
    )
    parser.add_argument(
        "--output",
        choices=["table", "csv", "json"],
        default=None,
        help="Output format (default: table)",
    )
    parser.add_argument(
        "--show-sql",
        action="store_true",
        help="Print the generated SQL query before executing",
    )
    parser.add_argument(
        "--timezone",
        default=None,
        help="Timezone for time operations (default: UTC)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load configuration
    config = load_config(args.config)
    druid_config = config.get("druid", {})
    query_config = config.get("query", {})
    output_config = config.get("output", {})

    broker_url = args.broker_url or druid_config.get("broker_url", "http://localhost:8888")
    timezone = args.timezone or query_config.get("timezone", "UTC")
    max_rows = args.limit or query_config.get("max_rows", 10000)
    output_format = args.output or output_config.get("format", "table")
    max_col_width = output_config.get("max_col_width", 40)

    # Step 1: Datasource Selection
    logger.info("Step 1: Connecting to Druid at %s", broker_url)
    client = DruidClient(
        broker_url=broker_url,
        username=druid_config.get("username"),
        password=druid_config.get("password"),
        timeout=druid_config.get("timeout", 30),
    )

    logger.info("Step 1: Introspecting datasource '%s'", args.datasource)
    try:
        column_metadata = client.get_column_metadata(args.datasource)
    except DruidQueryError as e:
        logger.error("Failed to introspect datasource: %s", e)
        sys.exit(1)

    if not column_metadata:
        logger.error("Datasource '%s' not found or has no columns", args.datasource)
        sys.exit(1)

    query_source = QuerySource.from_datasource(args.datasource, column_metadata)
    logger.info(
        "Found %d columns and %d measures",
        len(query_source.columns),
        len(query_source.measures),
    )

    # Step 2: Filter Configuration
    logger.info("Step 2: Configuring filters")
    filter_builder = FilterBuilder()

    if args.time_filter:
        time_col = query_source.get_column("__time")
        if time_col:
            filter_builder.add_time_relative("__time", args.time_filter)
            logger.info("Added time filter: last %s", args.time_filter)
        else:
            logger.warning("No __time column found; skipping time filter")

    if args.where:
        filter_builder.add_custom(args.where)
        logger.info("Added custom WHERE: %s", args.where)

    where_clause = filter_builder.build()

    # Step 3: Module Selection
    logger.info("Step 3: Using module '%s'", args.module)
    module_def = ModuleRegistry.get(args.module)
    if module_def:
        logger.info("Module: %s - %s", module_def.title, module_def.description)

    # Step 4: Dimension and Measure Configuration
    logger.info("Step 4: Configuring dimensions and measures")

    split_columns: list[ColumnMeta] = []
    for col_name in args.split:
        col = query_source.get_column(col_name)
        if col:
            split_columns.append(col)
        else:
            logger.warning("Column '%s' not found in datasource, using as-is", col_name)
            split_columns.append(ColumnMeta(name=col_name, data_type="VARCHAR"))

    measures: list[Measure] = []
    for expr in args.measure:
        # Check if it references a named measure
        named = query_source.get_measure(expr)
        if named:
            measures.append(named)
        else:
            name = expr if len(expr) <= 30 else expr[:27] + "..."
            measures.append(Measure(name=name, expression=expr))

    time_bucket = args.time_bucket or query_config.get("time_bucket")

    # Step 5: Query Execution and Visualization
    logger.info("Step 5: Building and executing query")

    builder = TableQueryBuilder(
        source=query_source.source,
        where=where_clause or None,
        timezone=timezone,
    )

    if args.module == "record_table":
        columns = split_columns if split_columns else None
        query = builder.build_record_query(columns=columns, limit=max_rows)
    else:
        query = builder.build(
            split_columns=split_columns,
            measures=measures,
            time_bucket=time_bucket,
            order_by=measures[0].name if measures else None,
            order_direction="DESC",
            limit=max_rows,
        )

    # Apply macro rewrites
    query = rewrite_aggregate(query, query_source.measures)
    query = rewrite_max_data_time(query)

    if args.show_sql:
        print("\n--- Generated SQL ---")
        print(query)
        print("--- End SQL ---\n")

    context = {}
    if timezone != "UTC":
        context["sqlTimeZone"] = timezone

    try:
        rows = client.execute_sql(query, context=context if context else None)
    except DruidQueryError as e:
        logger.error("Query failed: %s", e)
        if args.show_sql:
            print("Query that failed:")
            print(query)
        sys.exit(1)

    logger.info("Received %d result row(s)", len(rows))

    # Step 6: Display results (Iterative Refinement - user re-runs with different params)
    print(format_results(rows, output_format=output_format, max_col_width=max_col_width))
    print(f"\n({len(rows)} rows)")


if __name__ == "__main__":
    main()
