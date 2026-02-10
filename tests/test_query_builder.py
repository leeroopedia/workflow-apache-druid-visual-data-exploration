"""Tests for the SQL query builder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.column_meta import ColumnMeta
from src.models.measure import Measure
from src.query_builder.table_query import TableQueryBuilder


def test_basic_aggregation_query() -> None:
    builder = TableQueryBuilder(source='SELECT * FROM "wikipedia"')
    query = builder.build(
        split_columns=[ColumnMeta("channel", "VARCHAR")],
        measures=[Measure("Count", "COUNT(*)")],
        order_by="Count",
        order_direction="DESC",
        limit=10,
    )
    assert "GROUP BY" in query
    assert "COUNT(*)" in query
    assert 'FROM (SELECT * FROM "wikipedia") AS t' in query
    assert "LIMIT 10" in query
    assert "ORDER BY" in query


def test_time_bucketed_query() -> None:
    builder = TableQueryBuilder(source='SELECT * FROM "wikipedia"')
    query = builder.build(
        split_columns=[ColumnMeta("__time", "TIMESTAMP")],
        measures=[Measure("Count", "COUNT(*)")],
        time_bucket="PT1H",
        order_by="__time",
        order_direction="ASC",
        limit=100,
    )
    assert "TIME_FLOOR" in query
    assert "PT1H" in query
    assert "GROUP BY 1" in query


def test_where_clause() -> None:
    builder = TableQueryBuilder(
        source='SELECT * FROM "wikipedia"',
        where='"channel" = \'#en.wikipedia\'',
    )
    query = builder.build(
        measures=[Measure("Count", "COUNT(*)")],
    )
    assert "WHERE" in query
    assert "#en.wikipedia" in query


def test_record_query() -> None:
    builder = TableQueryBuilder(source='SELECT * FROM "wikipedia"')
    query = builder.build_record_query(limit=50)
    assert "SELECT *" in query
    assert "LIMIT 50" in query
    assert "GROUP BY" not in query


def test_record_query_with_columns() -> None:
    columns = [
        ColumnMeta("channel", "VARCHAR"),
        ColumnMeta("page", "VARCHAR"),
    ]
    builder = TableQueryBuilder(source='SELECT * FROM "wikipedia"')
    query = builder.build_record_query(columns=columns, limit=50)
    assert '"channel"' in query
    assert '"page"' in query
    assert "LIMIT 50" in query


def test_empty_query_selects_star() -> None:
    builder = TableQueryBuilder(source='SELECT * FROM "wikipedia"')
    query = builder.build()
    assert "SELECT\n  *" in query


def test_multiple_split_columns() -> None:
    builder = TableQueryBuilder(source='SELECT * FROM "wikipedia"')
    query = builder.build(
        split_columns=[
            ColumnMeta("channel", "VARCHAR"),
            ColumnMeta("namespace", "VARCHAR"),
        ],
        measures=[Measure("Count", "COUNT(*)")],
    )
    assert "GROUP BY 1, 2" in query


if __name__ == "__main__":
    test_basic_aggregation_query()
    test_time_bucketed_query()
    test_where_clause()
    test_record_query()
    test_record_query_with_columns()
    test_empty_query_selects_star()
    test_multiple_split_columns()
    print("All query builder tests passed.")
