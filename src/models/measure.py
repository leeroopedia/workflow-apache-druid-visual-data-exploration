"""Measure model for representing aggregate expressions.

Replicates the Measure class from the Druid web console, including
automatic measure generation from column types and the AGGREGATE()
macro pattern for referencing saved measures.
"""

from dataclasses import dataclass, field
from typing import Optional

from src.models.column_meta import ColumnMeta


@dataclass(frozen=True)
class Measure:
    """An aggregate measure definition.

    Attributes:
        name: Display name for the measure (e.g., ``Sum of revenue``).
        expression: SQL aggregate expression (e.g., ``SUM("revenue")``).
        column_name: Name of the source column, if derived from a single column.
    """

    name: str
    expression: str
    column_name: Optional[str] = field(default=None)

    @staticmethod
    def count() -> "Measure":
        """Create a COUNT(*) measure."""
        return Measure(name="Count", expression="COUNT(*)")

    @staticmethod
    def from_column(column: ColumnMeta) -> list["Measure"]:
        """Generate sensible aggregate measures for a column based on its type.

        Mirrors the ``Measure.getPossibleMeasuresForColumn()`` logic from the
        Druid web console.

        Args:
            column: Column metadata.

        Returns:
            List of applicable measures for the column type.
        """
        measures: list[Measure] = []
        col_ref = column.sql_ref

        if column.is_timestamp:
            measures.extend([
                Measure(
                    name=f"Min of {column.name}",
                    expression=f"MIN({col_ref})",
                    column_name=column.name,
                ),
                Measure(
                    name=f"Max of {column.name}",
                    expression=f"MAX({col_ref})",
                    column_name=column.name,
                ),
            ])
        elif column.is_numeric:
            measures.extend([
                Measure(
                    name=f"Sum of {column.name}",
                    expression=f"SUM({col_ref})",
                    column_name=column.name,
                ),
                Measure(
                    name=f"Min of {column.name}",
                    expression=f"MIN({col_ref})",
                    column_name=column.name,
                ),
                Measure(
                    name=f"Max of {column.name}",
                    expression=f"MAX({col_ref})",
                    column_name=column.name,
                ),
                Measure(
                    name=f"Avg of {column.name}",
                    expression=f"AVG({col_ref})",
                    column_name=column.name,
                ),
                Measure(
                    name=f"Count distinct {column.name}",
                    expression=f"APPROX_COUNT_DISTINCT({col_ref})",
                    column_name=column.name,
                ),
            ])
        elif column.is_string:
            measures.append(
                Measure(
                    name=f"Count distinct {column.name}",
                    expression=f"APPROX_COUNT_DISTINCT({col_ref})",
                    column_name=column.name,
                )
            )

        return measures

    @property
    def aggregate_ref(self) -> str:
        """Return an AGGREGATE('name') reference to this measure.

        Used in the macro system to reference saved measures by name.
        """
        return f"AGGREGATE('{self.name}')"

    def __str__(self) -> str:
        return f"{self.name}: {self.expression}"
