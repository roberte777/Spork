from fastapi import FastAPI
from mcp.server.auth.routes import create_auth_routes, create_protected_resource_routes
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import BaseRoute, Route

from .provider import SporkOAuthProvider, oauth_auth_settings
from .service import SCOPE

# Paths the SDK serves. /register is the SPA's sign-up page for GET, so only its POST belongs to OAuth.
OAUTH_PATHS = (
    "/.well-known/oauth-authorization-server",
    "/.well-known/oauth-protected-resource/mcp",
    "/authorize",
    "/token",
    "/revoke",
)
REGISTRATION_PATH = "/register"
ALL_METHODS = ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]


def oauth_routes(provider: SporkOAuthProvider | None = None) -> list[BaseRoute]:
    """The SDK's authorization server endpoints and the protected resource metadata for /mcp."""
    auth = oauth_auth_settings()
    routes: list[BaseRoute] = [
        *create_auth_routes(
            provider or SporkOAuthProvider(),
            auth.issuer_url,
            client_registration_options=auth.client_registration_options,
            revocation_options=auth.revocation_options,
        ),
    ]
    if auth.resource_server_url is not None:
        routes += create_protected_resource_routes(
            resource_url=auth.resource_server_url,
            authorization_servers=[auth.issuer_url],
            scopes_supported=[SCOPE],
            resource_name="Spork",
        )
    return routes


async def _not_found(_: Request) -> Response:
    return JSONResponse({"detail": "Not Found"}, status_code=404)


def unavailable_routes() -> list[BaseRoute]:
    """
    404s for the OAuth endpoints while OAuth is unavailable. Without them the SPA's catch-all would answer a
    GET with its page (as 200) and a POST with 405.
    """
    routes: list[BaseRoute] = [Route(path, _not_found, methods=ALL_METHODS) for path in OAUTH_PATHS]
    routes.append(Route(REGISTRATION_PATH, _not_found, methods=["POST", "OPTIONS"]))
    return routes


def register_oauth_routes(app: FastAPI, available: bool) -> None:
    """Adds the OAuth endpoints at the root of the app. Call it before mounting the SPA, whose catch-all would
    otherwise shadow them."""
    app.router.routes.extend(oauth_routes() if available else unavailable_routes())
