from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from typing import Annotated, Any
from uuid import UUID

from anyio import from_thread
from fastapi import HTTPException
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field
from sqlalchemy.exc import IntegrityError

from spork.core.exceptions import NoEntryFound, PermissionDenied
from spork.db.models.recipe.category import Category
from spork.db.models.recipe.tag import Tag
from spork.db.models.recipe.tool import Tool
from spork.repos.repository_factory import RepositoryOrganizer
from spork.schema.cookbook.cookbook import CookBookOut
from spork.schema.recipe.recipe import MAX_DURATION_SECONDS, RecipeDraft, RecipeOut, RecipeSummary, create_recipe_slug
from spork.schema.recipe.recipe_ingredient import RecipeIngredient
from spork.schema.recipe.recipe_notes import RecipeNote
from spork.schema.recipe.recipe_nutrition import Nutrition
from spork.schema.recipe.recipe_organizers import CategoryDraft, OrganizerDraft, TagDraft, ToolDraft
from spork.schema.recipe.recipe_step import RecipeStep
from spork.schema.recipe.recipe_timeline_events import RecipeTimelineEventCreate, TimelineEventType
from spork.schema.response.pagination import OrderDirection
from spork.services.event_bus_service.publishers import (
    publish_recipe_created,
    publish_recipe_deleted,
    publish_recipe_updated,
)
from spork.services.query_filter.builder import QueryFilterBuilder
from spork.services.recipe.import_workflow.exceptions import NoRecipeDataError
from spork.services.recipe.recipe_data_service import ImageDownloadError, InvalidDomainError, NotAnImageError
from spork.services.scraper.scraper_strategies import ForceTimeoutException
from spork.services.urls import url_constructors as urls

from ..context import ToolContext, run_tool
from ..ingredients import NameResolver, ResolvedNames
from ..schemas import (
    DEFAULT_PER_PAGE,
    DeleteResult,
    IngredientInput,
    IngredientResult,
    InstructionInput,
    InstructionResult,
    NoteInput,
    NoteResult,
    NutritionInput,
    Page,
    PageNumber,
    PerPage,
    RecipeDetail,
    RecipeRef,
    RecipeSummaryResult,
    RecipeWriteResult,
)
from ._common import ADDS, CHANGES, DELETES, READ_ONLY, Confirm, pagination, require_confirmation, to_page

MAX_MINUTES = MAX_DURATION_SECONDS // 60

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
        # A step that only carried a section title has nothing else to show
        if step.text or step.summary:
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


def find_recipe(ctx: ToolContext, recipe: str) -> RecipeOut:
    """A recipe of the user's group, by slug or id."""
    try:
        return ctx.recipe_service.get_one(recipe)
    except NoEntryFound as e:
        raise ToolError(f"No recipe has the slug or id '{recipe}'. Call search_recipes to find it.") from e


def _get_recipe(ctx: ToolContext, recipe: str) -> RecipeDetail:
    return recipe_detail(ctx, find_recipe(ctx, recipe))


async def get_recipe(
    recipe: Annotated[str, Field(description="The recipe's slug or id.")],
) -> RecipeDetail:
    """
    Read one recipe in full: ingredients and instructions (with their sections), notes, times, servings,
    tags, categories, tools, nutrition and links.
    """
    return await run_tool(lambda ctx: _get_recipe(ctx, recipe))


# ======================================================================================================================
# Writing recipes

