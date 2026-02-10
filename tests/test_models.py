"""Tests for data models."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.column_meta import ColumnMeta
from src.models.explore_state import ExploreState, ModuleConfig
from src.models.measure import Measure
from src.models.query_source import QuerySource


def test_column_meta_types() -> None:
    assert ColumnMeta("added", "BIGINT").is_numeric
    assert ColumnMeta("__time", "TIMESTAMP").is_timestamp
    assert ColumnMeta("channel", "VARCHAR").is_string
    assert not ColumnMeta("channel", "VARCHAR").is_numeric


def test_column_sql_ref() -> None:
    col = ColumnMeta("channel", "VARCHAR")
    assert col.sql_ref == '"channel"'
    expr_col = ColumnMeta("total", "BIGINT", expression='"added" + "deleted"')
    assert expr_col.sql_ref == '"added" + "deleted"'


def test_measure_from_column_numeric() -> None:
    col = ColumnMeta("revenue", "BIGINT")
    measures = Measure.from_column(col)
    names = [m.name for m in measures]
    assert "Sum of revenue" in names
    assert "Min of revenue" in names
    assert "Max of revenue" in names


def test_measure_from_column_string() -> None:
    col = ColumnMeta("country", "VARCHAR")
    measures = Measure.from_column(col)
    assert len(measures) == 1
    assert "Count distinct" in measures[0].name


def test_measure_from_column_timestamp() -> None:
    col = ColumnMeta("__time", "TIMESTAMP")
    measures = Measure.from_column(col)
    names = [m.name for m in measures]
    assert "Min of __time" in names
    assert "Max of __time" in names


def test_query_source_from_datasource() -> None:
    metadata = [
        {"COLUMN_NAME": "__time", "DATA_TYPE": "TIMESTAMP"},
        {"COLUMN_NAME": "channel", "DATA_TYPE": "VARCHAR"},
        {"COLUMN_NAME": "added", "DATA_TYPE": "BIGINT"},
    ]
    qs = QuerySource.from_datasource("wikipedia", metadata)
    assert len(qs.columns) == 3
    assert qs.get_column("channel") is not None
    assert qs.get_column("nonexistent") is None
    assert len(qs.measures) > 1  # COUNT(*) + column measures


def test_query_source_column_lists() -> None:
    metadata = [
        {"COLUMN_NAME": "__time", "DATA_TYPE": "TIMESTAMP"},
        {"COLUMN_NAME": "channel", "DATA_TYPE": "VARCHAR"},
        {"COLUMN_NAME": "added", "DATA_TYPE": "BIGINT"},
    ]
    qs = QuerySource.from_datasource("test", metadata)
    assert "channel" in qs.column_names
    assert len(qs.numeric_columns) == 1
    assert len(qs.timestamp_columns) == 1
    assert len(qs.string_columns) == 1


def test_explore_state_serialization() -> None:
    state = ExploreState(
        source='SELECT * FROM "wiki"',
        where='"__time" >= CURRENT_TIMESTAMP - INTERVAL \'1\' DAY',
        timezone="America/New_York",
        modules=[ModuleConfig("bar_chart", {"split_column": "channel"})],
        layout="single",
    )
    d = state.to_dict()
    restored = ExploreState.from_dict(d)
    assert restored.source == state.source
    assert restored.where == state.where
    assert restored.timezone == state.timezone
    assert restored.layout == state.layout
    assert len(restored.modules) == 1
    assert restored.modules[0].module_id == "bar_chart"


def test_explore_state_immutable_updates() -> None:
    state = ExploreState(source='SELECT * FROM "wiki"')
    new_state = state.with_where('"added" > 100')
    assert state.where == ""
    assert new_state.where == '"added" > 100'
    assert new_state.source == state.source


def test_explore_state_json_roundtrip() -> None:
    state = ExploreState(
        source='SELECT * FROM "test"',
        where="1 = 1",
        modules=[ModuleConfig("time_chart", {"time_bucket": "PT1H"})],
    )
    json_str = state.to_json()
    restored = ExploreState.from_json(json_str)
    assert restored.source == state.source


if __name__ == "__main__":
    test_column_meta_types()
    test_column_sql_ref()
    test_measure_from_column_numeric()
    test_measure_from_column_string()
    test_measure_from_column_timestamp()
    test_query_source_from_datasource()
    test_query_source_column_lists()
    test_explore_state_serialization()
    test_explore_state_immutable_updates()
    test_explore_state_json_roundtrip()
    print("All model tests passed.")
