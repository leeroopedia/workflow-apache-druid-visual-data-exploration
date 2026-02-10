#!/usr/bin/env python3
"""
List all available Druid datasources and their column metadata.

Usage:
    python scripts/list_datasources.py
    python scripts/list_datasources.py --broker-url http://druid-broker:8888
    python scripts/list_datasources.py --datasource wikipedia  # Show columns for one datasource
    python scripts/list_datasources.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.client.druid_client import DruidClient, DruidQueryError
from src.models.query_source import QuerySource
from src.utils.config import load_config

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
        "--config", default=None, help="Path to YAML config file",
    )
    parser.add_argument(
        "--broker-url", default=None, help="Druid broker URL (overrides config)",
    )
    parser.add_argument(
        "--datasource", default=None,
        help="Show detailed column info for a specific datasource",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    druid_config = config.get("druid", {})
    broker_url = args.broker_url or druid_config.get("broker_url", "http://localhost:8888")

    client = DruidClient(
        broker_url=broker_url,
        username=druid_config.get("username"),
        password=druid_config.get("password"),
        timeout=druid_config.get("timeout", 30),
    )

    try:
        if args.datasource:
            _show_datasource_details(client, args.datasource)
        else:
            _list_all_datasources(client)
    except DruidQueryError as e:
        logger.error("Failed: %s", e)
        sys.exit(1)


def _list_all_datasources(client: DruidClient) -> None:
    """List all datasources."""
    datasources = client.list_datasources()
    if not datasources:
        print("No datasources found.")
        return

    print(f"Found {len(datasources)} datasource(s):\n")
    for ds in datasources:
        print(f"  - {ds}")
    print(f"\nUse --datasource <name> to see column details.")


def _show_datasource_details(client: DruidClient, datasource: str) -> None:
    """Show column and measure details for a datasource."""
    columns = client.get_column_metadata(datasource)
    if not columns:
        print(f"Datasource '{datasource}' not found or has no columns.")
        return

    query_source = QuerySource.from_datasource(datasource, columns)

    print(f"Datasource: {datasource}")
    print(f"{'=' * 60}")

    print(f"\nColumns ({len(query_source.columns)}):")
    for col in query_source.columns:
        print(f"  {col.name:<30} {col.data_type}")

    print(f"\nAuto-detected Measures ({len(query_source.measures)}):")
    for measure in query_source.measures:
        print(f"  {measure.name:<30} {measure.expression}")


if __name__ == "__main__":
    main()