RecipeParam = Annotated[str, Field(description="The recipe's slug or id.")]
NameParam = Annotated[str, Field(min_length=1, description="The recipe's name.")]
DescriptionParam = Annotated[str | None, Field(description="A short description of the recipe.")]
ServingsParam = Annotated[float | None, Field(ge=0, description="How many servings the recipe makes.")]
PrepMinutesParam = Annotated[int | None, Field(ge=0, le=MAX_MINUTES, description="Prep time in minutes.")]
CookMinutesParam = Annotated[int | None, Field(ge=0, le=MAX_MINUTES, description="Cook time in minutes.")]
TotalMinutesParam = Annotated[int | None, Field(ge=0, le=MAX_MINUTES, description="Total time in minutes.")]
IngredientsParam = Annotated[
    list[IngredientInput] | None,
    Field(
        description="The ingredients in order. Each entry is a section heading ({title}) or a structured ingredient "
        "({quantity, unit, food, note, recipe}); free-text lines aren't accepted. Every food and unit must be the "
        "name, plural, alias or abbreviation of one Spork knows (search_foods and search_units find them), or be "
        "listed in new_foods or new_units. get_recipe's ingredient list can be sent back as it is."
    ),
]
InstructionsParam = Annotated[
    list[InstructionInput] | None,
    Field(
        description="The steps in order. Each entry is a section heading ({title}) or a step ({text, summary}, at "
        "least one of them)."
    ),
]
NotesParam = Annotated[list[NoteInput] | None, Field(description="Notes shown below the instructions.")]
TagsParam = Annotated[
    list[str] | None,
    Field(description="Tag names. Each links to the tag with that name, ignoring case, or creates it."),
]
CategoriesParam = Annotated[
    list[str] | None,
    Field(description="Category names. Each links to the category with that name, ignoring case, or creates it."),
]
ToolsParam = Annotated[
    list[str] | None,
    Field(description="Kitchen tool names. Each links to the tool with that name, ignoring case, or creates it."),
]
NutritionParam = Annotated[NutritionInput | None, Field(description="Nutrition per serving.")]
SourceUrlParam = Annotated[str | None, Field(description="Where the recipe comes from.")]
NewFoodsParam = Annotated[
    list[str] | None,
    Field(
        description="Foods to create, by the exact name an ingredient uses. Only list a food after search_foods "
        "found no food it is: a name that is an existing food's name, plural or alias is rejected."
    ),
]
NewUnitsParam = Annotated[
    list[str] | None,
    Field(
        description="Units to create, by the exact name an ingredient uses. Only list a unit after search_units "
        "found no unit it is: a name that is an existing unit's name, plural, abbreviation or alias is rejected."
    ),
]


@dataclass
class RecipeFields:
    """What a create_recipe or update_recipe call sets. None means the call leaves that field alone."""

    name: str | None = None
    description: str | None = None
    servings: float | None = None
    prep_minutes: int | None = None
    cook_minutes: int | None = None
    total_minutes: int | None = None
    ingredients: list[IngredientInput] | None = None
    instructions: list[InstructionInput] | None = None
    notes: list[NoteInput] | None = None
    tags: list[str] | None = None
    categories: list[str] | None = None
    tools: list[str] | None = None
    nutrition: NutritionInput | None = None
    source_url: str | None = None
    new_foods: list[str] | None = None
    new_units: list[str] | None = None

    def scalar_data(self) -> dict[str, Any]:
        """The fields that need no lookups, as `RecipeDraft` names them."""
        data: dict[str, Any] = {}
        if self.name is not None:
            data["name"] = self.name.strip()
        if self.description is not None:
            data["description"] = self.description
        if self.servings is not None:
            data["recipe_servings"] = self.servings
        for minutes, key in (
            (self.prep_minutes, "prep_time_seconds"),
            (self.cook_minutes, "perform_time_seconds"),
            (self.total_minutes, "total_time_seconds"),
        ):
            if minutes is not None:
                data[key] = minutes * 60
        if self.instructions is not None:
            data["recipe_instructions"] = _steps(self.instructions)
        if self.nutrition is not None:
            data["nutrition"] = Nutrition(**self.nutrition.model_dump())
        if self.source_url is not None:
            data["org_url"] = self.source_url
        return data


def _pair_with_existing[N, E](
    entries: Sequence[N], existing: Sequence[E], same: Callable[[N, E], bool], close: Callable[[N, E], bool]
) -> list[E | None]:
    """
    For each entry of a list an update sends, the existing entry it stands for, or None for a new one. An entry stands
    for an unclaimed existing entry that is the `same` (preferring the one at its own position, so duplicates pair up
    in order), else for the unclaimed entry at its own position when that one is `close`, as an edit of it is. Each
    existing entry pairs with one entry at most.
    """
    pairs: list[E | None] = [None] * len(entries)
    claimed: set[int] = set()

    def claim(index: int, candidate: int) -> None:
        pairs[index] = existing[candidate]
        claimed.add(candidate)

    for index, entry in enumerate(entries):
        order = [index, *range(len(existing))] if index < len(existing) else range(len(existing))
        found = next((i for i in order if i not in claimed and same(entry, existing[i])), None)
        if found is not None:
            claim(index, found)

    for index, entry in enumerate(entries):
        if pairs[index] is None and index < len(existing) and index not in claimed and close(entry, existing[index]):
            claim(index, index)
    return pairs


