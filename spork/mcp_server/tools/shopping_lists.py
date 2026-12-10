from functools import partial
from typing import Annotated
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from spork.schema.household.group_shopping_list import (
    ShoppingListAddRecipeParamsBulk,
    ShoppingListItemCreate,
    ShoppingListItemOut,
    ShoppingListItemUpdateBulk,
    ShoppingListOut,
    ShoppingListSummary,
)
from spork.schema.response.pagination import OrderDirection
from spork.services.event_bus_service.publishers import publish_list_item_events, publish_shopping_list_deleted
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..ingredients import NameResolver
from ..schemas import (
    DEFAULT_PER_PAGE,
    DeleteResult,
    Page,
    PageNumber,
    PerPage,
    ShoppingListItemInput,
    ShoppingListItemResult,
    ShoppingListRecipeResult,
    ShoppingListResult,
    ShoppingListSummaryResult,
)
from ._common import ADDS, CHANGES, DELETES, READ_ONLY, Confirm, pagination, require_confirmation, to_page
from .recipes import find_recipe, recipe_ref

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


def _list_result(ctx: ToolContext, shopping_list: ShoppingListOut) -> ShoppingListResult:
    return ShoppingListResult(
        **_summary(ctx, shopping_list).model_dump(),
        items=[_item_result(item) for item in shopping_list.list_items],
        recipes=[
            ShoppingListRecipeResult(**recipe_ref(ctx, ref.recipe).model_dump(), quantity=ref.recipe_quantity)
            for ref in shopping_list.recipe_references
        ],
    )


def _get_shopping_list(ctx: ToolContext, shopping_list_id: UUID) -> ShoppingListResult:
    return _list_result(ctx, get_household_list(ctx, shopping_list_id))


async def get_shopping_list(shopping_list_id: ShoppingListId) -> ShoppingListResult:
    """
    Read one of the household's shopping lists with every item, checked and unchecked, and the recipes that were
    added to it.
    """
    return await run_tool(lambda ctx: _get_shopping_list(ctx, shopping_list_id))


# ======================================================================================================================
# Changing lists

ItemIds = Annotated[list[UUID], Field(min_length=1, description="Item ids, from get_shopping_list.")]


def _list_after_change(ctx: ToolContext, shopping_list_id: UUID) -> ShoppingListResult:
    # Read fresh: the service changed the list's rows behind the session's back
    ctx.session.expire_all()
    return _get_shopping_list(ctx, shopping_list_id)


def _items_on_list(ctx: ToolContext, shopping_list: ShoppingListOut, item_ids: list[UUID]) -> list[ShoppingListItemOut]:
    by_id = {item.id: item for item in shopping_list.list_items}
    if unknown := [str(item_id) for item_id in item_ids if item_id not in by_id]:
        raise ToolError(
            f"The list has no item with the id {', '.join(unknown)}. Call get_shopping_list to see its items."
        )
    return [by_id[item_id] for item_id in dict.fromkeys(item_ids)]


def _add_shopping_list_items(
    ctx: ToolContext, shopping_list_id: UUID, items: list[ShoppingListItemInput]
) -> ShoppingListResult:
    shopping_list = get_household_list(ctx, shopping_list_id)
    # Items link only to existing foods and units: nothing here creates one
    names = NameResolver(ctx.repos, allow_creation=False).resolve(
        (item.food for item in items), (item.unit for item in items)
    )

    to_create = []
    for item in items:
        food = names.food(item.food)
        unit = names.unit(item.unit)
        to_create.append(
            ShoppingListItemCreate(
                shopping_list_id=shopping_list.id,
                quantity=item.quantity or 1,
                note=(item.note or "").strip(),
                food_id=food.id if food else None,
                unit_id=unit.id if unit else None,
                label_id=food.label_id if food else None,
            )
        )

    changes = ctx.shopping_list_service.bulk_create_items(to_create)
    publish_list_item_events(ctx.publish, changes)
    return _list_after_change(ctx, shopping_list.id)


async def add_shopping_list_items(
    shopping_list_id: ShoppingListId,
    items: Annotated[
        list[ShoppingListItemInput],
        Field(
            min_length=1,
            description="The items to add. A food and unit must match ones Spork knows; for anything else, use "
            "the note alone, such as {note: 'paper towels'}.",
        ),
    ],
) -> ShoppingListResult:
    """
    Add items to one of the household's shopping lists, merging them into matching unchecked items as the Spork
    UI does. Foods and units are matched like recipe ingredients, but never created: an unmatched name saves
    nothing and returns the closest names. Returns the list.
    """
    return await run_tool(lambda ctx: _add_shopping_list_items(ctx, shopping_list_id, items))


