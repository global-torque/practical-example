from aiohttp import web

from app.views.funds import FundDetail, FundExport, FundListCreate

ROUTES: tuple[tuple[str, type[web.View], tuple[str, ...]], ...] = (
    ("/v1.0/funds", FundListCreate, ("GET", "POST")),
    ("/v1.0/funds/export", FundExport, ("GET",)),
    ("/v1.0/funds/{slug}", FundDetail, ("GET",)),
)


def setup_routes(app: web.Application) -> None:
    route_methods: dict[str, tuple[str, ...]] = {}

    for path, handler, methods in ROUTES:
        allowed_methods = ("OPTIONS", *methods)
        route_methods[path] = allowed_methods
        app.router.add_route("OPTIONS", path, handler)
        for method in methods:
            app.router.add_route(method, path, handler)

    app.conf["route_methods"] = route_methods