def _id_of(item: Any) -> Any:
    return getattr(item, "id", None) if item is not None else None


def _heading_only(ingredient: RecipeIngredient) -> bool:
    """An entry that carries a section title alone: no food, unit, note, quantity or linked recipe."""
    return not (
        ingredient.food
        or ingredient.unit
        or (ingredient.note or "").strip()
        or ingredient.quantity
        or ingredient.referenced_recipe
    )


@dataclass
class _SentIngredient:
    ingredient: RecipeIngredient
    sends_link: bool
    """Whether the entry sent `recipe`. One that leaves it out keeps the link of the ingredient it stands for."""


def _same_ingredient(new: _SentIngredient, old: RecipeIngredient) -> bool:
    """
    The same food, unit, note and linked recipe, and both a heading or both an ingredient: only the quantity and
    title may differ. An entry that leaves `recipe` out matches whatever recipe the existing one links.
    """
    ingredient = new.ingredient
    if _heading_only(ingredient) != _heading_only(old):
        return False
    if new.sends_link and _id_of(ingredient.referenced_recipe) != _id_of(old.referenced_recipe):
        return False
    return (_id_of(ingredient.food), _id_of(ingredient.unit), (ingredient.note or "").strip()) == (
        _id_of(old.food),
        _id_of(old.unit),
        (old.note or "").strip(),
    )


def _close_ingredient(new: _SentIngredient, old: RecipeIngredient) -> bool:
    """The same food, with another unit or note."""
    return new.ingredient.food is not None and _id_of(new.ingredient.food) == _id_of(old.food)


def _ingredient_content(ingredient: RecipeIngredient) -> tuple[Any, ...]:
    """What an ingredient's original text describes: its quantity, unit, food and note."""
    return (
        ingredient.quantity or 0,
        _id_of(ingredient.unit),
        _id_of(ingredient.food),
        (ingredient.note or "").strip(),
    )


def _ingredients_from(
    entries: list[IngredientInput],
    names: ResolvedNames,
    links: dict[str, RecipeDraft] | None = None,
    existing: Sequence[RecipeIngredient] = (),
) -> list[RecipeIngredient]:
    """
    Spork keeps a section's title on its first ingredient, so a heading entry is folded into the entry after it. A
    heading with no ingredient after it becomes an empty entry that carries only the title.

    Spork rebuilds every ingredient on save, and steps link to ingredients by `reference_id`. So that an update keeps
    those links, an entry that stands for one of the recipe's `existing` ingredients keeps its `reference_id` and
    substitutions, which entries can't send. It keeps the original text only while its quantity, unit, food and note
    are unchanged, since the text would no longer describe it. An entry that leaves `recipe` out keeps the linked
    recipe of the ingredient at its own position only: one moved from elsewhere may be another ingredient entirely.
    """
    links = links or {}
    sent: list[_SentIngredient] = []
    heading: str | None = None
    for entry in entries:
        if entry.is_heading:
            if heading is not None:
                sent.append(_SentIngredient(RecipeIngredient(title=heading), sends_link=False))
            heading = (entry.title or "").strip()
            continue

        recipe_key = entry.recipe_key
        ingredient = RecipeIngredient(
            title=heading,
            quantity=entry.quantity,
            unit=names.unit(entry.unit),
            food=names.food(entry.food),
            note=(entry.note or "").strip(),
            referenced_recipe=links[recipe_key] if recipe_key is not None else None,
        )
        sent.append(_SentIngredient(ingredient, sends_link="recipe" in entry.model_fields_set))
        heading = None

    if heading is not None:
        sent.append(_SentIngredient(RecipeIngredient(title=heading), sends_link=False))

    pairs: list[RecipeIngredient | None] = _pair_with_existing(sent, existing, _same_ingredient, _close_ingredient)
    for index, (item, old) in enumerate(zip(sent, pairs, strict=True)):
        if old is None:
            continue
        ingredient = item.ingredient
        ingredient.reference_id = old.reference_id
        if _ingredient_content(ingredient) == _ingredient_content(old):
            ingredient.original_text = old.original_text
        ingredient.substitutions = [substitution.model_copy() for substitution in old.substitutions]
        # A heading never takes a link: it has no ingredient to link
        in_place = index < len(existing) and existing[index] is old
        if not item.sends_link and in_place and not _heading_only(ingredient):
            ingredient.referenced_recipe = old.referenced_recipe
    return [item.ingredient for item in sent]


