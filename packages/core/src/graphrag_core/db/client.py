from __future__ import annotations

from typing import Any

from neo4j import AsyncDriver, AsyncGraphDatabase


class Neo4jClient:
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        user: str = "neo4j",
        password: str = "password",
        database: str = "neo4j",
    ) -> None:
        self._uri = uri
        self._user = user
        self._password = password
        self._database = database
        self._driver: AsyncDriver | None = None

    async def __aenter__(self) -> Neo4jClient:
        self._driver = AsyncGraphDatabase.driver(self._uri, auth=(self._user, self._password))
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        if self._driver:
            await self._driver.close()
            self._driver = None

    def _get_driver(self) -> AsyncDriver:
        if self._driver is None:
            raise RuntimeError("Neo4jClient not initialized; use 'async with' context manager")
        return self._driver

    async def execute_read(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        driver = self._get_driver()
        async with driver.session(database=self._database) as session:
            result = await session.run(query, params or {})
            return [dict(record) async for record in result]

    async def execute_write(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        driver = self._get_driver()
        async with driver.session(database=self._database) as session:

            async def _tx(tx: Any) -> list[dict[str, Any]]:
                result = await tx.run(query, params or {})
                return [dict(record) async for record in result]

            return await session.execute_write(_tx)

    async def execute_write_no_tx(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        driver = self._get_driver()
        async with driver.session(database=self._database) as session:
            result = await session.run(query, params or {})
            return [dict(record) async for record in result]

    async def healthcheck(self) -> bool:
        try:
            driver = self._get_driver()
            async with driver.session(database=self._database) as session:
                result = await session.run("RETURN 1 AS n")
                record = await result.single()
                return record is not None and record["n"] == 1
        except Exception:  # noqa: BLE001
            return False