def _add_recipe_to_shopping_list(
    ctx: ToolContext, shopping_list_id: UUID, recipe: str, scale: float
) -> ShoppingListResult:
    shopping_list = get_household_list(ctx, shopping_list_id)
    found = find_recipe(ctx, recipe)

    _, changes = ctx.shopping_list_service.add_recipe_ingredients_to_list(
        shopping_list.id, [ShoppingListAddRecipeParamsBulk(recipe_id=found.id, recipe_increment_quantity=scale)]
    )
    publish_list_item_events(ctx.publish, changes)
    return _list_after_change(ctx, shopping_list.id)


async def add_recipe_to_shopping_list(
    shopping_list_id: ShoppingListId,
    recipe: Annotated[str, Field(description="The recipe's slug or id.")],
    scale: Annotated[
        float, Field(gt=0, description="How many times the recipe's quantities to add, such as 2 for double.")
    ] = 1,
) -> ShoppingListResult:
    """
    Add a recipe's ingredients to one of the household's shopping lists, multiplied by scale and merged into
    matching items as the Spork UI does. Returns the list.
    """
    return await run_tool(lambda ctx: _add_recipe_to_shopping_list(ctx, shopping_list_id, recipe, scale))


def _check_shopping_list_items(
    ctx: ToolContext, shopping_list_id: UUID, item_ids: list[UUID], checked: bool
) -> ShoppingListResult:
    shopping_list = get_household_list(ctx, shopping_list_id)
    items = _items_on_list(ctx, shopping_list, item_ids)

    updates = [ShoppingListItemUpdateBulk.model_validate(item.model_dump() | {"checked": checked}) for item in items]
    changes = ctx.shopping_list_service.bulk_update_items(updates)
    publish_list_item_events(ctx.publish, changes)
    return _list_after_change(ctx, shopping_list.id)


async def check_shopping_list_items(
    shopping_list_id: ShoppingListId,
    item_ids: ItemIds,
    checked: Annotated[bool, Field(description="True to check the items off, false to uncheck them.")] = True,
) -> ShoppingListResult:
    """Check items off one of the household's shopping lists, or uncheck them. Returns the list."""
    return await run_tool(lambda ctx: _check_shopping_list_items(ctx, shopping_list_id, item_ids, checked))


def _remove_shopping_list_items(
    ctx: ToolContext, shopping_list_id: UUID, item_ids: list[UUID], confirm: bool
) -> ShoppingListResult:
    shopping_list = get_household_list(ctx, shopping_list_id)
    items = _items_on_list(ctx, shopping_list, item_ids)
    names = ", ".join(f"'{item.display or item.note or item.id}'" for item in items)
    require_confirmation(confirm, f"removing {names} from the list '{shopping_list.name}'")

    changes = ctx.shopping_list_service.bulk_delete_items([item.id for item in items])
    publish_list_item_events(ctx.publish, changes)
    return _list_after_change(ctx, shopping_list.id)


async def remove_shopping_list_items(
    shopping_list_id: ShoppingListId, item_ids: ItemIds, confirm: Confirm = False
) -> ShoppingListResult:
    """
    Remove items from one of the household's shopping lists. To mark items as bought, check them instead. Get the
    user's approval before calling it with confirm: true; without it, nothing happens.
    """
    return await run_tool(lambda ctx: _remove_shopping_list_items(ctx, shopping_list_id, item_ids, confirm))


def _delete_shopping_list(ctx: ToolContext, shopping_list_id: UUID, confirm: bool) -> DeleteResult:
    shopping_list = get_household_list(ctx, shopping_list_id)
    require_confirmation(
        confirm, f"deleting the shopping list '{shopping_list.name}' and its {len(shopping_list.list_items)} items"
    )

    deleted = ctx.repos.group_shopping_lists.delete(shopping_list.id)
    publish_shopping_list_deleted(ctx.publish, ctx.translator, deleted)
    return DeleteResult(id=str(deleted.id), name=deleted.name)


async def delete_shopping_list(shopping_list_id: ShoppingListId, confirm: Confirm = False) -> DeleteResult:
    """
    Delete one of the household's shopping lists with all its items. Get the user's approval before calling it
    with confirm: true; without it, nothing happens.
    """
    return await run_tool(lambda ctx: _delete_shopping_list(ctx, shopping_list_id, confirm))


def register(server: MCPServer) -> None:
    server.add_tool(list_shopping_lists, annotations=READ_ONLY)
    server.add_tool(get_shopping_list, annotations=READ_ONLY)
    server.add_tool(add_shopping_list_items, annotations=ADDS)
    server.add_tool(add_recipe_to_shopping_list, annotations=ADDS)
    server.add_tool(check_shopping_list_items, annotations=CHANGES.model_copy(update={"destructive_hint": False}))
    server.add_tool(remove_shopping_list_items, annotations=DELETES)
    server.add_tool(delete_shopping_list, annotations=DELETES)