def _notes_from(entries: list[NoteInput], existing: Sequence[RecipeNote] = ()) -> list[RecipeNote]:
    """
    Steps link to notes by `reference_id` too, so a note that stands for an existing one (the same title and text, or
    an edit of the note at its position with the same title or text, where that one isn't blank) keeps its
    `reference_id`.
    """

    def close(new: RecipeNote, old: RecipeNote) -> bool:
        same_title = bool(new.title.strip()) and new.title == old.title
        same_text = bool(new.text.strip()) and new.text == old.text
        return same_title or same_text

    notes = [RecipeNote(title=entry.title, text=entry.text) for entry in entries]
    pairs = _pair_with_existing(notes, existing, lambda new, old: (new.title, new.text) == (old.title, old.text), close)
    for note, old in zip(notes, pairs, strict=True):
        if old is not None:
            note.reference_id = old.reference_id
    return notes


def _steps(entries: list[InstructionInput]) -> list[RecipeStep]:
    """As with ingredients, a heading is folded into the step after it."""
    steps: list[RecipeStep] = []
    heading: str | None = None
    for entry in entries:
        if entry.is_heading:
            if heading is not None:
                steps.append(RecipeStep(title=heading, text=""))
            heading = (entry.title or "").strip()
            continue

        steps.append(RecipeStep(title=heading or "", summary=entry.summary or "", text=entry.text or ""))
        heading = None

    if heading is not None:
        steps.append(RecipeStep(title=heading, text=""))
    return steps


def _step_content(step: RecipeStep) -> tuple[str, str]:
    return ((step.summary or "").strip(), step.text.strip())


def _keep_step_links(
    steps: list[RecipeStep],
    existing: Sequence[RecipeStep],
    ingredient_ids: set[UUID],
    note_ids: set[UUID],
) -> None:
    """
    Steps carry their links to ingredients and notes and their timer, which instructions can't send. So that resending
    instructions keeps them, a step that stands for one of the recipe's `existing` steps takes its timer and its links,
    less those to ingredients and notes the recipe no longer has. A step stands for one with the same summary and
    text, or is an edit of the step at its position: while the number of steps is unchanged, or when the two share a
    summary or text that isn't blank. Otherwise a step added or removed earlier in the list would shift every edited
    step onto its neighbour's links.
    """
    same_count = len(steps) == len(existing)

    def close(new: RecipeStep, old: RecipeStep) -> bool:
        new_summary, new_text = _step_content(new)
        old_summary, old_text = _step_content(old)
        # A step that only carries a section title has nothing to link
        if not (new_summary or new_text) or not (old_summary or old_text):
            return False
        return same_count or bool(new_summary and new_summary == old_summary) or bool(new_text and new_text == old_text)

    pairs = _pair_with_existing(steps, existing, lambda new, old: _step_content(new) == _step_content(old), close)
    for step, old in zip(steps, pairs, strict=True):
        if old is None:
            continue
        step.duration_seconds = old.duration_seconds
        step.ingredient_references = [
            reference.model_copy()
            for reference in old.ingredient_references
            if reference.reference_id in ingredient_ids
        ]
        step.note_references = [
            reference.model_copy() for reference in old.note_references if reference.reference_id in note_ids
        ]


def _organizers[T: OrganizerDraft](
    ctx: ToolContext, model: type[Tag] | type[Category] | type[Tool], draft: type[T], names: list[str]
) -> list[T]:
    """The group's organizers with these names, ignoring case, creating the missing ones."""
    found: dict[str, T] = {}
    for name in names:
        if name.strip():
            organizer = ctx.repos.recipes.resolve_organizer(model, name)
            found.setdefault(organizer["id"], draft.model_validate(organizer))
    return list(found.values())


