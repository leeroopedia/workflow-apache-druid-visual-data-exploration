"""Query macro expansion for AGGREGATE() and MAX_DATA_TIME()."""

from src.macros.aggregate import rewrite_aggregate
from src.macros.max_data_time import rewrite_max_data_time

__all__ = ["rewrite_aggregate", "rewrite_max_data_time"]
