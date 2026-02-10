"""Output formatting for query results.

Supports table (ASCII), CSV, and JSON output formats.
"""

import csv
import io
import json
import logging
from typing import Any

from tabulate import tabulate

logger = logging.getLogger(__name__)


def format_results(
    rows: list[dict[str, Any]],
    output_format: str = "table",
    max_col_width: int = 40,
) -> str:
    """Format query result rows for display.

    Args:
        rows: List of dictionaries from the Druid SQL response.
        output_format: One of ``table``, ``csv``, or ``json``.
        max_col_width: Maximum column width for table output.

    Returns:
        Formatted string ready for display or file output.
    """
    if not rows:
        return "(no results)"

    if output_format == "json":
        return json.dumps(rows, indent=2, default=str)

    if output_format == "csv":
        return _format_csv(rows)

    return _format_table(rows, max_col_width)


def _format_table(rows: list[dict[str, Any]], max_col_width: int) -> str:
    """Format as an ASCII table using tabulate."""
    headers = list(rows[0].keys())

    # Truncate long values
    table_data = []
    for row in rows:
        table_row = []
        for header in headers:
            value = str(row.get(header, ""))
            if len(value) > max_col_width:
                value = value[: max_col_width - 3] + "..."
            table_row.append(value)
        table_data.append(table_row)

    return tabulate(table_data, headers=headers, tablefmt="simple")


def _format_csv(rows: list[dict[str, Any]]) -> str:
    """Format as CSV."""
    if not rows:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()
