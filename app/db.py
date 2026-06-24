import json
from collections.abc import Mapping, Sequence
from typing import Any

import asyncpg
from aiohttp_boilerplate.sql import SQL
from aiohttp_boilerplate.sql.consts import FETCH, FETCHROW, FETCHVAL


def params_to_dict(params: Sequence[Any] | Mapping[str, Any]) -> dict[str, Any]:
    if isinstance(params, Mapping):
        return dict(params)
    return {f"param_{index}": value for index, value in enumerate(params, start=1)}


async def fetch(pool: asyncpg.Pool, query: str, params: Sequence[Any] = ()) -> list[asyncpg.Record]:
    sql = SQL(table=None, db_pool=pool)
    return list(await sql.execute(query, params_to_dict(params), FETCH))


async def fetchval(pool: asyncpg.Pool, query: str, params: Sequence[Any] = ()) -> Any:
    sql = SQL(table=None, db_pool=pool)
    return await sql.execute(query, params_to_dict(params), FETCHVAL)


async def fetchrow(
    pool: asyncpg.Pool,
    query: str,
    params: Sequence[Any] = (),
) -> asyncpg.Record | None:
    sql = SQL(table=None, db_pool=pool)
    return await sql.execute(query, params_to_dict(params), FETCHROW)


def parse_jsonb(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, str):
        loaded = json.loads(value)
        return loaded if isinstance(loaded, dict) else {}
    if isinstance(value, dict):
        return value
    return {}
