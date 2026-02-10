"""Druid SQL client for executing queries and introspecting datasources.

Handles communication with the Druid Broker SQL endpoint, including
INFORMATION_SCHEMA introspection for datasource discovery and column
metadata extraction.
"""

import logging
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)


class DruidClient:
    """Client for interacting with an Apache Druid cluster via the SQL API.

    Args:
        broker_url: Base URL of the Druid Broker (e.g., ``http://localhost:8888``).
        username: Optional username for basic authentication.
        password: Optional password for basic authentication.
        timeout: Request timeout in seconds.

    Example::

        client = DruidClient("http://localhost:8888")
        tables = client.list_datasources()
        result = client.execute_sql("SELECT COUNT(*) FROM wikipedia")
    """

    SQL_ENDPOINT = "/druid/v2/sql"

    def __init__(
        self,
        broker_url: str,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = 30,
    ) -> None:
        self.broker_url = broker_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        if username and password:
            self._session.auth = (username, password)
        self._session.headers.update({"Content-Type": "application/json"})

    def execute_sql(
        self,
        query: str,
        context: Optional[dict[str, Any]] = None,
        parameters: Optional[list[dict[str, Any]]] = None,
    ) -> list[dict[str, Any]]:
        """Execute a Druid SQL query and return result rows.

        Args:
            query: SQL query string.
            context: Optional query context parameters (e.g., ``sqlTimeZone``).
            parameters: Optional parameterized query values.

        Returns:
            List of dictionaries, one per result row.

        Raises:
            DruidQueryError: If the query fails.
        """
        payload: dict[str, Any] = {
            "query": query,
            "resultFormat": "objectLines",
        }
        if context:
            payload["context"] = context
        if parameters:
            payload["parameters"] = parameters

        url = f"{self.broker_url}{self.SQL_ENDPOINT}"
        logger.debug("Executing SQL query: %s", query[:200])

        response = self._session.post(url, json=payload, timeout=self.timeout)
        if response.status_code != 200:
            error_body = response.text
            raise DruidQueryError(
                f"Query failed with status {response.status_code}: {error_body}",
                status_code=response.status_code,
                error_body=error_body,
            )

        rows = []
        for line in response.text.strip().split("\n"):
            if line:
                import json
                rows.append(json.loads(line))
        return rows

    def list_datasources(self) -> list[str]:
        """List all available Druid datasources.

        Queries ``INFORMATION_SCHEMA.TABLES`` filtered to the ``druid`` schema.

        Returns:
            Sorted list of datasource names.
        """
        query = (
            "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
            "WHERE TABLE_SCHEMA = 'druid' "
            "ORDER BY TABLE_NAME"
        )
        rows = self.execute_sql(query)
        return [row["TABLE_NAME"] for row in rows]

    def get_column_metadata(self, datasource: str) -> list[dict[str, str]]:
        """Get column metadata for a datasource.

        Queries ``INFORMATION_SCHEMA.COLUMNS`` for the given datasource,
        returning column names and their SQL data types.

        Args:
            datasource: Name of the Druid datasource.

        Returns:
            List of dicts with ``COLUMN_NAME`` and ``DATA_TYPE`` keys.
        """
        query = (
            "SELECT COLUMN_NAME, DATA_TYPE "
            "FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = 'druid' AND TABLE_NAME = '{}' "
            "ORDER BY ORDINAL_POSITION"
        ).format(datasource.replace("'", "''"))
        return self.execute_sql(query)

    def introspect_source(self, source_sql: str) -> list[dict[str, str]]:
        """Introspect a SQL source query to discover its output columns.

        Wraps the source in a ``LIMIT 0`` subquery to get column metadata
        without fetching actual data.

        Args:
            source_sql: SQL query to introspect (e.g., ``SELECT * FROM wiki``).

        Returns:
            List of column metadata dicts with ``COLUMN_NAME`` and ``DATA_TYPE``.
        """
        introspection_query = f"SELECT * FROM ({source_sql}) AS t LIMIT 0"
        # Execute with result format that includes column types
        payload = {
            "query": introspection_query,
            "resultFormat": "arrayLines",
            "header": True,
            "sqlTypesHeader": True,
        }
        url = f"{self.broker_url}{self.SQL_ENDPOINT}"
        response = self._session.post(url, json=payload, timeout=self.timeout)
        if response.status_code != 200:
            raise DruidQueryError(
                f"Introspection failed: {response.text}",
                status_code=response.status_code,
                error_body=response.text,
            )

        import json
        lines = response.text.strip().split("\n")
        if len(lines) < 2:
            return []

        column_names = json.loads(lines[0])
        column_types = json.loads(lines[1])
        return [
            {"COLUMN_NAME": name, "DATA_TYPE": dtype}
            for name, dtype in zip(column_names, column_types)
        ]

    def check_connectivity(self) -> bool:
        """Verify connectivity to the Druid broker.

        Returns:
            True if the broker is reachable.
        """
        try:
            self.execute_sql("SELECT 1")
            return True
        except Exception:
            return False


class DruidQueryError(Exception):
    """Raised when a Druid SQL query fails.

    Attributes:
        status_code: HTTP status code from the broker.
        error_body: Raw error response body.
    """

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        error_body: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_body = error_body
