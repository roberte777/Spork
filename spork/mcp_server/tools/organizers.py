from collections.abc import Sequence
from functools import partial
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from pydantic import Field
from rapidfuzz import fuzz

from spork.repos.repository_generic import RepositoryGeneric
from spork.schema.cookbook.cookbook import CookBookOut
from spork.schema.recipe.recipe_ingredient import IngredientFoodOut, IngredientUnitOut
from spork.schema.recipe.recipe_organizers import OrganizerOut
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..schemas import (
    DEFAULT_PER_PAGE,
    CookbookResult,
    FoodResult,
    OrganizerResult,
    Page,
    PageNumber,
    PerPage,
    UnitResult,
)
from ._common import READ_ONLY, pagination, slice_page, to_page

OrganizerQuery = Annotated[str | None, Field(description="Only return those whose name contains this text.")]
SearchQuery = Annotated[str, Field(min_length=1, description="The name to look for.")]

# ======================================================================================================================
# Tags, categories and tools


def _organizer_result(ctx: ToolContext, filter_name: str, organizer: OrganizerOut) -> OrganizerResult:
    return OrganizerResult(
        id=organizer.id,
        name=organizer.name,
        slug=organizer.slug,
        url=urls.filtered_recipes_url(ctx.group.slug, filter_name, organizer.id, ctx.base_url),
        recipe_count=organizer.recipe_count,
    )


def _list_organizers(
    ctx: ToolContext,
    repo: RepositoryGeneric[Any, Any],
    filter_name: str,
    query: str | None,
    page: int,
    per_page: int,
) -> Page[OrganizerResult]:
    result = repo.page_all(pagination(page, per_page, order_by="name"), search=query or None)
    return to_page(result, partial(_organizer_result, ctx, filter_name))


async def list_tags(
    query: OrganizerQuery = None, page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[OrganizerResult]:
    """List the group's recipe tags, by name, with how many recipes use each."""
    return await run_tool(lambda ctx: _list_organizers(ctx, ctx.repos.tags, "tags", query, page, per_page))


async def list_categories(
    query: OrganizerQuery = None, page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[OrganizerResult]:
    """List the group's recipe categories, by name, with how many recipes use each."""
    return await run_tool(lambda ctx: _list_organizers(ctx, ctx.repos.categories, "categories", query, page, per_page))


async def list_tools(
    query: OrganizerQuery = None, page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[OrganizerResult]:
    """List the group's kitchen tools (equipment recipes call for), by name, with how many recipes use each."""
    return await run_tool(lambda ctx: _list_organizers(ctx, ctx.repos.tools, "tools", query, page, per_page))


# ======================================================================================================================
# Cookbooks


def _cookbook_result(ctx: ToolContext, cookbook: CookBookOut) -> CookbookResult:
    return CookbookResult(
        id=cookbook.id,
        name=cookbook.name,
        slug=cookbook.slug or "",
        url=urls.cookbook_url(ctx.group.slug, cookbook.slug or str(cookbook.id), ctx.base_url),
        description=cookbook.description or None,
        household=cookbook.household.name if cookbook.household else None,
    )


def _list_cookbooks(ctx: ToolContext, page: int, per_page: int) -> Page[CookbookResult]:
    # Every household's cookbooks, as the cookbooks page shows them
    result = ctx.group_repos.cookbooks.page_all(pagination(page, per_page, order_by="position"), override=CookBookOut)
    return to_page(result, partial(_cookbook_result, ctx))


async def list_cookbooks(page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE) -> Page[CookbookResult]:
    """List the group's cookbooks. Pass a cookbook's slug to search_recipes to see its recipes."""
    return await run_tool(lambda ctx: _list_cookbooks(ctx, page, per_page))


# ======================================================================================================================
# Foods and units


def _rank[T: IngredientFoodOut | IngredientUnitOut](
    query: str, items: Sequence[T], names: dict[str, list[str]]
) -> list[T]:
    """
    Closest first: an exact name (or plural, alias or abbreviation) match, then names that start with the query,
    then by similarity. So "garlic" comes before "garlic powder".
    """
    wanted = query.strip().lower()

    def key(item: T) -> tuple[int, float, str]:
        candidates = [name.lower() for name in names[str(item.id)] if name]
        name = item.name.lower()
        if wanted in candidates:
            tier = 0
        elif name.startswith(wanted):
            tier = 1
        else:
            tier = 2
        return tier, -fuzz.ratio(wanted, name), name

    return sorted(items, key=key)


def _search_foods(ctx: ToolContext, query: str, page: int, per_page: int) -> Page[FoodResult]:
    found = ctx.repos.ingredient_foods.page_all(pagination(1, -1), override=IngredientFoodOut, search=query)
    foods: list[IngredientFoodOut] = found.items
    names = {
        str(food.id): [food.name, food.plural_name or "", *(alias.name for alias in food.aliases)] for food in foods
    }
    ranked = [
        FoodResult(
            id=food.id,
            name=food.name,
            plural_name=food.plural_name or None,
            aliases=[alias.name for alias in food.aliases],
            label=food.label.name if food.label else None,
            url=urls.filtered_recipes_url(ctx.group.slug, "foods", food.id, ctx.base_url),
        )
        for food in _rank(query, foods, names)
    ]
    return slice_page(ranked, page, per_page)


async def search_foods(
    query: SearchQuery, page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[FoodResult]:
    """
    Find the group's foods (ingredients such as "garlic" or "chicken breast") closest to a name, best match
    first. Use it to learn the exact food names Spork knows.
    """
    return await run_tool(lambda ctx: _search_foods(ctx, query, page, per_page))


def _search_units(ctx: ToolContext, query: str, page: int, per_page: int) -> Page[UnitResult]:
    found = ctx.repos.ingredient_units.page_all(pagination(1, -1), override=IngredientUnitOut, search=query)
    units: list[IngredientUnitOut] = found.items
    names = {
        str(unit.id): [
            unit.name,
            unit.plural_name or "",
            unit.abbreviation or "",
            unit.plural_abbreviation or "",
            *(alias.name for alias in unit.aliases),
        ]
        for unit in units
    }
    ranked = [
        UnitResult(
            id=unit.id,
            name=unit.name,
            plural_name=unit.plural_name or None,
            abbreviation=unit.abbreviation or None,
            aliases=[alias.name for alias in unit.aliases],
        )
        for unit in _rank(query, units, names)
    ]
    return slice_page(ranked, page, per_page)


async def search_units(
    query: SearchQuery, page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[UnitResult]:
    """
    Find the group's units of measure (such as "tablespoon" or "cup") closest to a name or abbreviation, best
    match first.
    """
    return await run_tool(lambda ctx: _search_units(ctx, query, page, per_page))


def register(server: MCPServer) -> None:
    for tool in (list_tags, list_categories, list_tools, list_cookbooks, search_foods, search_units):
        server.add_tool(tool, annotations=READ_ONLY)
