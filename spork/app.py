import re
import sys
import warnings
from pathlib import Path

# Running this file directly (`python spork/app.py`) puts spork/ on sys.path, where spork/mcp would shadow the
# mcp SDK package
if sys.path and Path(sys.path[0]).resolve() == Path(__file__).resolve().parent:
    sys.path.pop(0)

# pyrdfa3 is no longer being updated and has docstrings that emit syntax warnings
warnings.filterwarnings(
    "ignore", module=".*pyRdfa", category=SyntaxWarning, message=re.escape("invalid escape sequence '\\-'")
)

# ruff: noqa: E402
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.routing import APIRoute
from starlette.middleware.sessions import SessionMiddleware

from spork.core.config import get_app_settings
from spork.core.root_logger import get_logger
from spork.core.settings import branding
from spork.core.settings.static import APP_VERSION
from spork.mcp.oauth.availability import oauth_available
from spork.mcp.oauth.routes import register_oauth_routes
from spork.middleware.body_size_limit import BodySizeLimitMiddleware
from spork.middleware.locale_context import LocaleContextMiddleware
from spork.routes import router, spa, utility_routes
from spork.routes.handlers import register_debug_handler
from spork.routes.media import media_router
from spork.services.scheduler import SchedulerRegistry, SchedulerService, tasks

settings = get_app_settings()

description = """
Spork is a web application for managing your recipes, meal plans, and shopping lists. This is the Restful
API interactive documentation that can be used to explore the API. If you're justing getting started with
the API and want to get started quickly, you can use the
[API Usage | Spork Docs](https://roberte777.github.io/Spork/documentation/getting-started/api-usage/)
as a reference for how to get started.


If you'd like to file an issue, please use the
[GitHub Issue Tracker | Spork](https://github.com/roberte777/Spork/issues/new/choose)


## Helpful Links
- [Home Page](https://github.com/roberte777/Spork)
- [Documentation](https://roberte777.github.io/Spork)
"""

logger = get_logger()


@asynccontextmanager
async def lifespan_fn(_: FastAPI) -> AsyncGenerator[None]:
    """
    lifespan_fn controls the startup and shutdown of the FastAPI Application.
    This function is called when the FastAPI application starts and stops.

    See FastAPI documentation for more information:
      - https://fastapi.tiangolo.com/advanced/events/
    """
    logger.info("start: database initialization")
    import spork.db.init_db as init_db

    init_db.main()
    logger.info("end: database initialization")

    await start_scheduler()

    logger.info("-----SYSTEM STARTUP-----")
    logger.info("------APP SETTINGS------")
    logger.info(
        settings.model_dump_json(
            indent=4,
            exclude={
                "SECRET",
                "SESSION_SECRET",
                "DB_URL",  # replace by DB_URL_PUBLIC for logs
                "DB_PROVIDER",
            },
        )
    )
    logger.info("------APP FEATURES------")
    logger.info("--------==SMTP==--------")
    logger.info(settings.SMTP_FEATURE)
    logger.info("--------==OIDC==--------")
    logger.info(settings.OIDC_FEATURE)
    logger.info("------------------------")

    if settings.branding.logo_path and not settings.branding.logo_file:
        logger.warning(
            f'BRANDING_LOGO_PATH="{settings.branding.logo_path}" is not a readable image file '
            f"({', '.join(sorted(branding.ALLOWED_IMAGE_SUFFIXES))}); falling back to the default logo"
        )

    yield

    logger.info("-----SYSTEM SHUTDOWN----- \n")


app = FastAPI(
    title="Spork",
    description=description,
    version=APP_VERSION,
    docs_url=settings.DOCS_URL,
    lifespan=lifespan_fn,
)

# Level 9 (Starlette's default) took ~2.5x the CPU of level 6 on recipe list pages for ~4% smaller output
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=6)
app.add_middleware(SessionMiddleware, secret_key=settings.SESSION_SECRET)
app.add_middleware(LocaleContextMiddleware)
app.add_middleware(BodySizeLimitMiddleware, max_body_size=settings.MAX_UPLOAD_SIZE_MB * 1024**2)

if not settings.PRODUCTION:
    allowed_origins = ["http://localhost:3000"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

register_debug_handler(app)


async def start_scheduler():
    SchedulerRegistry.register_daily(
        tasks.purge_expired_tokens,
        tasks.purge_group_registration,
        tasks.purge_password_reset_tokens,
        tasks.purge_group_data_exports,
        tasks.create_mealplan_timeline_events,
        tasks.delete_old_checked_list_items,
        tasks.purge_oauth_records,
    )

    SchedulerRegistry.register_minutely(
        tasks.post_group_webhooks,
    )

    SchedulerRegistry.register_hourly(
        tasks.locked_user_reset,
    )

    SchedulerRegistry.print_jobs()

    await SchedulerService.start()


def api_routers(app: FastAPI, *, serve_spa: bool) -> None:
    app.include_router(router)
    app.include_router(media_router)
    app.include_router(utility_routes.router)
    register_oauth_routes(app, oauth_available())

    # Last: the SPA's catch-all would shadow anything registered after it
    if serve_spa:
        spa.mount_spa(app)


api_routers(app, serve_spa=settings.PRODUCTION and not settings.TESTING)

# fix routes that would get their tags duplicated by use of @controller,
# leading to duplicate definitions in the openapi spec
for route in app.routes:
    if isinstance(route, APIRoute):
        route.tags = list(set(route.tags))


def main():
    uvicorn.run(
        "spork.app:app",
        host="0.0.0.0",
        port=settings.API_PORT,
        reload=True,
        reload_dirs=["spork"],
        reload_delay=2,
        log_level="info",
        use_colors=True,
        log_config=None,
        workers=1,
        forwarded_allow_ips="*",
        ws="websockets-sansio",
    )


if __name__ == "__main__":
    main()
