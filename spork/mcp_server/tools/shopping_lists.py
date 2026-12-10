from functools import partial
from typing import Annotated
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from spork.schema.household.group_shopping_list import ShoppingListItemOut, ShoppingListOut, ShoppingListSummary
from spork.schema.response.pagination import OrderDirection
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..schemas import (
    DEFAULT_PER_PAGE,
    Page,
    PageNumber,
    PerPage,
    ShoppingListItemResult,
    ShoppingListRecipeResult,
    ShoppingListResult,
    ShoppingListSummaryResult,
)
from ._common import READ_ONLY, pagination, to_page
from .recipes import recipe_ref

ShoppingListId = Annotated[UUID, Field(description="The shopping list's id, from list_shopping_lists.")]


def _summary(ctx: ToolContext, shopping_list: ShoppingListSummary | ShoppingListOut) -> ShoppingListSummaryResult:
    return ShoppingListSummaryResult(
        id=shopping_list.id,
        name=shopping_list.name or "",
        url=urls.shopping_list_url(shopping_list.id, ctx.base_url),
    )


def _item_result(item: ShoppingListItemOut) -> ShoppingListItemResult:
    return ShoppingListItemResult(
        id=item.id,
        checked=item.checked,
        quantity=item.quantity or None,
        unit=item.unit.name if item.unit else None,
        food=item.food.name if item.food else None,
        note=item.note or None,
        label=item.label.name if item.label else None,
        display=item.display or None,
    )


def get_household_list(ctx: ToolContext, shopping_list_id: UUID) -> ShoppingListOut:
    """One of the household's shopping lists. Another household's list is as missing as one that never existed."""
    shopping_list = ctx.repos.group_shopping_lists.get_one(shopping_list_id)
    if shopping_list is None:
        raise ToolError(f"No shopping list has the id '{shopping_list_id}'. Call list_shopping_lists to see the lists.")
    return shopping_list


def _list_shopping_lists(ctx: ToolContext, page: int, per_page: int) -> Page[ShoppingListSummaryResult]:
    result = ctx.repos.group_shopping_lists.page_all(
        pagination(page, per_page, order_by="created_at", order_direction=OrderDirection.desc),
        override=ShoppingListSummary,
    )
    return to_page(result, partial(_summary, ctx))


async def list_shopping_lists(
    page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[ShoppingListSummaryResult]:
    """List the household's shopping lists, newest first. Call get_shopping_list for a list's items."""
    return await run_tool(lambda ctx: _list_shopping_lists(ctx, page, per_page))


def _get_shopping_list(ctx: ToolContext, shopping_list_id: UUID) -> ShoppingListResult:
    shopping_list = get_household_list(ctx, shopping_list_id)
    return ShoppingListResult(
        **_summary(ctx, shopping_list).model_dump(),
        items=[_item_result(item) for item in shopping_list.list_items],
        recipes=[
            ShoppingListRecipeResult(**recipe_ref(ctx, ref.recipe).model_dump(), quantity=ref.recipe_quantity)
            for ref in shopping_list.recipe_references
        ],
    )


async def get_shopping_list(shopping_list_id: ShoppingListId) -> ShoppingListResult:
    """
    Read one of the household's shopping lists with every item, checked and unchecked, and the recipes that were
    added to it.
    """
    return await run_tool(lambda ctx: _get_shopping_list(ctx, shopping_list_id))


def register(server: MCPServer) -> None:
    server.add_tool(list_shopping_lists, annotations=READ_ONLY)
    server.add_tool(get_shopping_list, annotations=READ_ONLY)