def _recipe_links(ctx: ToolContext, entries: list[IngredientInput], recipe: RecipeOut | None) -> dict[str, RecipeDraft]:
    """
    The recipes the ingredients link to, keyed by the id or slug each entry names. Each must be a recipe of the group,
    and an update can't link `recipe` to itself or to a recipe that leads back to it.
    """
    links: dict[str, RecipeDraft] = {}
    unknown: list[str] = []
    for entry in entries:
        key = entry.recipe_key
        if key is None or key in links or key in unknown:
            continue
        try:
            linked = ctx.recipe_service.get_one(key)
        except NoEntryFound:
            unknown.append(key)
            continue
        links[key] = RecipeDraft(id=linked.id, slug=linked.slug, name=linked.name)

    if unknown:
        names = ", ".join(f"'{key}'" for key in unknown)
        raise ToolError(f"No recipe has the slug or id {names}. Call search_recipes to find the recipe to link.")
    if recipe is not None and links:
        with_links = recipe.model_copy(
            update={"recipe_ingredient": [RecipeIngredient(referenced_recipe=link) for link in links.values()]}
        )
        if ctx.recipe_service.has_recursive_recipe_link(with_links):
            raise ToolError(
                f"An ingredient links '{recipe.name}' to itself, or to a recipe that links back to it. "
                "Remove that link."
            )
    return links


def _write_recipe(
    ctx: ToolContext,
    fields: RecipeFields,
    write: Callable[[RecipeDraft], RecipeOut],
    existing: RecipeOut | None = None,
) -> tuple[RecipeOut, ResolvedNames]:
    """
    Resolves and checks everything a recipe write needs, then creates the listed foods and units and writes the
    recipe with `write`. A draft built from `fields` sets only the fields the call sent, so `patch_one` leaves the
    others alone. `existing` is the recipe an update changes, whose ingredients, notes and steps keep their step links.
    """
    # Everything that can reject the call runs before anything is written
    if fields.name is not None:
        create_recipe_slug(fields.name)
    entries = fields.ingredients or []
    names = NameResolver(ctx.repos).resolve(
        (entry.food for entry in entries),
        (entry.unit for entry in entries),
        fields.new_foods or [],
        fields.new_units or [],
    )
    links = _recipe_links(ctx, entries, existing)
    data = fields.scalar_data()
    if fields.notes is not None:
        data["notes"] = _notes_from(fields.notes, existing.notes if existing else ())
    RecipeDraft(**data)

    if fields.tags is not None:
        data["tags"] = _organizers(ctx, Tag, TagDraft, fields.tags)
    if fields.categories is not None:
        data["recipe_category"] = _organizers(ctx, Category, CategoryDraft, fields.categories)
    if fields.tools is not None:
        data["tools"] = _organizers(ctx, Tool, ToolDraft, fields.tools)

    names.create_new()
    try:
        if fields.ingredients is not None:
            data["recipe_ingredient"] = _ingredients_from(
                fields.ingredients, names, links, existing.recipe_ingredient if existing else ()
            )
        if fields.instructions is not None and existing is not None:
            ingredients: list[RecipeIngredient] = data.get("recipe_ingredient", existing.recipe_ingredient)
            notes: list[RecipeNote] = data.get("notes", existing.notes)
            _keep_step_links(
                data["recipe_instructions"],
                existing.recipe_instructions,
                {ingredient.reference_id for ingredient in ingredients},
                {note.reference_id for note in notes},
            )
        recipe = write(RecipeDraft(**data))
    except Exception:
        names.discard_new()
        raise

    return recipe, names


def _attribute(ctx: ToolContext, recipe: RecipeOut, subject_key: str) -> None:
    """Adds a timeline event naming the user and the client that made the change."""
    ctx.repos.recipe_timeline_events.create(
        RecipeTimelineEventCreate(
            recipe_id=recipe.id,
            user_id=ctx.user.id,
            subject=ctx.translator.t(
                subject_key, name=ctx.user.full_name or ctx.user.username, client=ctx.client_label
            ),
            event_type=TimelineEventType.info,
            timestamp=datetime.now(UTC),
        )
    )


def _write_result(ctx: ToolContext, recipe: RecipeOut, names: ResolvedNames | None = None) -> RecipeWriteResult:
    return RecipeWriteResult(
        **recipe_detail(ctx, recipe).model_dump(),
        created_foods=[food.name for food in names.created_foods] if names else [],
        created_units=[unit.name for unit in names.created_units] if names else [],
    )


