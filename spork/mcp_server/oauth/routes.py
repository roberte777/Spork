import time
from collections.abc import Callable

from fastapi import FastAPI
from mcp.server.auth.handlers.metadata import MetadataHandler
from mcp.server.auth.routes import (
    build_metadata,
    cors_middleware,
    create_auth_routes,
    create_protected_resource_routes,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import BaseRoute, Route
from starlette.types import ASGIApp, Receive, Scope, Send

from .provider import SporkOAuthProvider, oauth_auth_settings
from .service import SCOPE

# Paths the SDK serves outside /.well-known/. /register is the SPA's sign-up page for GET, so only its POST belongs
# to OAuth.
OAUTH_PATHS = ("/authorize", "/token", "/revoke")
REGISTRATION_PATH = "/register"
AUTHORIZATION_SERVER_METADATA_PATH = "/.well-known/oauth-authorization-server"
PROTECTED_RESOURCE_METADATA_PATH = "/.well-known/oauth-protected-resource"
WELL_KNOWN_PATHS = "/.well-known/{path:path}"
ALL_METHODS = ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]

REGISTRATIONS_PER_HOUR = 20
"""How many clients one address can register in an hour."""


class RegistrationRateLimit:
    """
    Answers 429 once an address has registered REGISTRATIONS_PER_HOUR clients this hour. Registration needs no
    sign-in, so this keeps one caller from filling the table; OAuthService also caps how many clients can wait
    for approval in total. Counts are kept in memory, per worker, and reset on the hour.
    """

    def __init__(self, app: ASGIApp, limit: int, clock: Callable[[], float] = time.time) -> None:
        self.app = app
        self.limit = limit
        self._clock = clock
        self._hour: int | None = None
        self._counts: dict[str, int] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] == "POST":
            now = self._clock()
            hour = int(now // 3600)
            if hour != self._hour:
                self._hour = hour
                self._counts.clear()

            client = scope.get("client")
            address = client[0] if client else ""
            self._counts[address] = self._counts.get(address, 0) + 1
            if self._counts[address] > self.limit:
                retry_after = str(int(3600 - now % 3600) + 1)
                response = JSONResponse(
                    {"error": "too_many_requests", "error_description": "Too many registrations. Try again later."},
                    status_code=429,
                    headers={"Retry-After": retry_after},
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)


def _limit_registration(route: BaseRoute) -> BaseRoute:
    if isinstance(route, Route) and route.path == REGISTRATION_PATH:
        return Route(route.path, RegistrationRateLimit(route.app, REGISTRATIONS_PER_HOUR), methods=["POST", "OPTIONS"])
    return route


def _authorization_server_metadata(auth: AuthSettings) -> Route:
    """
    The SDK's RFC 8414 metadata, plus RFC 9207's flag: the approval page's redirects carry `iss`. ChatGPT uses its
    stable redirect URI only for servers that advertise it.
    """
    metadata = build_metadata(
        auth.issuer_url,
        auth.service_documentation_url,
        auth.client_registration_options or ClientRegistrationOptions(),
        auth.revocation_options or RevocationOptions(),
    )
    metadata.authorization_response_iss_parameter_supported = True
    return Route(
        AUTHORIZATION_SERVER_METADATA_PATH,
        endpoint=cors_middleware(MetadataHandler(metadata).handle, ["GET", "OPTIONS"]),
        methods=["GET", "OPTIONS"],
    )


def _sdk_route(route: BaseRoute, auth: AuthSettings) -> BaseRoute:
    if isinstance(route, Route) and route.path == AUTHORIZATION_SERVER_METADATA_PATH:
        return _authorization_server_metadata(auth)
    return _limit_registration(route)


def oauth_routes(provider: SporkOAuthProvider | None = None) -> list[BaseRoute]:
    """The SDK's authorization server endpoints and the protected resource metadata for /mcp."""
    auth = oauth_auth_settings()
    routes: list[BaseRoute] = [
        _sdk_route(route, auth)
        for route in create_auth_routes(
            provider or SporkOAuthProvider(),
            auth.issuer_url,
            client_registration_options=auth.client_registration_options,
            revocation_options=auth.revocation_options,
        )
    ]
    if auth.resource_server_url is not None:
        resource_routes = create_protected_resource_routes(
            resource_url=auth.resource_server_url,
            authorization_servers=[auth.issuer_url],
            scopes_supported=[SCOPE],
            resource_name="Spork",
        )
        # RFC 9728 puts /mcp's metadata at the path-suffixed URL the 401 names, but some clients, like ChatGPT,
        # look at the bare path first. /mcp is the only protected resource, so both serve the same document.
        routes += resource_routes
        routes += [
            Route(PROTECTED_RESOURCE_METADATA_PATH, endpoint=route.endpoint, methods=route.methods)
            for route in resource_routes
        ]
    return routes


async def _not_found(_: Request) -> Response:
    return JSONResponse({"detail": "Not Found"}, status_code=404)


def unavailable_routes() -> list[BaseRoute]:
    """
    404s for the OAuth endpoints while OAuth is unavailable. Without them the SPA's catch-all would answer a
    GET with its page (as 200) and a POST with 405. The metadata under /.well-known/ is covered by
    `well_known_not_found`.
    """
    routes: list[BaseRoute] = [Route(path, _not_found, methods=ALL_METHODS) for path in OAUTH_PATHS]
    routes.append(Route(REGISTRATION_PATH, _not_found, methods=["POST", "OPTIONS"]))
    return routes


def well_known_not_found() -> Route:
    """
    A JSON 404 for every /.well-known/ path Spork doesn't serve. Clients probe several discovery documents, such
    as `openid-configuration`, and the SPA's catch-all would answer each with its page as a 200, which a client
    can't tell from a document that failed to parse. Registered after the routes that do serve one.
    """
    return Route(WELL_KNOWN_PATHS, _not_found, methods=ALL_METHODS)


def register_oauth_routes(app: FastAPI, available: bool) -> None:
    """Adds the OAuth endpoints at the root of the app. Call it before mounting the SPA, whose catch-all would
    otherwise shadow them."""
    app.router.routes.extend(oauth_routes() if available else unavailable_routes())
    app.router.routes.append(well_known_not_found())
