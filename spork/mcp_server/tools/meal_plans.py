from datetime import date
from typing import Annotated

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from spork.schema.meal_plan.new_meal import PlanEntryOut
from spork.services.query_filter.builder import QueryFilterBuilder
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..schemas import MealPlanEntryResult, MealPlanResult
from ._common import READ_ONLY, pagination
from .recipes import recipe_ref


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


def register(server: MCPServer) -> None:
    server.add_tool(get_meal_plan, annotations=READ_ONLY)
