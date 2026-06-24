import environ

environ.Env.read_env()
env = environ.Env()

config = {
    "secret_key": env.str("SECRET_KEY", default=""),
    "source": "torque-practical-example",
    "web_run": {
        "host": env.str("HOST", default="0.0.0.0"),
        "port": env.int("PORT", default=8080),
    },
    "log": {
        "level": env.str("LOG_LEVEL", default="INFO"),
        "format": env.str("LOG_FORMAT", default="txt"),
        "stackinfo": env.bool("LOG_STACK_INFO", default=False),
        "stacklevel": env.int("LOG_STACK_LEVEL", default=3),
    },
    "postgres": {
        "database": env.str("DB_DATABASE", default="torque_practical_example"),
        "password": env.str("DB_PASSWORD", default="postgres"),
        "user": env.str("DB_USER", default="postgres"),
        "host": env.str("DB_HOST", default="localhost"),
        "port": env.int("DB_PORT", default=5432),
        "min_size": env.int("DB_MIN_CONNECTIONS", default=1),
        "max_size": env.int("DB_MAX_CONNECTIONS", default=5),
        "statement_cache_size": env.int("DB_STATEMENT_CACHE_SIZE", default=0),
        "max_inactive_connection_lifetime": env.int(
            "DB_MAX_INACTIVE_CONNECTION_LIFETIME",
            default=300,
        ),
    },
    "openapi_enabled": env.bool("OPENAPI_ENABLED", default=False),
    "openapi": {
        "title": "Torque Practical Example",
        "version": "1.0.0",
        "url": "/api/docs/swagger.json",
        "openapi_version": "3.0.3",
        "swagger_path": "/docs",
        "info": {
            "description": "Unauthenticated demo API for fund customization.",
            "contact": {
                "name": "Webdevelop Pro",
                "url": "https://webdevelop.pro",
            },
        },
        "servers": [
            {
                "url": "/",
                "description": "Service root",
            }
        ],
        "tags": [
            {
                "name": "Funds",
                "description": "Demo fund customization endpoints.",
            },
        ],
    },
    "app_dir": env.str("APP_DIR", default="app"),
    "domain": env.str("DOMAIN", default="localhost"),
    "hostname": env.str("HOSTNAME", default=""),
    "middlewares": [
        "aiohttp_boilerplate.middleware.defaults.cross_origin_rules",
        "aiohttp_boilerplate.middleware.defaults.url_status_200",
        "aiohttp_boilerplate.middleware.defaults.erase_header_server",
        "aiohttp_boilerplate.middleware.logger_to_request.logger_to_request",
        "aiohttp_boilerplate.middleware.x_request_id.x_request_id",
    ],
}
