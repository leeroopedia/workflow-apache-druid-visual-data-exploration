"""Column metadata model for representing datasource columns.

Mirrors the ExpressionMeta concept from the Druid web console, capturing
a column's name, SQL data type, and optional expression.
"""

from dataclasses import dataclass, field
from typing import Optional


# Data type categories used for determining available aggregations and filters
NUMERIC_TYPES = {"BIGINT", "FLOAT", "DOUBLE", "LONG", "DECIMAL", "INTEGER", "SMALLINT", "TINYINT"}
TIMESTAMP_TYPES = {"TIMESTAMP"}
STRING_TYPES = {"VARCHAR", "CHAR"}
COMPLEX_TYPES = {"OTHER", "COMPLEX"}


@dataclass(frozen=True)
class ColumnMeta:
    """Metadata for a single column in a query source.

    Attributes:
        name: Column name as it appears in query results.
        data_type: SQL data type (e.g., ``VARCHAR``, ``BIGINT``, ``TIMESTAMP``).
        expression: Optional SQL expression if this is a derived column.
    """

    name: str
    data_type: str
    expression: Optional[str] = field(default=None)

    @property
    def is_numeric(self) -> bool:
        """Whether the column has a numeric data type."""
        return self.data_type.upper() in NUMERIC_TYPES

    @property
    def is_timestamp(self) -> bool:
        """Whether the column has a timestamp data type."""
        return self.data_type.upper() in TIMESTAMP_TYPES

    @property
    def is_string(self) -> bool:
        """Whether the column has a string data type."""
        return self.data_type.upper() in STRING_TYPES

    @property
    def sql_ref(self) -> str:
        """SQL reference for this column — the expression if set, otherwise quoted name."""
        if self.expression:
            return self.expression
        return f'"{self.name}"'

    def __str__(self) -> str:
        return f"{self.name} ({self.data_type})"
