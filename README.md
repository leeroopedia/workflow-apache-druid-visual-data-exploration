# Apache Druid Visual Data Exploration

> Programmatic visual data exploration against Apache Druid — the web console's Explore view as a scriptable Python SDK.

## Overview

### What is this?

A Python toolkit that replicates the 6-step visual data exploration workflow from the Apache Druid web console. Instead of clicking through the web UI, you configure datasource selection, filters, visualization modules, dimensions, and measures through Python code or CLI commands, and Druid SQL queries are generated and executed automatically.

### Why use this?

The Druid web console's Explore view is powerful for interactive analysis, but it can't be scripted, automated, or integrated into data pipelines. This project bridges that gap by exposing the same exploration workflow as a Python API:

- Automate recurring data exploration queries
- Integrate Druid visual analytics into notebooks or CI/CD pipelines
- Prototype exploration queries from the command line before building dashboards
- Learn how the Druid Explore view translates user interactions into SQL

### When to use this?

- You need to explore Druid datasources programmatically without the web console
- You want to build automated reports with aggregation, filtering, and time bucketing
- You're learning Druid SQL and want to see how visual exploration maps to queries
- You want scriptable, reproducible data analysis against Druid

**Example use cases:**
- Hourly metrics reports over sliding time windows
- Ad hoc investigation of data quality issues in Druid datasources
- Automated data profiling (column types, value distributions, cardinality)

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running Apache Druid cluster (the broker must be reachable)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-apache-druid-visual-data-exploration.git
cd workflow-apache-druid-visual-data-exploration
pip install -r requirements.txt
```

### Basic Usage

```bash
# List available datasources
python scripts/list_datasources.py --broker-url http://localhost:8888

# Explore a datasource — top channels by edit count
python scripts/explore.py \
  --datasource wikipedia \
  --split channel \
  --measure "COUNT(*)" \
  --limit 20 \
  --show-sql

# Time series with hourly buckets over the last day
python scripts/explore.py \
  --datasource wikipedia \
  --module time_chart \
  --split __time \
  --time-bucket PT1H \
  --measure "COUNT(*)" \
  --time-filter P1D \
  --show-sql

# Filtered exploration with multiple dimensions
python scripts/explore.py \
  --datasource wikipedia \
  --split channel namespace \
  --measure "COUNT(*)" 'SUM("added")' \
  --where '"channel" IN ('\''#en.wikipedia'\'', '\''#de.wikipedia'\'')' \
  --time-filter P7D \
  --output json
```

---

## Project Structure

```
workflow-apache-druid-visual-data-exploration/
├── README.md
├── requirements.txt
├── config/
│   └── default.yaml           # Default Druid connection and query settings
├── src/
│   ├── __init__.py
│   ├── client/                # Druid SQL client and schema introspection
│   │   ├── __init__.py
│   │   └── druid_client.py    # DruidClient: SQL execution, INFORMATION_SCHEMA queries
│   ├── models/                # Data models for exploration state
│   │   ├── __init__.py
│   │   ├── column_meta.py     # ColumnMeta: column name, type, expression
│   │   ├── measure.py         # Measure: aggregate expressions with auto-detection
│   │   ├── query_source.py    # QuerySource: introspected datasource with columns/measures
│   │   └── explore_state.py   # ExploreState: full session state (serializable)
│   ├── query_builder/         # SQL query generation from exploration parameters
│   │   ├── __init__.py
│   │   └── table_query.py     # TableQueryBuilder: GROUP BY, TIME_FLOOR, ORDER BY
│   ├── filters/               # WHERE clause construction
│   │   ├── __init__.py
│   │   └── filter_builder.py  # FilterBuilder: time, values, contains, regexp, range
│   ├── macros/                # Query macro expansion
│   │   ├── __init__.py
│   │   ├── aggregate.py       # AGGREGATE('name') -> actual SQL expression
│   │   └── max_data_time.py   # MAX_DATA_TIME() -> timestamp literal
│   ├── modules/               # Visualization module registry
│   │   ├── __init__.py
│   │   └── module_registry.py # 6 module types: time_chart, bar_chart, pie_chart, etc.
│   └── utils/                 # Configuration and output formatting
│       ├── __init__.py
│       ├── config.py          # YAML config loader with deep merge
│       └── formatter.py       # Table, CSV, JSON output formatting
├── scripts/
│   ├── explore.py             # Main CLI entry point (all 6 workflow steps)
│   └── list_datasources.py    # Datasource discovery and column inspection
├── examples/
│   ├── basic_exploration.py   # Step-by-step exploration walkthrough
│   ├── time_series_analysis.py # Time-bucketed analysis example
│   └── filtered_exploration.py # Multi-filter exploration example
└── tests/
    ├── test_query_builder.py  # Query generation tests
    ├── test_filters.py        # Filter builder tests
    ├── test_models.py         # Data model tests
    └── test_macros.py         # Macro expansion tests
