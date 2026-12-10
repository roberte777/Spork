from collections.abc import Generator
from threading import get_ident
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from spork.core import exceptions
from spork.lang import get_locale_provider
from spork.mcp_server.auth import SporkAccessToken
from spork.mcp_server.context import ToolContext, run_tool, tool_errors
from spork.repos.all_repositories import get_repositories
from spork.services.recipe.recipe_service import RecipeService
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser


def token_for(user: TestUser) -> SporkAccessToken:
    return SporkAccessToken(token="test", client_id="test", scopes=["spork"], user_id=user.user_id, client_label="test")


class Positive(BaseModel):
    value: int

    @classmethod
    def invalid(cls) -> ValidationError:
        try:
            cls(value="nope")  # type: ignore[arg-type]
        except ValidationError as e:
            return e
        raise AssertionError("expected a validation error")


@pytest.mark.parametrize(
    ("raised", "message"),
    [
        (exceptions.NoEntryFound("Recipe not found."), "Not found: Recipe not found."),
        (exceptions.NoEntryFound(), "Not found."),
        (exceptions.PermissionDenied("Locked."), "Permission denied: the user isn't allowed to do this. Locked."),
        (exceptions.PermissionDenied(), "Permission denied: the user isn't allowed to do this."),
        (Positive.invalid(), "Invalid input: value: Input should be a valid integer"),
        (exceptions.SlugError("Bad name"), "Invalid input: Bad name"),
        (HTTPException(404, "cookbook not found"), "Not found: cookbook not found"),
        (HTTPException(403, {"message": "Not yours", "error": True}), "Permission denied: Not yours"),
        (HTTPException(400, "bad filter"), "Invalid input: bad filter"),
        (ToolError("Already a tool error"), "Already a tool error"),
    ],
)
def test_tool_errors_become_tool_errors(raised: Exception, message: str):
    with pytest.raises(ToolError) as error, tool_errors():
        raise raised

    assert str(error.value).startswith(message)


def test_refused_write_is_rolled_back_and_becomes_a_tool_error():
    session = MagicMock(spec=Session)

    with pytest.raises(ToolError) as error, tool_errors(session):
        raise IntegrityError("INSERT", {}, Exception("UNIQUE constraint failed: recipes.slug"))

    assert str(error.value).startswith("The change wasn't saved: it would duplicate something that exists already")
    session.rollback.assert_called_once()


@pytest.mark.parametrize("raised", [RuntimeError("boom"), HTTPException(500, "server error")])
def test_unexpected_errors_propagate(raised: Exception):
    with pytest.raises(type(raised)), tool_errors():
        raise raised


@pytest.fixture(scope="module")
def admin_and_owner(
    session: Session, user_tuple: list[TestUser], api_client: TestClient
) -> Generator[tuple[TestUser, TestUser, str]]:
    """An admin, and a locked recipe another user of the admin's household owns."""
    admin, owner = user_tuple
    unscoped = get_repositories(session, group_id=None, household_id=None)
    unscoped.users.patch(admin.user_id, {"admin": True})

    slug = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=owner.token).json()
    recipe = owner.repos.recipes.get_one(slug)
    assert recipe
    recipe.settings.locked = True
    owner.repos.recipes.update(slug, recipe)

    try:
        yield admin, owner, slug
    finally:
        unscoped.users.patch(admin.user_id, {"admin": False})


def test_context_removes_admin_powers(session: Session, admin_and_owner: tuple[TestUser, TestUser, str]):
    admin, _, slug = admin_and_owner
    ctx = ToolContext(session, token_for(admin))

    # As an admin, the same services would allow both
    admin_user = get_repositories(session, group_id=None, household_id=None).users.get_one(admin.user_id)
    assert admin_user and admin_user.admin
    as_admin = RecipeService(ctx.repos, admin_user, ctx.household, translator=get_locale_provider("en-US"))
    assert as_admin.can_delete([slug])
    assert as_admin.can_update([slug])

    assert ctx.user.admin is False
    assert ctx.user.id == admin.user_id
    assert not ctx.recipe_service.can_delete([slug])
    assert not ctx.recipe_service.can_update([slug])


def test_context_is_scoped_to_the_users_group_and_household(session: Session, unique_user: TestUser):
    ctx = ToolContext(session, token_for(unique_user))

    assert str(ctx.repos.group_id) == unique_user.group_id
    assert str(ctx.repos.household_id) == unique_user.household_id
    assert str(ctx.group_repos.group_id) == unique_user.group_id
    assert ctx.group_repos.household_id is None
    assert str(ctx.household.id) == unique_user.household_id
    assert ctx.client_label == "test"


@pytest.mark.asyncio
async def test_run_tool_runs_as_the_token_user_on_a_worker_thread(unique_user: TestUser):
    loop_thread = get_ident()
    reset = auth_context_var.set(AuthenticatedUser(token_for(unique_user)))
    try:
        user_id, thread = await run_tool(lambda ctx: (ctx.user.id, get_ident()))
    finally:
        auth_context_var.reset(reset)

    assert user_id == unique_user.user_id
    assert thread != loop_thread


@pytest.mark.asyncio
async def test_run_tool_maps_errors_at_the_boundary(unique_user: TestUser):
    def body(_: ToolContext) -> None:
        raise exceptions.NoEntryFound("Recipe not found.")

    reset = auth_context_var.set(AuthenticatedUser(token_for(unique_user)))
    try:
        with pytest.raises(ToolError, match="Not found: Recipe not found."):
            await run_tool(body)
    finally:
        auth_context_var.reset(reset)


@pytest.mark.asyncio
async def test_run_tool_requires_a_token():
    with pytest.raises(ToolError, match="isn't authenticated"):
        await run_tool(lambda ctx: None)
