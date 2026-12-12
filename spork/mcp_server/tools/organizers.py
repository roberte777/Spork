from collections.abc import Callable, Sequence
from functools import partial
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from pydantic import Field
from rapidfuzz import fuzz

from spork.repos.repository_generic import RepositoryGeneric
from spork.schema.cookbook.cookbook import CookBookOut
from spork.schema.labels import MultiPurposeLabelOut, MultiPurposeLabelSummary
from spork.schema.recipe.recipe_ingredient import IngredientFoodOut, IngredientUnitOut
from spork.schema.recipe.recipe_organizers import OrganizerOut
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..ingredients import normalize
from ..schemas import (
    DEFAULT_PER_PAGE,
    CookbookResult,
    FoodResult,
    LabelResult,
    NameMatches,
    NameSearchResult,
    OrganizerResult,
    Page,
    PageNumber,
    PerPage,
    UnitResult,
)
from ._common import READ_ONLY, pagination, to_page

OrganizerQuery = Annotated[str | None, Field(description="Only return those whose name contains this text.")]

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
# Foods, units and labels

MAX_SEARCH_NAMES = 50
DEFAULT_SEARCH_LIMIT = 5
MAX_SEARCH_LIMIT = 20

SearchNames = Annotated[
    list[Annotated[str, Field(min_length=1)]],
    Field(
        min_length=1,
        max_length=MAX_SEARCH_NAMES,
        description=f"The names to look for, up to {MAX_SEARCH_NAMES}. Send every name you need in one call.",
    ),
]
SearchLimit = Annotated[
    int,
    Field(ge=1, le=MAX_SEARCH_LIMIT, description=f"Matches to return per name, at most {MAX_SEARCH_LIMIT}."),
]


def _rank[T: IngredientFoodOut | IngredientUnitOut](
    query: str, items: Sequence[T], names: dict[str, list[str]]
) -> tuple[list[T], bool]:
    """
    Closest first: an exact name (or plural, alias or abbreviation) match, then names that start with the query,
    then by similarity. So "garlic" comes before "garlic powder". Also returns whether the first is an exact match,
    compared the way recipe and list writes link names (see `ingredients.normalize`).
    """
    wanted = query.strip().lower()
    wanted_key = normalize(query)

    def tier(item: T) -> int:
        if wanted_key in {normalize(name) for name in names[str(item.id)] if name}:
            return 0
        return 1 if item.name.lower().startswith(wanted) else 2

    def key(item: T) -> tuple[int, float, str]:
        name = item.name.lower()
        return tier(item), -fuzz.ratio(wanted, name), name

    ranked = sorted(items, key=key)
    return ranked, bool(ranked) and tier(ranked[0]) == 0


def _matches[T: IngredientFoodOut | IngredientUnitOut, R](
    query: str, found: Sequence[T], names: dict[str, list[str]], convert: Callable[[T], R], limit: int
) -> NameMatches[R]:
    ranked, exact = _rank(query, found, names)
    return NameMatches[R](query=query, exact=exact, total=len(ranked), items=[convert(item) for item in ranked[:limit]])


def _food_result(ctx: ToolContext, food: IngredientFoodOut) -> FoodResult:
    return FoodResult(
        id=food.id,
        name=food.name,
        plural_name=food.plural_name or None,
        aliases=[alias.name for alias in food.aliases],
        label=food.label.name if food.label else None,
        url=urls.filtered_recipes_url(ctx.group.slug, "foods", food.id, ctx.base_url),
    )


def _food_matches(ctx: ToolContext, query: str, limit: int) -> NameMatches[FoodResult]:
    foods = ctx.repos.ingredient_foods.search_with_aliases(query)
    names = {
        str(food.id): [food.name, food.plural_name or "", *(alias.name for alias in food.aliases)] for food in foods
    }
    return _matches(query, foods, names, partial(_food_result, ctx), limit)


def _search_foods(ctx: ToolContext, queries: list[str], limit: int) -> NameSearchResult[FoodResult]:
    return NameSearchResult[FoodResult](results=[_food_matches(ctx, query, limit) for query in queries])


async def search_foods(names: SearchNames, limit: SearchLimit = DEFAULT_SEARCH_LIMIT) -> NameSearchResult[FoodResult]:
    """
    Find the group's foods (ingredients such as "garlic" or "chicken breast") closest to each of several names,
    best match first. Use it to learn the exact food names Spork knows: search every ingredient of a recipe or list
    in one call. A result marked exact can be used as given.
    """
    return await run_tool(lambda ctx: _search_foods(ctx, names, limit))


def _unit_result(unit: IngredientUnitOut) -> UnitResult:
    return UnitResult(
        id=unit.id,
        name=unit.name,
        plural_name=unit.plural_name or None,
        abbreviation=unit.abbreviation or None,
        aliases=[alias.name for alias in unit.aliases],
    )


def _unit_matches(ctx: ToolContext, query: str, limit: int) -> NameMatches[UnitResult]:
    units = ctx.repos.ingredient_units.search_with_aliases(query)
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
    return _matches(query, units, names, _unit_result, limit)


def _search_units(ctx: ToolContext, queries: list[str], limit: int) -> NameSearchResult[UnitResult]:
    return NameSearchResult[UnitResult](results=[_unit_matches(ctx, query, limit) for query in queries])


async def search_units(names: SearchNames, limit: SearchLimit = DEFAULT_SEARCH_LIMIT) -> NameSearchResult[UnitResult]:
    """
    Find the group's units of measure (such as "tablespoon" or "cup") closest to each of several names or
    abbreviations, best match first. Search every unit you need in one call. A result marked exact can be used as
    given.
    """
    return await run_tool(lambda ctx: _search_units(ctx, names, limit))


def _label_result(label: MultiPurposeLabelOut | MultiPurposeLabelSummary) -> LabelResult:
    return LabelResult(id=label.id, name=label.name)


def _list_labels(ctx: ToolContext, query: str | None, page: int, per_page: int) -> Page[LabelResult]:
    result = ctx.repos.group_multi_purpose_labels.page_all(
        pagination(page, per_page, order_by="name"), override=MultiPurposeLabelSummary, search=query or None
    )
    return to_page(result, _label_result)


async def list_labels(
    query: OrganizerQuery = None, page: PageNumber = 1, per_page: PerPage = DEFAULT_PER_PAGE
) -> Page[LabelResult]:
    """
    List the group's shopping list labels (such as "Produce" or "Spices"), by name. Foods are filed under them, and
    shopping lists are sorted by them. Give a new food one in create_recipe or update_recipe's new_foods.
    """
    return await run_tool(lambda ctx: _list_labels(ctx, query, page, per_page))


def register(server: MCPServer) -> None:
    for tool in (list_tags, list_categories, list_tools, list_cookbooks, search_foods, search_units, list_labels):
        server.add_tool(tool, annotations=READ_ONLY)
