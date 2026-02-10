"""MAX_DATA_TIME() macro rewriter.

Replaces ``MAX_DATA_TIME()`` calls with the actual maximum data timestamp
from the datasource. This is used in time-relative filters to anchor
them to the latest available data rather than the current wall-clock time.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

MAX_DATA_TIME_PATTERN = re.compile(r"MAX_DATA_TIME\(\s*\)")


def rewrite_max_data_time(
    query: str,
    max_time: Optional[str] = None,
) -> str:
    """Replace MAX_DATA_TIME() calls with a timestamp literal or CURRENT_TIMESTAMP.

    Args:
        query: SQL query string potentially containing MAX_DATA_TIME() calls.
        max_time: The actual max data time as an ISO timestamp string.
            If None, falls back to ``CURRENT_TIMESTAMP``.

    Returns:
        Query with MAX_DATA_TIME() replaced.

    Example::

        query = "WHERE __time >= MAX_DATA_TIME() - INTERVAL '1' DAY"
        result = rewrite_max_data_time(query, "2025-01-15T12:00:00Z")
        # result: "WHERE __time >= TIMESTAMP '2025-01-15T12:00:00Z' - INTERVAL '1' DAY"
    """
    if not MAX_DATA_TIME_PATTERN.search(query):
        return query

    if max_time:
        replacement = f"TIMESTAMP '{max_time}'"
    else:
        replacement = "CURRENT_TIMESTAMP"

    rewritten = MAX_DATA_TIME_PATTERN.sub(replacement, query)
    logger.info("Replaced MAX_DATA_TIME() with %s", replacement)
    return rewritten
