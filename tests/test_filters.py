"""Tests for the filter builder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.filters.filter_builder import FilterBuilder


def test_time_relative_filter() -> None:
    builder = FilterBuilder()
    builder.add_time_relative("__time", "P1D")
    result = builder.build()
    assert "CURRENT_TIMESTAMP" in result
    assert "P1D" in result


def test_values_filter() -> None:
    builder = FilterBuilder()
    builder.add_values("channel", ["#en.wikipedia", "#de.wikipedia"])
    result = builder.build()
    assert "IN" in result
    assert "#en.wikipedia" in result
    assert "#de.wikipedia" in result


def test_contains_filter() -> None:
    builder = FilterBuilder()
    builder.add_contains("page", "Python")
    result = builder.build()
    assert "LIKE" in result
    assert "Python" in result


def test_regexp_filter() -> None:
    builder = FilterBuilder()
    builder.add_regexp("page", "^Wiki.*")
    result = builder.build()
    assert "REGEXP_LIKE" in result
    assert "^Wiki.*" in result


def test_number_range_filter() -> None:
    builder = FilterBuilder()
    builder.add_number_range("added", range_min=10, range_max=1000)
    result = builder.build()
    assert ">= 10" in result
    assert "<= 1000" in result


def test_negated_filter() -> None:
    builder = FilterBuilder()
    builder.add_values("channel", ["#test"], negate=True)
    result = builder.build()
    assert "NOT IN" in result


def test_combined_filters() -> None:
    builder = FilterBuilder()
    builder.add_time_relative("__time", "P7D")
    builder.add_values("channel", ["#en.wikipedia"])
    result = builder.build()
    assert " AND " in result


def test_empty_builder() -> None:
    builder = FilterBuilder()
    result = builder.build()
    assert result == ""


def test_custom_filter() -> None:
    builder = FilterBuilder()
    builder.add_custom('"added" > 100 AND "deleted" < 50')
    result = builder.build()
    assert '"added" > 100' in result


def test_clear_filters() -> None:
    builder = FilterBuilder()
    builder.add_time_relative("__time", "P1D")
    assert builder.build() != ""
    builder.clear()
    assert builder.build() == ""


if __name__ == "__main__":
    test_time_relative_filter()
    test_values_filter()
    test_contains_filter()
    test_regexp_filter()
    test_number_range_filter()
    test_negated_filter()
    test_combined_filters()
    test_empty_builder()
    test_custom_filter()
    test_clear_filters()
    print("All filter tests passed.")
