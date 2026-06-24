from aiohttp import web

from app.config import config
from app.main import create_app


def main() -> None:
    web.run_app(
        create_app(),
        host=config["web_run"]["host"],
        port=config["web_run"]["port"],
    )


if __name__ == "__main__":
    main()
