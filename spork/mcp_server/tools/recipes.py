from functools import partial
from typing import Annotated, Any
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from spork.core.exceptions import NoEntryFound
from spork.repos.repository_factory import RepositoryOrganizer
from spork.schema.cookbook.cookbook import CookBookOut
from spork.schema.recipe.recipe import RecipeDraft, RecipeOut, RecipeSummary
from spork.schema.response.pagination import OrderDirection
from spork.services.query_filter.builder import QueryFilterBuilder
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..schemas import (
    DEFAULT_PER_PAGE,
    IngredientResult,
    InstructionResult,
    NoteResult,
    Page,
    PageNumber,
    PerPage,
    RecipeDetail,
    RecipeRef,
    RecipeSummaryResult,
)
from ._common import READ_ONLY, pagination, to_page

# ======================================================================================================================
# Converting recipes to results


def _minutes(seconds: int | None) -> int | None:
    return round(seconds / 60) if seconds else None


def _ref(ctx: ToolContext, id: UUID, name: str, slug: str) -> RecipeRef:
    return RecipeRef(id=id, name=name, slug=slug, url=urls.recipe_url(ctx.group.slug, slug, ctx.base_url))


def recipe_ref(ctx: ToolContext, recipe: RecipeSummary) -> RecipeRef:
    return _ref(ctx, recipe.id, recipe.name, recipe.slug)


def _linked_recipe_ref(ctx: ToolContext, recipe: RecipeDraft | None) -> RecipeRef | None:
    """The recipe an ingredient links to. A saved link always has an id, but the schema doesn't promise one."""
    if recipe is None or recipe.id is None:
        return None
    return _ref(ctx, recipe.id, recipe.name or recipe.slug, recipe.slug)


def recipe_summary(ctx: ToolContext, recipe: RecipeSummary) -> RecipeSummaryResult:
    return RecipeSummaryResult(
        **recipe_ref(ctx, recipe).model_dump(),
        description=recipe.description or None,
        tags=[tag.name for tag in recipe.tags],
        categories=[category.name for category in recipe.recipe_category],
        tools=[tool.name for tool in recipe.tools],
        total_minutes=_minutes(recipe.total_time_seconds),
        servings=recipe.recipe_servings or None,
        rating=recipe.rating or None,
    )


def _ingredients(ctx: ToolContext, recipe: RecipeOut) -> list[IngredientResult]:
    results: list[IngredientResult] = []
    for ingredient in recipe.recipe_ingredient:
        if ingredient.title:
            results.append(IngredientResult(title=ingredient.title))

        item = IngredientResult(
            quantity=ingredient.quantity or None,
            unit=ingredient.unit.name if ingredient.unit else None,
            food=ingredient.food.name if ingredient.food else None,
            note=ingredient.note or None,
            recipe=_linked_recipe_ref(ctx, ingredient.referenced_recipe),
        )
        # An entry that only carried a section title has nothing else to show
        if all(value is None for value in (item.quantity, item.unit, item.food, item.note, item.recipe)):
            continue
        item.display = ingredient.display or None
        results.append(item)
    return results


def _instructions(recipe: RecipeOut) -> list[InstructionResult]:
    results: list[InstructionResult] = []
    for step in recipe.recipe_instructions:
        if step.title:
            results.append(InstructionResult(title=step.title))
        results.append(InstructionResult(summary=step.summary or None, text=step.text))
    return results


def recipe_detail(ctx: ToolContext, recipe: RecipeOut) -> RecipeDetail:
    return RecipeDetail(
        **recipe_ref(ctx, recipe).model_dump(),
        description=recipe.description or None,
        image_url=urls.recipe_image_url(recipe.id, recipe.image, ctx.base_url) if recipe.image else None,
        source_url=recipe.org_url or None,
        servings=recipe.recipe_servings or None,
        yield_quantity=recipe.recipe_yield_quantity or None,
        yield_text=recipe.recipe_yield or None,
        prep_minutes=_minutes(recipe.prep_time_seconds),
        cook_minutes=_minutes(recipe.perform_time_seconds),
        total_minutes=_minutes(recipe.total_time_seconds),
        prep_time=recipe.prep_time or None,
        cook_time=recipe.perform_time or None,
        total_time=recipe.total_time or None,
        ingredients=_ingredients(ctx, recipe),
        instructions=_instructions(recipe),
        notes=[NoteResult(title=note.title, text=note.text) for note in recipe.notes],
        tags=[tag.name for tag in recipe.tags],
        categories=[category.name for category in recipe.recipe_category],
        tools=[tool.name for tool in recipe.tools],
        nutrition={key: value for key, value in recipe.nutrition.model_dump().items() if value},
        rating=recipe.rating or None,
    )


# ======================================================================================================================
# Resolving search filters


