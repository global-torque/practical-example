from copy import deepcopy

from aiohttp import web

from app.config import config


async def create_app(conf: dict | None = None) -> web.Application:
    app_conf = deepcopy(conf or config)

    from aiohttp_boilerplate import config as boilerplate_config

    boilerplate_config.conf = app_conf

    from aiohttp_boilerplate import logging as blogging
    from aiohttp_boilerplate.bootstrap.web_app import start_web_app
    from aiohttp_boilerplate.dbpool import pg

    blogging.setup_global_logger(app_conf["log"]["format"], app_conf["log"]["level"])
    db_pool = await pg.create_pool(conf=app_conf["postgres"], loop=None)
    return start_web_app(app_conf, db_pool)
