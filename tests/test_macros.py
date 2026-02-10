"""Tests for query macro expansion."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.macros.aggregate import find_aggregate_references, rewrite_aggregate
from src.macros.max_data_time import rewrite_max_data_time
from src.models.measure import Measure


def test_rewrite_aggregate_simple() -> None:
    measures = [Measure("Revenue", 'SUM("revenue")')]
    query = "SELECT AGGREGATE('Revenue') FROM t"
    result = rewrite_aggregate(query, measures)
    assert 'SUM("revenue")' in result
    assert "AGGREGATE" not in result


def test_rewrite_aggregate_multiple() -> None:
    measures = [
        Measure("Revenue", 'SUM("revenue")'),
        Measure("Cost", 'SUM("cost")'),
    ]
    query = "SELECT AGGREGATE('Revenue') - AGGREGATE('Cost') AS profit FROM t"
    result = rewrite_aggregate(query, measures)
    assert 'SUM("revenue")' in result
    assert 'SUM("cost")' in result
    assert "AGGREGATE" not in result


def test_rewrite_aggregate_unknown_measure() -> None:
    measures = [Measure("Revenue", 'SUM("revenue")')]
    query = "SELECT AGGREGATE('Unknown') FROM t"
    try:
        rewrite_aggregate(query, measures)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Unknown" in str(e)


def test_rewrite_aggregate_no_macros() -> None:
    measures = [Measure("Revenue", 'SUM("revenue")')]
    query = "SELECT COUNT(*) FROM t"
    result = rewrite_aggregate(query, measures)
    assert result == query


def test_find_aggregate_references() -> None:
    query = "SELECT AGGREGATE('Revenue') + AGGREGATE('Cost') FROM t"
    refs = find_aggregate_references(query)
    assert refs == ["Revenue", "Cost"]


def test_rewrite_max_data_time_with_value() -> None:
    query = "WHERE __time >= MAX_DATA_TIME() - INTERVAL '1' DAY"
    result = rewrite_max_data_time(query, "2025-01-15T12:00:00Z")
    assert "TIMESTAMP '2025-01-15T12:00:00Z'" in result
    assert "MAX_DATA_TIME" not in result


def test_rewrite_max_data_time_fallback() -> None:
    query = "WHERE __time >= MAX_DATA_TIME() - INTERVAL '1' DAY"
    result = rewrite_max_data_time(query)
    assert "CURRENT_TIMESTAMP" in result
    assert "MAX_DATA_TIME" not in result


def test_rewrite_max_data_time_no_macro() -> None:
    query = "WHERE __time >= CURRENT_TIMESTAMP"
    result = rewrite_max_data_time(query)
    assert result == query


if __name__ == "__main__":
    test_rewrite_aggregate_simple()
    test_rewrite_aggregate_multiple()
    test_rewrite_aggregate_unknown_measure()
    test_rewrite_aggregate_no_macros()
    test_find_aggregate_references()
    test_rewrite_max_data_time_with_value()
    test_rewrite_max_data_time_fallback()
    test_rewrite_max_data_time_no_macro()
    print("All macro tests passed.")