def _create_recipe(ctx: ToolContext, fields: RecipeFields) -> RecipeWriteResult:
    recipe, names = _write_recipe(ctx, fields, ctx.recipe_service.create_one)
    _attribute(ctx, recipe, "recipe.created-via-client")
    publish_recipe_created(ctx.publish, ctx.translator, recipe, ctx.group.slug, ctx.base_url)
    return _write_result(ctx, recipe, names)


async def create_recipe(
    name: NameParam,
    description: DescriptionParam = None,
    servings: ServingsParam = None,
    prep_minutes: PrepMinutesParam = None,
    cook_minutes: CookMinutesParam = None,
    total_minutes: TotalMinutesParam = None,
    ingredients: IngredientsParam = None,
    instructions: InstructionsParam = None,
    notes: NotesParam = None,
    tags: TagsParam = None,
    categories: CategoriesParam = None,
    tools: ToolsParam = None,
    nutrition: NutritionParam = None,
    source_url: SourceUrlParam = None,
    new_foods: NewFoodsParam = None,
    new_units: NewUnitsParam = None,
) -> RecipeWriteResult:
    """
    Create a recipe owned by the user, with the household's default recipe settings. Ingredients are structured:
    each food and unit must match one Spork knows exactly, or the call saves nothing and returns the closest names to
    choose from. To add a food or unit Spork doesn't have, list its name in new_foods or new_units. Returns the recipe
    as saved, with the foods each ingredient linked to.
    """
    fields = RecipeFields(
        name=name,
        description=description,
        servings=servings,
        prep_minutes=prep_minutes,
        cook_minutes=cook_minutes,
        total_minutes=total_minutes,
        ingredients=ingredients,
        instructions=instructions,
        notes=notes,
        tags=tags,
        categories=categories,
        tools=tools,
        nutrition=nutrition,
        source_url=source_url,
        new_foods=new_foods,
        new_units=new_units,
    )
    return await run_tool(lambda ctx: _create_recipe(ctx, fields))


def _update_recipe(ctx: ToolContext, recipe: str, fields: RecipeFields) -> RecipeWriteResult:
    found = find_recipe(ctx, recipe)
    # Checked before the write, which would refuse too, but only after new foods and organizers were created
    if not ctx.recipe_service.can_update([found.slug]):
        raise PermissionDenied("The recipe is locked, or its household doesn't let other households edit it.")

    try:
        updated, names = _write_recipe(ctx, fields, partial(ctx.recipe_service.patch_one, found.slug), found)
    except IntegrityError as e:
        # A new name changes the slug, which is unique in the group. The failed write was rolled back.
        if fields.name is None:
            raise
        slug = create_recipe_slug(fields.name)
        taken = ctx.group_repos.recipes.get_one(slug, key="slug")
        if taken is None or taken.id == found.id:
            raise
        raise ToolError(
            f"A recipe named '{taken.name}' already exists, so this recipe can't take the name "
            f"'{fields.name.strip()}'. Choose another name."
        ) from e
    _attribute(ctx, updated, "recipe.updated-via-client")
    publish_recipe_updated(ctx.publish, ctx.translator, updated, ctx.group.slug, ctx.base_url)
    return _write_result(ctx, updated, names)


async def update_recipe(
    recipe: RecipeParam,
    name: Annotated[str | None, Field(min_length=1, description="A new name. The slug changes with it.")] = None,
    description: DescriptionParam = None,
    servings: ServingsParam = None,
    prep_minutes: PrepMinutesParam = None,
    cook_minutes: CookMinutesParam = None,
    total_minutes: TotalMinutesParam = None,
    ingredients: IngredientsParam = None,
    instructions: InstructionsParam = None,
    notes: NotesParam = None,
    tags: TagsParam = None,
    categories: CategoriesParam = None,
    tools: ToolsParam = None,
    nutrition: NutritionParam = None,
    source_url: SourceUrlParam = None,
    new_foods: NewFoodsParam = None,
    new_units: NewUnitsParam = None,
) -> RecipeWriteResult:
    """
    Change a recipe. Only the fields sent change. A list that is sent (ingredients, instructions, notes, tags,
    categories, tools) replaces the recipe's whole list, so send every entry to keep, as get_recipe returns them.
    Ingredients follow the same rules as create_recipe.
    """
    fields = RecipeFields(
        name=name,
        description=description,
        servings=servings,
        prep_minutes=prep_minutes,
        cook_minutes=cook_minutes,
        total_minutes=total_minutes,
        ingredients=ingredients,
        instructions=instructions,
        notes=notes,
        tags=tags,
        categories=categories,
        tools=tools,
        nutrition=nutrition,
        source_url=source_url,
        new_foods=new_foods,
        new_units=new_units,
    )
    return await run_tool(lambda ctx: _update_recipe(ctx, recipe, fields))


