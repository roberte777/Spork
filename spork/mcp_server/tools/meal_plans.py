from datetime import date
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from spork.schema import mapper
from spork.schema.meal_plan.new_meal import (
    WEEK_ENTRY_LENGTH,
    PlanEntryCreate,
    PlanEntryOut,
    PlanEntrySave,
    PlanEntryType,
    PlanEntryUpdate,
)
from spork.services.event_bus_service.event_types import EventOperation
from spork.services.event_bus_service.publishers import publish_mealplan_event
from spork.services.query_filter.builder import QueryFilterBuilder
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..schemas import DeleteResult, MealPlanEntryResult, MealPlanResult
from ._common import ADDS, CHANGES, DELETES, READ_ONLY, Confirm, pagination, require_confirmation
from .recipes import find_recipe, recipe_ref


def _entry_result(ctx: ToolContext, entry: PlanEntryOut) -> MealPlanEntryResult:
    return MealPlanEntryResult(
        id=entry.id,
        date=entry.date,
        end_date=entry.end_date,
        entry_type=entry.entry_type.value,
        title=entry.title or None,
        text=entry.text or None,
        recipe=recipe_ref(ctx, entry.recipe) if entry.recipe else None,
        recipe_scale=entry.recipe_scale if entry.recipe else None,
    )


def _get_meal_plan(ctx: ToolContext, start_date: date, end_date: date) -> MealPlanResult:
    if end_date < start_date:
        raise ToolError("end_date must be on or after start_date.")

    # The same range the meal planner asks for: a week entry starting before the range still overlaps it when it
    # ends inside it
    query_filter = QueryFilterBuilder.combine_filters(
        f"(date >= {start_date} OR end_date >= {start_date})",
        f"date <= {end_date}",
    )
    result = ctx.repos.meals.page_all(pagination(1, -1, order_by="date,position", query_filter=query_filter))
    return MealPlanResult(
        start_date=start_date,
        end_date=end_date,
        url=urls.meal_plan_url(ctx.base_url),
        entries=[_entry_result(ctx, entry) for entry in result.items],
    )


async def get_meal_plan(
    start_date: Annotated[date, Field(description="The first day to read, as YYYY-MM-DD.")],
    end_date: Annotated[date, Field(description="The last day to read, inclusive, as YYYY-MM-DD.")],
) -> MealPlanResult:
    """
    Read the household's meal plan between two dates, ordered by date and position. Each entry has its type
    (breakfast, lunch, dinner, side, snack, drink or dessert) and either a recipe or a free-text title.
    """
    return await run_tool(lambda ctx: _get_meal_plan(ctx, start_date, end_date))


# ======================================================================================================================
# Writing entries

EntryId = Annotated[int, Field(description="The entry's id, from get_meal_plan.")]
EntryType = Annotated[
    PlanEntryType, Field(description="The meal: breakfast, lunch, dinner, side, snack, drink or dessert.")
]
EntryRecipe = Annotated[str | None, Field(description="The recipe to plan, by slug or id.")]
EntryTitle = Annotated[
    str | None, Field(description="Free text to plan instead of a recipe, such as 'Leftovers' or 'Eat out'.")
]
EntryText = Annotated[str | None, Field(description="A note shown with the entry.")]
EntryScale = Annotated[
    float | None, Field(gt=0, description="How many times the recipe's quantities to make, such as 2 for double.")
]


def _find_entry(ctx: ToolContext, entry_id: int) -> PlanEntryOut:
    entry = ctx.repos.meals.get_one(entry_id)
    if entry is None:
        raise ToolError(f"No meal plan entry has the id {entry_id}. Call get_meal_plan to find it.")
    return entry


def _add_meal_plan_entry(
    ctx: ToolContext,
    day: date,
    entry_type: PlanEntryType,
    recipe: str | None,
    title: str | None,
    text: str | None,
    recipe_scale: float | None,
) -> MealPlanEntryResult:
    if not recipe and not (title and title.strip()):
        raise ToolError("Pass a recipe, or a title for a free-text entry.")

    data = PlanEntryCreate(
        date=day,
        entry_type=entry_type,
        title=(title or "").strip(),
        text=text or "",
        recipe_id=find_recipe(ctx, recipe).id if recipe else None,
        recipe_scale=recipe_scale or 1,
    )
    entry = ctx.repos.meals.create(mapper.cast(data, PlanEntrySave, group_id=ctx.user.group_id, user_id=ctx.user.id))
    publish_mealplan_event(ctx.publish, ctx.translator, EventOperation.create, entry)
    return _entry_result(ctx, entry)