def _organizer_ids(
    repo: RepositoryOrganizer[Any, Any], values: list[str], kind: str, list_tool: str
) -> list[UUID | str]:
    """Ids of the group's tags, categories or tools, each named by id, slug or name (ignoring case)."""
    ids: list[UUID | str] = []
    unknown = []
    for value in values:
        found = repo.find_id(value)
        if found is None:
            unknown.append(value)
        else:
            ids.append(found)

    if unknown:
        names = ", ".join(f"'{name}'" for name in unknown)
        raise ToolError(f"No {kind} named {names}. Call {list_tool} to see the {kind}s that exist.")
    return ids


def _food_ids(ctx: ToolContext, values: list[str]) -> list[UUID | str]:
    """Ids of the group's foods, each named by id, name, plural name or alias."""
    ids: list[UUID | str] = []
    unknown = []
    for value in values:
        found = ctx.repos.ingredient_foods.find_id(value)
        if found is None:
            unknown.append(value)
        else:
            ids.append(found)

    if unknown:
        names = ", ".join(f"'{name}'" for name in unknown)
        raise ToolError(f"No food named {names}. Call search_foods to find the food's name.")
    return ids


def _cookbook(ctx: ToolContext, value: str) -> CookBookOut:
    """One of the group's cookbooks, named by id, slug or name (ignoring case)."""
    found = ctx.group_repos.cookbooks.find_id(value)
    cookbook = ctx.group_repos.cookbooks.get_one(found) if found is not None else None
    if cookbook is None:
        raise ToolError(f"No cookbook named '{value}'. Call list_cookbooks to see the cookbooks that exist.")
    return cookbook


# ======================================================================================================================
# Tools


def _search_recipes(
    ctx: ToolContext,
    query: str | None,
    tags: list[str] | None,
    categories: list[str] | None,
    tools: list[str] | None,
    foods: list[str] | None,
    cookbook: str | None,
    match_all: bool,
    page: int,
    per_page: int,
) -> Page[RecipeSummaryResult]:
    query_filter = None
    if cookbook:
        # Applied as a filter rather than through page_all's cookbook argument, which would drop the other filters
        query_filter = QueryFilterBuilder.combine_filters(None, _cookbook(ctx, cookbook).query_filter_string)

    result = ctx.group_repos.recipes.by_user(ctx.user.id).page_all(
        # Newest first, as the recipe list shows them, unless a text search ranks them
        pagination=pagination(page, per_page, order_direction=OrderDirection.desc, query_filter=query_filter),
        tags=_organizer_ids(ctx.repos.tags, tags, "tag", "list_tags") if tags else None,
        categories=_organizer_ids(ctx.repos.categories, categories, "category", "list_categories")
        if categories
        else None,
        tools=_organizer_ids(ctx.repos.tools, tools, "tool", "list_tools") if tools else None,
        foods=_food_ids(ctx, foods) if foods else None,
        require_all_tags=match_all,
        require_all_categories=match_all,
        require_all_tools=match_all,
        require_all_foods=match_all,
        search=query or None,
    )
    return to_page(result, partial(recipe_summary, ctx))


async def search_recipes(
    query: Annotated[
        str | None, Field(description="Free text to match against recipe names, descriptions and ingredients.")
    ] = None,
    tags: Annotated[list[str] | None, Field(description="Tag names or slugs.")] = None,
    categories: Annotated[list[str] | None, Field(description="Category names or slugs.")] = None,
    tools: Annotated[list[str] | None, Field(description="Tool names or slugs.")] = None,
    foods: Annotated[list[str] | None, Field(description="Food names, such as search_foods returns.")] = None,
    cookbook: Annotated[str | None, Field(description="A cookbook's name or slug.")] = None,
    match_all: Annotated[
        bool,
        Field(
            description="When true, a recipe must have every tag, category, tool and food given. When false, "
            "one of each list is enough."
        ),
    ] = True,
    page: PageNumber = 1,
    per_page: PerPage = DEFAULT_PER_PAGE,
) -> Page[RecipeSummaryResult]:
    """
    Search the recipes the user can see in Spork, by free text and by tags, categories, tools, foods or a
    cookbook. Returns summaries; call get_recipe for a recipe's ingredients and instructions.
    """
    return await run_tool(
        lambda ctx: _search_recipes(ctx, query, tags, categories, tools, foods, cookbook, match_all, page, per_page)
    )


def _get_recipe(ctx: ToolContext, recipe: str) -> RecipeDetail:
    try:
        found = ctx.recipe_service.get_one(recipe)
    except NoEntryFound as e:
        raise ToolError(f"No recipe has the slug or id '{recipe}'. Call search_recipes to find it.") from e
    return recipe_detail(ctx, found)


async def get_recipe(
    recipe: Annotated[str, Field(description="The recipe's slug or id.")],
) -> RecipeDetail:
    """
    Read one recipe in full: ingredients and instructions (with their sections), notes, times, servings,
    tags, categories, tools, nutrition and links.
    """
    return await run_tool(lambda ctx: _get_recipe(ctx, recipe))


def register(server: MCPServer) -> None:
    server.add_tool(search_recipes, annotations=READ_ONLY)
    server.add_tool(get_recipe, annotations=READ_ONLY)
