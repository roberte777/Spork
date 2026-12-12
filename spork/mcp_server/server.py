"""
The MCP server at /mcp: streamable HTTP in stateless mode with JSON responses, so any worker can answer any
request. Requests need a Bearer token, either an OAuth access token Spork issued or an API token.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from starlette.routing import Route

from spork.core.settings.static import APP_VERSION

from .auth import ApiTokenVerifier
from .oauth.availability import MCP_PATH
from .oauth.provider import SporkOAuthProvider, oauth_auth_settings
from .oauth.service import SCOPE
from .tools import meal_plans, organizers, recipes, shopping_lists

INSTRUCTIONS = """
Spork is the user's recipe manager, meal planner and shopping list app. These tools act as the signed-in user,
inside their group and household, with the same permissions they have in the Spork UI.

Recipes and organizers (tags, categories, tools, cookbooks, foods, units) are shared by the user's whole group.
Meal plans and shopping lists belong to the user's household.

Results include a `url` for each item's page in Spork; share it when the user wants to open something.

Recipes are the user's own work. To change one, read it with get_recipe, then change only what the user asked for,
naming entries by the ids get_recipe returned. Don't rewrite wording, fix formatting or reorder anything the user
didn't ask about. Tell the user about any warnings update_recipe returns.

Ingredients should link to foods and units, so they merge on shopping lists and match food searches. Use the generic
food ("soy sauce", not a brand's soy sauce) and put brands and preparation in the note. Never create a food or unit
without asking: gather the new ones a recipe needs and ask the user about them together. Ask, too, before splitting
one line into two ("bok choy and napa cabbage") or when a unit isn't a real one. An ingredient needs no quantity.

An import isn't finished until its warnings are dealt with. Linking its ingredients, and fixing what the import broke
(merged or split steps, headings saved as steps, repeated steps), are part of importing, not changes the user didn't
ask for. Propose step fixes and ask first, and don't reword what the recipe's author wrote.

After an import, when the steps have no titles, or the ingredients split cleanly by what they make (a rice, a sauce, a
topping), offer to add step titles or ingredient sections. Add them only once the user agrees.
""".strip()


API_TOKEN_ISSUER = "http://localhost"
"""
A stand-in issuer for API-token-only auth. The SDK requires an issuer URL but uses it only for OAuth metadata,
which isn't served then. BASE_URL can't fill in: a value without a scheme (e.g. "spork.lan:9000") fails the
SDK's URL validation, and that only turns OAuth off, so it must not stop the app from starting.
"""


def _api_token_auth_settings() -> AuthSettings:
    """
    Auth settings for when Spork can't be an OAuth server. Without a resource server URL there's no protected
    resource metadata to point clients at, which is right: only API tokens work.
    """
    return AuthSettings(issuer_url=API_TOKEN_ISSUER, resource_server_url=None, required_scopes=[SCOPE])


def build_mcp_server(oauth: bool) -> MCPServer:
    """The MCP server with every tool registered. With `oauth`, it accepts OAuth access tokens as well as API
    tokens; otherwise API tokens only."""
    if oauth:
        server: MCPServer = MCPServer(
            "Spork",
            instructions=INSTRUCTIONS,
            version=APP_VERSION,
            auth_server_provider=SporkOAuthProvider(),
            auth=oauth_auth_settings(),
        )
    else:
        server = MCPServer(
            "Spork",
            instructions=INSTRUCTIONS,
            version=APP_VERSION,
            token_verifier=ApiTokenVerifier(),
            auth=_api_token_auth_settings(),
        )

    for tools in (recipes, organizers, meal_plans, shopping_lists):
        tools.register(server)
    return server


def mount_mcp(app: FastAPI, oauth: bool) -> None:
    """
    Serves the MCP server at /mcp. Call it before mounting the SPA, whose catch-all would otherwise shadow it,
    and run `mcp_session_manager` in the app's lifespan.

    Only the /mcp route is taken from the SDK's app: the OAuth endpoints are registered separately at the root
    (see oauth/routes.py), so they exist only while OAuth is available.
    """
    server = build_mcp_server(oauth)
    http_app = server.streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        json_response=True,
        # The SDK guards localhost servers against DNS rebinding by checking Host and Origin. Spork is reached
        # under whatever host it's deployed at, and every request needs a Bearer token a browser never sends on
        # its own, so rebinding gets an attacker nothing.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    app.router.routes.append(Route(MCP_PATH, endpoint=http_app))
    app.state.mcp_session_manager = server.session_manager


@asynccontextmanager
async def mcp_session_manager(app: FastAPI) -> AsyncIterator[None]:
    """Runs the MCP session manager, which must be running while /mcp serves requests."""
    manager: StreamableHTTPSessionManager | None = getattr(app.state, "mcp_session_manager", None)
    if manager is None:
        yield
        return

    async with manager.run():
        yield