async def add_meal_plan_entry(
    date: Annotated[date, Field(description="The day, as YYYY-MM-DD.")],
    entry_type: EntryType,
    recipe: EntryRecipe = None,
    title: EntryTitle = None,
    text: EntryText = None,
    recipe_scale: EntryScale = None,
) -> MealPlanEntryResult:
    """
    Add an entry to the household's meal plan: a recipe, or a free-text title such as "Leftovers". New entries go
    after the day's other entries of the same meal.
    """
    return await run_tool(lambda ctx: _add_meal_plan_entry(ctx, date, entry_type, recipe, title, text, recipe_scale))


def _update_meal_plan_entry(
    ctx: ToolContext,
    entry_id: int,
    day: date | None,
    entry_type: PlanEntryType | None,
    recipe: str | None,
    title: str | None,
    text: str | None,
    recipe_scale: float | None,
) -> MealPlanEntryResult:
    entry = _find_entry(ctx, entry_id)

    changes: dict[str, Any] = {}
    if day is not None:
        changes["date"] = day
        # A week entry stays a week entry, starting on the new day
        changes["end_date"] = day + WEEK_ENTRY_LENGTH if entry.end_date else None
    if entry_type is not None:
        changes["entry_type"] = entry_type
    if recipe:
        changes["recipe_id"] = find_recipe(ctx, recipe).id
    elif title is not None:
        # A title without a recipe makes it a free-text entry
        changes["recipe_id"] = None
    if title is not None:
        changes["title"] = title.strip()
    if text is not None:
        changes["text"] = text
    if recipe_scale is not None:
        changes["recipe_scale"] = recipe_scale

    update = PlanEntryUpdate.model_validate(entry.model_dump() | changes)
    updated = ctx.repos.meals.update(entry_id, update)
    publish_mealplan_event(ctx.publish, ctx.translator, EventOperation.update, updated)
    return _entry_result(ctx, updated)


async def update_meal_plan_entry(
    entry_id: EntryId,
    date: Annotated[date | None, Field(description="A new day, as YYYY-MM-DD, to move the entry to.")] = None,
    entry_type: Annotated[PlanEntryType | None, Field(description="A new meal for the entry.")] = None,
    recipe: EntryRecipe = None,
    title: Annotated[
        str | None,
        Field(description="Free text for the entry. Sent without a recipe, it replaces the entry's recipe."),
    ] = None,
    text: EntryText = None,
    recipe_scale: EntryScale = None,
) -> MealPlanEntryResult:
    """Change or move a meal plan entry. Only the fields sent change."""
    return await run_tool(
        lambda ctx: _update_meal_plan_entry(ctx, entry_id, date, entry_type, recipe, title, text, recipe_scale)
    )


def _delete_meal_plan_entry(ctx: ToolContext, entry_id: int, confirm: bool) -> DeleteResult:
    entry = _find_entry(ctx, entry_id)
    name = entry.recipe.name if entry.recipe else entry.title
    require_confirmation(confirm, f"removing {name or 'the entry'} from the meal plan on {entry.date}")

    deleted = ctx.repos.meals.delete(entry_id)
    publish_mealplan_event(ctx.publish, ctx.translator, EventOperation.delete, deleted)
    return DeleteResult(id=str(deleted.id), name=name or None)


async def delete_meal_plan_entry(entry_id: EntryId, confirm: Confirm = False) -> DeleteResult:
    """
    Remove an entry from the household's meal plan. Get the user's approval before calling it with confirm: true;
    without it, nothing happens.
    """
    return await run_tool(lambda ctx: _delete_meal_plan_entry(ctx, entry_id, confirm))


def register(server: MCPServer) -> None:
    server.add_tool(get_meal_plan, annotations=READ_ONLY)
    server.add_tool(add_meal_plan_entry, annotations=ADDS)
    server.add_tool(update_meal_plan_entry, annotations=CHANGES)
    server.add_tool(delete_meal_plan_entry, annotations=DELETES)