def _delete_recipe(ctx: ToolContext, recipe: str, confirm: bool) -> DeleteResult:
    found = find_recipe(ctx, recipe)
    require_confirmation(confirm, f"deleting the recipe '{found.name}'")

    deleted = ctx.recipe_service.delete_one(found.slug)
    publish_recipe_deleted(ctx.publish, ctx.translator, deleted)
    return DeleteResult(id=str(deleted.id), name=deleted.name)


async def delete_recipe(recipe: RecipeParam, confirm: Confirm = False) -> DeleteResult:
    """
    Delete a recipe the user owns, for good. Get the user's approval before calling it with confirm: true; without
    it, nothing happens.
    """
    return await run_tool(lambda ctx: _delete_recipe(ctx, recipe, confirm))


def _import_recipe_from_url(
    ctx: ToolContext, url: str, include_tags: bool, include_categories: bool
) -> RecipeWriteResult:
    create = partial(
        ctx.recipe_service.create_from_url, url, include_tags=include_tags, include_categories=include_categories
    )
    try:
        # The scraper is async; this tool body runs on a worker thread, so it runs on the event loop
        recipe = from_thread.run(create)
    except (HTTPException, NoRecipeDataError) as e:
        raise ToolError(
            f"No recipe could be read from {url}. Check that it's a recipe page, or write the recipe with "
            "create_recipe instead."
        ) from e
    except ForceTimeoutException as e:
        raise ToolError(f"Reading {url} took too long. Try again, or write the recipe with create_recipe.") from e

    _attribute(ctx, recipe, "recipe.created-via-client")
    publish_recipe_created(ctx.publish, ctx.translator, recipe, ctx.group.slug, ctx.base_url)
    return _write_result(ctx, recipe)


async def import_recipe_from_url(
    url: Annotated[str, Field(min_length=1, description="The recipe page's URL.")],
    include_tags: Annotated[bool, Field(description="Also add the tags the page lists.")] = False,
    include_categories: Annotated[bool, Field(description="Also add the categories the page lists.")] = False,
) -> RecipeWriteResult:
    """
    Import a recipe from a web page, as the Spork UI's import does, including its image. The recipe is owned by the
    user. Check the result: imported ingredients may not be linked to foods.
    """
    return await run_tool(lambda ctx: _import_recipe_from_url(ctx, url, include_tags, include_categories))


def _set_recipe_image_from_url(ctx: ToolContext, recipe: str, url: str) -> RecipeDetail:
    found = find_recipe(ctx, recipe)
    try:
        from_thread.run(ctx.recipe_service.set_image_from_url, found.slug, url)
    except NotAnImageError as e:
        raise ToolError(f"{url} isn't an image. Pass the address of the image itself, not a page showing it.") from e
    except InvalidDomainError as e:
        raise ToolError(f"Spork isn't allowed to download from {url}.") from e
    except ImageDownloadError as e:
        raise ToolError(f"No image could be downloaded from {url}.") from e

    return recipe_detail(ctx, ctx.recipe_service.get_one(found.id))


async def set_recipe_image_from_url(
    recipe: RecipeParam,
    url: Annotated[str, Field(min_length=1, description="The image's URL.")],
) -> RecipeDetail:
    """Download an image and make it the recipe's picture, replacing the one it has."""
    return await run_tool(lambda ctx: _set_recipe_image_from_url(ctx, recipe, url))


def register(server: MCPServer) -> None:
    server.add_tool(search_recipes, annotations=READ_ONLY)
    server.add_tool(get_recipe, annotations=READ_ONLY)
    server.add_tool(create_recipe, annotations=ADDS)
    server.add_tool(update_recipe, annotations=CHANGES)
    server.add_tool(delete_recipe, annotations=DELETES)
    server.add_tool(import_recipe_from_url, annotations=ADDS.model_copy(update={"open_world_hint": True}))
    server.add_tool(set_recipe_image_from_url, annotations=CHANGES.model_copy(update={"open_world_hint": True}))