```

**Why this structure?**

This is a **data exploration SDK** that mirrors the architecture of the Druid web console's Explore view. The source code is organized by responsibility: `client/` handles Druid communication, `models/` captures the exploration state, `query_builder/` generates SQL, `filters/` constructs WHERE clauses, `macros/` expands query macros, and `modules/` defines visualization types. This separation makes it straightforward to extend (e.g., add a new filter type or visualization module) without modifying unrelated code.

---

## Configuration

Edit `config/default.yaml` or pass `--config path/to/custom.yaml` to override settings.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `druid.broker_url` | Druid Broker URL | `http://localhost:8888` |
| `druid.username` | Basic auth username | `null` |
| `druid.password` | Basic auth password | `null` |
| `druid.timeout` | Request timeout (seconds) | `30` |
| `query.max_rows` | Maximum rows per query | `10000` |
| `query.timezone` | Default timezone | `UTC` |
| `query.time_bucket` | Default time bucketing | `PT1H` |
| `output.format` | Output format (`table`, `csv`, `json`) | `table` |

---

## Detailed Usage

### Step-by-Step Guide

The exploration workflow follows 6 steps, matching the Druid web console's Explore view:

**Step 1 — Datasource Selection:** Connect to the Druid broker and introspect a datasource to discover its columns, data types, and auto-detect sensible aggregate measures.

```bash
python scripts/list_datasources.py --datasource wikipedia
```

**Step 2 — Filter Configuration:** Define filters to restrict the data before aggregation. Supports time-relative ranges, value sets, substring matching, regex, and numeric ranges.

```bash
python scripts/explore.py --datasource wikipedia --time-filter P1D --where '"added" > 100'
```

**Step 3 — Module Selection:** Choose a visualization module type that determines the query structure. Available: `time_chart`, `bar_chart`, `pie_chart`, `grouping_table`, `record_table`, `multi_axis_chart`.

**Step 4 — Dimension and Measure Configuration:** Select columns for GROUP BY (dimensions) and aggregate expressions (measures).

**Step 5 — Query Execution:** The SDK builds a Druid SQL query, expands any macros (`AGGREGATE()`, `MAX_DATA_TIME()`), and executes it.

**Step 6 — Iterative Refinement:** Adjust parameters and re-run. Use `--show-sql` to see the generated query and iterate on your exploration.

### Advanced Options

```bash
# Output as JSON for pipeline integration
python scripts/explore.py --datasource wikipedia --split channel \
  --measure "COUNT(*)" --output json

# Custom timezone
python scripts/explore.py --datasource wikipedia --split __time \
  --time-bucket PT1H --measure "COUNT(*)" --timezone "America/New_York"

# Multiple measures
python scripts/explore.py --datasource wikipedia --split channel \
  --measure "COUNT(*)" 'SUM("added")' 'APPROX_COUNT_DISTINCT("user")'
```

### Python API Usage

```python
from src.client.druid_client import DruidClient
from src.models.query_source import QuerySource
from src.models.column_meta import ColumnMeta
from src.models.measure import Measure
from src.filters.filter_builder import FilterBuilder
from src.query_builder.table_query import TableQueryBuilder

# Connect and introspect
client = DruidClient("http://localhost:8888")
metadata = client.get_column_metadata("wikipedia")
qs = QuerySource.from_datasource("wikipedia", metadata)

# Build filters
filters = FilterBuilder()
filters.add_time_relative("__time", "P1D")
filters.add_values("channel", ["#en.wikipedia"])

# Build and execute query
builder = TableQueryBuilder(source=qs.source, where=filters.build())
sql = builder.build(
    split_columns=[ColumnMeta("page", "VARCHAR")],
    measures=[Measure("Edits", "COUNT(*)")],
    order_by="Edits",
    limit=10,
)
rows = client.execute_sql(sql)
```

---

## Development

### Running Tests

```bash
# Run all tests (no Druid cluster required)
python tests/test_query_builder.py
python tests/test_filters.py
python tests/test_models.py
python tests/test_macros.py

# Or with pytest
pip install pytest
pytest tests/
```

### Code Style

The project uses standard Python conventions with type hints on all function signatures.

---

## References

- [Apache Druid](https://github.com/apache/druid) — the source repository this workflow is derived from
- [Druid SQL Reference](https://druid.apache.org/docs/latest/querying/sql.html) — SQL syntax supported by the query builder
- [Druid Web Console Guide](https://druid.apache.org/docs/latest/operations/web-console.html) — documentation for the Explore view this project replicates

---

## License

Apache License 2.0
