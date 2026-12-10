"""
How every MCP tool runs: as the token's user, inside that user's group and household, without admin powers,
on a worker thread with its own database session, behind one error boundary.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import cached_property, partial
from typing import TYPE_CHECKING, Any

from anyio import to_thread
from fastapi import HTTPException
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from spork.core import exceptions
from spork.core.config import get_app_settings
from spork.db.db_setup import session_context
from spork.lang import get_locale_provider
from spork.lang.providers import Translator
from spork.repos.all_repositories import get_repositories
from spork.repos.repository_factory import AllRepositories
from spork.schema.household.household import HouseholdOut
from spork.schema.user.user import GroupOut, PrivateUser
from spork.services.event_bus_service.event_bus_service import EventBusService
from spork.services.event_bus_service.publishers import PublishEvent, event_publisher
from spork.services.recipe.recipe_service import RecipeService

from .auth import SporkAccessToken

if TYPE_CHECKING:
    from spork.services.household_services.shopping_lists import ShoppingListService

MCP_INTEGRATION_ID = "mcp"
"""The integration id events from MCP tools carry, as an API token's would."""


class ToolContext:
    """
    What a tool body works with: the user, their group and household, repositories scoped to them, and the
    services the REST routes use.

    `user` is a copy with `admin=False`. Every admin-only power in the services checks `user.admin`, so a tool
    gets only the powers the user has as an ordinary member. The household permissions (`can_manage`,
    `can_organize`, ...) are kept, because a non-admin user has them too.
    """

    def __init__(self, session: Session, token: SporkAccessToken) -> None:
        self.session = session
        self.client_label = token.client_label

        unscoped = get_repositories(session, group_id=None, household_id=None)
        user = unscoped.users.get_one(token.user_id)
        if user is None:
            raise ToolError("The user this token belongs to no longer exists.")
        self.user: PrivateUser = user.model_copy(update={"admin": False})

        self.repos = AllRepositories(session, group_id=self.user.group_id, household_id=self.user.household_id)
        """Repositories scoped to the user's group and household."""

    @cached_property
    def group_repos(self) -> AllRepositories:
        """Repositories scoped to the user's group only, for data every household in it shares (recipes,
        cookbooks)."""
        return get_repositories(self.session, group_id=self.user.group_id, household_id=None)

    @cached_property
    def group(self) -> GroupOut:
        group = self.repos.groups.get_one(self.user.group_id)
        if group is None:
            raise exceptions.NoEntryFound("The user's group no longer exists.")
        return group

    @cached_property
    def household(self) -> HouseholdOut:
        household = self.repos.households.get_one(self.user.household_id)
        if household is None:
            raise exceptions.NoEntryFound("The user's household no longer exists.")
        return household

    @cached_property
    def translator(self) -> Translator:
        # Spork is English only
        return get_locale_provider("en-US")

    @cached_property
    def recipe_service(self) -> RecipeService:
        return RecipeService(self.repos, self.user, self.household, translator=self.translator)

    @cached_property
    def shopping_list_service(self) -> ShoppingListService:
        # Imported here: the service module imports spork.routes, which imports it back
        from spork.services.household_services.shopping_lists import ShoppingListService

        return ShoppingListService(self.repos)

    @cached_property
    def publish(self) -> PublishEvent:
        """
        Publishes events the way the REST routes do. There are no background tasks outside a request, so listeners
        run before the tool returns.
        """
        bus = EventBusService(bg=None, session=self.session, translator=self.translator)
        return event_publisher(bus, MCP_INTEGRATION_ID)

    @property
    def base_url(self) -> str:
        return get_app_settings().BASE_URL


def current_token() -> SporkAccessToken:
    """The token the bearer middleware accepted for this request."""
    token = get_access_token()
    if not isinstance(token, SporkAccessToken):
        raise ToolError("This request isn't authenticated.")
    return token


def _http_message(ex: HTTPException) -> str:
    detail: Any = ex.detail
    if isinstance(detail, dict):
        detail = detail.get("message") or detail.get("detail")
    return str(detail) if detail else ""


def _validation_message(ex: ValidationError) -> str:
    problems = []
    for error in ex.errors(include_url=False, include_input=False):
        location = ".".join(str(part) for part in error["loc"])
        problems.append(f"{location}: {error['msg']}" if location else error["msg"])
    return "; ".join(problems)


@contextmanager
def tool_errors(session: Session | None = None) -> Iterator[None]:
    """
    Turns the exceptions services raise into tool errors with a message the model can act on. Anything not
    listed propagates, and the SDK reports it as a bare "Error executing tool" while logging the traceback.
    `session` is rolled back after a write the database refused.
    """
    try:
        yield
    except ToolError:
        raise
    except IntegrityError as e:
        if session is not None:
            session.rollback()
        raise ToolError(
            "The change wasn't saved: it would duplicate something that exists already, such as a recipe with the "
            "same name. Change what's duplicated and call again."
        ) from e
    except exceptions.NoEntryFound as e:
        raise ToolError(f"Not found: {e}" if str(e) else "Not found.") from e
    except exceptions.PermissionDenied as e:
        message = "Permission denied: the user isn't allowed to do this"
        raise ToolError(f"{message}. {e}" if str(e) else f"{message}.") from e
    except ValidationError as e:
        raise ToolError(f"Invalid input: {_validation_message(e)}") from e
    except (exceptions.SlugError, exceptions.MissingRequiredData, exceptions.RecursiveRecipe) as e:
        raise ToolError(f"Invalid input: {e}") from e
    except HTTPException as e:
        # A few services raise HTTP errors directly
        message = _http_message(e)
        if e.status_code == 404:
            raise ToolError(f"Not found: {message}" if message else "Not found.") from e
        if e.status_code in (401, 403):
            raise ToolError(f"Permission denied: {message}" if message else "Permission denied.") from e
        if 400 <= e.status_code < 500:
            raise ToolError(f"Invalid input: {message}" if message else "Invalid input.") from e
        raise


def _run_sync[T](token: SporkAccessToken, work: Callable[[ToolContext], T]) -> T:
    with session_context() as session, tool_errors(session):
        return work(ToolContext(session, token))


async def run_tool[T](work: Callable[[ToolContext], T]) -> T:
    """
    Runs a tool body as the authenticated user. The body is synchronous, like the services, so it runs on a
    worker thread to keep database work off the event loop.
    """
    token = current_token()
    return await to_thread.run_sync(partial(_run_sync, token, work))
