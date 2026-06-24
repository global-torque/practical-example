import unittest
from copy import deepcopy
from pathlib import Path
from typing import Any

import asyncpg
from aiohttp.test_utils import TestClient, TestServer

from app import create_app
from app.config import config

ROOT = Path(__file__).resolve().parents[1]
TEST_CONFIG = deepcopy(config)


def connection_kwargs() -> dict[str, Any]:
    return {
        key: TEST_CONFIG["postgres"][key]
        for key in ("database", "user", "password", "host", "port", "statement_cache_size")
    }


async def reset_database() -> None:
    connection = await asyncpg.connect(**connection_kwargs())
    try:
        await connection.execute("DROP TABLE IF EXISTS funds CASCADE")
        await connection.execute((ROOT / "etc" / "schema.sql").read_text())
    finally:
        await connection.close()


class FundsApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        await reset_database()
        app = await create_app(conf=TEST_CONFIG)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()

    async def asyncTearDown(self) -> None:
        await self.client.close()

    async def get_json(self, path: str) -> dict[str, Any]:
        response = await self.client.get(path)
        self.assertEqual(response.status, 200)
        return await response.json()

    async def test_options_work_for_kept_routes(self) -> None:
        for path in (
            "/v1.0/funds",
            "/v1.0/funds/export",
            "/v1.0/funds/torque-income-fund",
        ):
            response = await self.client.options(path)
            self.assertEqual(response.status, 200)
            self.assertIn("OPTIONS", response.headers["Allow"])

    async def test_app_config_drives_runtime_settings(self) -> None:
        self.assertEqual(self.client.server.app.conf["source"], "torque-practical-example")
        self.assertEqual(
            self.client.server.app.conf["postgres"]["database"],
            "torque_practical_example",
        )

    async def test_list_returns_seeded_funds(self) -> None:
        body = await self.get_json("/v1.0/funds")

        self.assertEqual(body["count"], 2)
        self.assertEqual(body["source"], "torque-practical-example")
        self.assertEqual({fund["slug"] for fund in body["data"]}, {
            "torque-growth-fund",
            "torque-income-fund",
        })

    async def test_search_limit_and_offset_work(self) -> None:
        search_body = await self.get_json("/v1.0/funds?search=income")
        self.assertEqual(search_body["count"], 1)
        self.assertEqual(search_body["data"][0]["slug"], "torque-income-fund")

        paged_body = await self.get_json("/v1.0/funds?limit=1&offset=1")
        self.assertEqual(paged_body["count"], 2)
        self.assertEqual(len(paged_body["data"]), 1)

    async def test_post_creates_fund_in_funds_table(self) -> None:
        payload = {
            "name": "Torque Opportunity Fund",
            "slug": "torque-opportunity-fund",
            "description": "Example opportunistic fund.",
            "status": "open",
            "targetRaise": 2500000,
            "capacityLimit": 5000000,
            "currentNav": 10.75,
            "totalShares": 250000,
            "showOnDashboard": True,
        }

        response = await self.client.post("/v1.0/funds", json=payload)
        self.assertEqual(response.status, 201)
        body = await response.json()

        self.assertEqual(body["slug"], "torque-opportunity-fund")
        self.assertEqual(body["capacityLimit"], 5000000)
        self.assertEqual(body["currentNav"], 10.75)
        self.assertEqual(body["source"], "torque-practical-example")

        connection = await asyncpg.connect(**connection_kwargs())
        try:
            count = await connection.fetchval(
                "SELECT count(*) FROM funds WHERE slug = $1",
                "torque-opportunity-fund",
            )
        finally:
            await connection.close()

        self.assertEqual(count, 1)

    async def test_duplicate_slug_returns_400(self) -> None:
        response = await self.client.post(
            "/v1.0/funds",
            json={
                "name": "Duplicate",
                "slug": "torque-income-fund",
                "targetRaise": 100,
                "capacityLimit": 200,
                "currentNav": 1,
                "totalShares": 100,
            },
        )

        self.assertEqual(response.status, 400)

    async def test_invalid_create_payload_returns_400(self) -> None:
        response = await self.client.post("/v1.0/funds", json={"name": ""})
        body = await response.json()

        self.assertEqual(response.status, 400)
        self.assertIn("details", body)

    async def test_export_returns_csv(self) -> None:
        response = await self.client.get("/v1.0/funds/export")
        body = await response.text()

        self.assertEqual(response.status, 200)
        self.assertEqual(response.content_type, "text/csv")
        self.assertIn('attachment; filename="torque-funds.csv"', response.headers[
            "Content-Disposition"
        ])
        self.assertIn("torque-income-fund", body)
        self.assertIn("torque-growth-fund", body)

    async def test_detail_returns_one_fund_or_404(self) -> None:
        body = await self.get_json("/v1.0/funds/torque-income-fund")

        self.assertEqual(body["name"], "Torque Income Fund")
        self.assertEqual(body["slug"], "torque-income-fund")
        self.assertEqual(body["navDate"], "2026-01-31")

        response = await self.client.get("/v1.0/funds/not-found")
        self.assertEqual(response.status, 404)

    async def test_removed_routes_return_404_and_need_no_auth_headers(self) -> None:
        removed_paths = (
            "/v1.0/auth/funds",
            "/v1.0/auth/investors",
            "/v1.0/funds/torque-income-fund/investors/1/ledger",
        )

        for path in removed_paths:
            response = await self.client.get(path)
            self.assertEqual(response.status, 404)
