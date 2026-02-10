"""AGGREGATE() macro rewriter.

Replaces ``AGGREGATE('measure_name')`` references in SQL queries with the
actual aggregate expressions from the measure definitions. This mirrors
the ``rewriteAggregate()`` function from the Druid web console.
"""

import logging
import re
from typing import Optional

from src.models.measure import Measure

logger = logging.getLogger(__name__)

# Pattern matching AGGREGATE('measure_name') calls
AGGREGATE_PATTERN = re.compile(r"AGGREGATE\(\s*'([^']+)'\s*\)")


def rewrite_aggregate(
    query: str,
    measures: list[Measure],
) -> str:
    """Replace AGGREGATE() macro calls with actual measure expressions.

    Scans the query for ``AGGREGATE('measure_name')`` calls and replaces
    each with the corresponding measure's SQL expression.

    Args:
        query: SQL query string potentially containing AGGREGATE() calls.
        measures: Available measures to resolve references against.

    Returns:
        Query with AGGREGATE() calls replaced by actual expressions.

    Raises:
        ValueError: If an AGGREGATE() references an unknown measure.

    Example::

        measures = [Measure("Revenue", "SUM(\\"revenue\\")")]
        query = "SELECT AGGREGATE('Revenue') FROM t"
        result = rewrite_aggregate(query, measures)
        # result: 'SELECT SUM("revenue") FROM t'
    """
    measure_map = {m.name: m for m in measures}

    def _replace(match: re.Match) -> str:
        measure_name = match.group(1)
        measure = measure_map.get(measure_name)
        if measure is None:
            raise ValueError(
                f"AGGREGATE references unknown measure '{measure_name}'. "
                f"Available measures: {list(measure_map.keys())}"
            )
        logger.debug("Expanding AGGREGATE('%s') -> %s", measure_name, measure.expression)
        return measure.expression

    rewritten = AGGREGATE_PATTERN.sub(_replace, query)

    if rewritten != query:
        num_replacements = len(AGGREGATE_PATTERN.findall(query))
        logger.info("Expanded %d AGGREGATE() macro(s) in query", num_replacements)

    return rewritten


def find_aggregate_references(query: str) -> list[str]:
    """Find all AGGREGATE() measure references in a query.

    Args:
        query: SQL query string.

    Returns:
        List of referenced measure names.
    """
    return AGGREGATE_PATTERN.findall(query)
