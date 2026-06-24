import csv
import json
from datetime import UTC, datetime
from decimal import Decimal
from io import StringIO
from typing import Any, cast

import asyncpg
from aiohttp import web
from aiohttp_boilerplate.views import fixed_dump
from aiohttp_boilerplate.views.options import OptionsView
from marshmallow import ValidationError

from app.db import parse_jsonb
from app.models import Fund
from app.schemas import FundCreate

FUND_COLUMNS = """
    id,
    name,
    slug,
    description,
    target_raise,
    total_shares,
    current_nav,
    status,
    data,
    created_at,
    updated_at
"""

CSV_FIELDS = (
    "id",
    "name",
    "slug",
    "status",
    "target_raise",
    "capacity_limit",
    "current_nav",
    "nav_date",
    "total_shares",
    "source",
)


class BaseFundView(OptionsView):
    async def options(self) -> web.Response:
        resource = self.request.match_info.route.resource
        methods = self.request.app.conf["route_methods"].get(resource.canonical, ("OPTIONS",))
        return json_response(
            {"methods": list(methods), "source": self.source},
            headers={"Allow": ", ".join(methods)},
        )

    @property
    def source(self) -> str:
        return cast(str, self.request.app.conf["source"])

    def get_fund_model(self, is_list: bool = False) -> Fund:
        return Fund(is_list=is_list, db_pool=self.request.app.db_pool, log=self.request.log)


class FundListCreate(BaseFundView):
    async def get(self) -> web.Response:
        limit_error, limit = parse_int_query(self.request.query.get("limit"), "limit", 50, 100)
        offset_error, offset = parse_int_query(self.request.query.get("offset"), "offset", 0, None)
        if limit_error is not None:
            return json_error(limit_error)
        if offset_error is not None:
            return json_error(offset_error)

        where, params = build_search_filter(self.request.query.get("search"))
        funds = self.get_fund_model(is_list=True)
        count = await funds.sql.get_count(where=where, params=params)
        rows = await funds.sql.select(
            fields=FUND_COLUMNS,
            where=where,
            order="created_at DESC, id DESC",
            limit=limit,
            offset=offset,
            params=params,
            many=True,
        )

        return json_response(
            {
                "data": [fund_to_response(row, self.source) for row in rows],
                "count": count,
                "source": self.source,
            }
        )

    async def post(self) -> web.Response:
        try:
            payload = await self.request.json()
        except json.JSONDecodeError:
            return json_error("Request body must be valid JSON.")

        try:
            data = FundCreate().load(payload)
        except ValidationError as exc:
            return json_response(
                {"error": "Invalid request payload.", "details": exc.messages},
                status=400,
            )

        nav_date = datetime.now(tz=UTC).date().isoformat()
        torque_data = {
            "torque": {
                "capacityLimit": json_number(data["capacity_limit"]),
                "showOnDashboard": data["show_on_dashboard"],
                "navHistory": [
                    {
                        "date": nav_date,
                        "nav": json_number(data["current_nav"]),
                    }
                ],
            }
        }

        fund_data = {
            "name": data["name"],
            "slug": data["slug"].lower(),
            "description": data.get("description") or "",
            "target_raise": data["target_raise"],
            "total_shares": data["total_shares"],
            "current_nav": data["current_nav"],
            "status": data["status"],
            "data": torque_data,
        }

        try:
            fund = await self.get_fund_model().insert(data=fund_data)
        except asyncpg.UniqueViolationError:
            return json_error("A fund with this slug already exists.")

        return json_response(fund_to_response(fund.data, self.source), status=201)


class FundExport(BaseFundView):
    async def get(self) -> web.Response:
        rows = await self.get_fund_model(is_list=True).sql.select(
            fields=FUND_COLUMNS,
            order="created_at DESC, id DESC",
            many=True,
        )
        csv_rows = [fund_to_csv_row(row, self.source) for row in rows]
        return csv_response("torque-funds.csv", CSV_FIELDS, csv_rows)


class FundDetail(BaseFundView):
    async def get(self) -> web.Response:
        row = await self.get_fund_model().sql.select(
            fields=FUND_COLUMNS,
            where="slug={slug}",
            params={"slug": self.request.match_info["slug"]},
        )
        if row is None:
            return json_error("Fund not found.", status=404)

        return json_response(fund_to_response(row, self.source))


def build_search_filter(search: str | None) -> tuple[str, dict[str, str]]:
    if not search:
        return "", {}

    value = f"%{search.strip().lower()}%"
    return "lower(name) LIKE {search} OR lower(slug) LIKE {search}", {"search": value}


def parse_int_query(
    value: str | None,
    name: str,
    default: int,
    maximum: int | None,
) -> tuple[str | None, int]:
    if value is None:
        return None, default

    try:
        parsed = int(value)
    except ValueError:
        return f"{name} must be an integer.", default

    if parsed < 0:
        return f"{name} must be greater than or equal to 0.", default
    if name == "limit" and parsed == 0:
        return "limit must be greater than 0.", default
    if maximum is not None and parsed > maximum:
        return f"{name} must be less than or equal to {maximum}.", default
    return None, parsed


def fund_to_response(row: asyncpg.Record | dict[str, Any] | None, source: str) -> dict[str, Any]:
    if row is None:
        return {}

    data = parse_jsonb(row["data"])
    torque = data.get("torque", {}) if isinstance(data, dict) else {}
    capacity_limit = torque.get("capacityLimit")
    show_on_dashboard = torque.get("showOnDashboard", False)
    nav_history = torque.get("navHistory", [])
    nav_date = latest_nav_date(nav_history) or row["updated_at"].date().isoformat()

    return {
        "id": row["id"],
        "name": row["name"],
        "slug": row["slug"],
        "description": row["description"],
        "status": row["status"],
        "targetRaise": json_number(row["target_raise"]),
        "capacityLimit": capacity_limit,
        "currentNav": json_number(row["current_nav"]),
        "navDate": nav_date,
        "totalShares": row["total_shares"],
        "showOnDashboard": show_on_dashboard,
        "source": source,
    }


def fund_to_csv_row(row: asyncpg.Record | dict[str, Any], source: str) -> dict[str, Any]:
    fund = fund_to_response(row, source)
    return {
        "id": fund["id"],
        "name": fund["name"],
        "slug": fund["slug"],
        "status": fund["status"],
        "target_raise": fund["targetRaise"],
        "capacity_limit": fund["capacityLimit"],
        "current_nav": fund["currentNav"],
        "nav_date": fund["navDate"],
        "total_shares": fund["totalShares"],
        "source": fund["source"],
    }


def latest_nav_date(nav_history: Any) -> str | None:
    if not isinstance(nav_history, list) or not nav_history:
        return None

    latest = nav_history[-1]
    if not isinstance(latest, dict):
        return None

    date = latest.get("date")
    return date if isinstance(date, str) else None


def json_number(value: Any) -> int | float | Any:
    if not isinstance(value, Decimal):
        return value
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def json_error(message: str, status: int = 400) -> web.Response:
    return json_response(
        {"error": message, "source": "torque-practical-example"},
        status=status,
    )


def json_response(
    data: dict[str, Any],
    status: int = 200,
    headers: dict[str, str] | None = None,
) -> web.Response:
    return web.json_response(data, dumps=fixed_dump, headers=headers, status=status)


def csv_response(
    filename: str,
    fieldnames: tuple[str, ...],
    rows: list[dict[str, Any]],
) -> web.Response:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

    return web.Response(
        text=buffer.getvalue(),
        content_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
