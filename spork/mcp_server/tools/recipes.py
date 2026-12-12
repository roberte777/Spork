from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from typing import Annotated, Any
from uuid import UUID

import httpx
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
from spork.pkgs import safehttp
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
from spork.services.scraper.scraper import create_from_html
from spork.services.scraper.scraper_strategies import ForceTimeoutException
from spork.services.urls import url_constructors as urls

from ..change_report import describe_changes
from ..context import ToolContext, run_tool
from ..import_checks import heading_only, import_warnings
from ..import_linking import link_ingredients
from ..ingredients import NameResolver, ResolvedNames
from ..recipe_edits import (
    INGREDIENT_PREFIX,
    NOTE_PREFIX,
    STEP_PREFIX,
    Headings,
    apply_changes,
    check_changes,
    content_version,
    item_ids,
)
from ..schemas import (
    DEFAULT_PER_PAGE,
    DeleteResult,
    IngredientChanges,
    IngredientEntry,
    IngredientInput,
    IngredientResult,
    IngredientUpdate,
    InstructionChanges,
    InstructionEntry,
    InstructionInput,
    InstructionResult,
    InstructionUpdate,
    NewFoodInput,
    NoteChanges,
    NoteEntry,
    NoteInput,
    NoteResult,
    NoteUpdate,
    NutritionInput,
    OrganizerChanges,
    Page,
    PageNumber,
    PerPage,
    RecipeDetail,
    RecipeLinkInput,
    RecipeRef,
    RecipeSummaryResult,
    RecipeWriteResult,
    recipe_key,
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
    ids = item_ids(INGREDIENT_PREFIX, len(recipe.recipe_ingredient))
    return [
        IngredientResult(
            id=id,
            section=ingredient.title or None,
            quantity=ingredient.quantity or None,
            unit=ingredient.unit.name if ingredient.unit else None,
            food=ingredient.food.name if ingredient.food else None,
            note=ingredient.note or None,
            recipe=_linked_recipe_ref(ctx, ingredient.referenced_recipe),
            display=None if heading_only(ingredient) else ingredient.display or None,
        )
        for id, ingredient in zip(ids, recipe.recipe_ingredient, strict=True)
    ]


def _instructions(recipe: RecipeOut) -> list[InstructionResult]:
    ids = item_ids(STEP_PREFIX, len(recipe.recipe_instructions))
    return [
        InstructionResult(
            id=id,
            section=step.title or None,
            summary=step.summary or None,
            text=step.text or None,
            timer_seconds=step.duration_seconds,
        )
        for id, step in zip(ids, recipe.recipe_instructions, strict=True)
    ]


def _notes(recipe: RecipeOut) -> list[NoteResult]:
    ids = item_ids(NOTE_PREFIX, len(recipe.notes))
    return [NoteResult(id=id, title=note.title, text=note.text) for id, note in zip(ids, recipe.notes, strict=True)]


VERSIONED_FIELDS = {
    "name",
    "description",
    "servings",
    "yield_quantity",
    "yield_text",
    "prep_minutes",
    "cook_minutes",
    "total_minutes",
    "prep_time",
    "cook_time",
    "total_time",
    "ingredients",
    "instructions",
    "notes",
    "tags",
    "categories",
    "tools",
    "nutrition",
    "source_url",
}
"""What a recipe's version covers: everything update_recipe can change, and nothing else, so a new rating or
image doesn't refuse an edit."""


def _sorted_names(organizers: Sequence[Any]) -> list[str]:
    """Names in order ignoring case, with ties broken by case, so the order and version don't depend on load order."""
    return sorted((organizer.name for organizer in organizers), key=lambda name: (name.lower(), name))


def recipe_detail(ctx: ToolContext, recipe: RecipeOut) -> RecipeDetail:
    detail = RecipeDetail(
        **recipe_ref(ctx, recipe).model_dump(),
        version="",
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
        notes=_notes(recipe),
        tags=_sorted_names(recipe.tags),
        categories=_sorted_names(recipe.recipe_category),
        tools=_sorted_names(recipe.tools),
        nutrition={key: value for key, value in recipe.nutrition.model_dump().items() if value},
        rating=recipe.rating or None,
    )
    detail.version = content_version(detail.model_dump(include=VERSIONED_FIELDS))
    return detail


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
        description="The ingredients in order, each structured ({quantity, unit, food, note, recipe}); free-text "
        "lines aren't accepted. Put `section` on the first ingredient of each section. Every food and unit must be "
        "one Spork knows by that exact name (search_foods and search_units find them), or be listed in new_foods "
        "or new_units."
    ),
]
InstructionsParam = Annotated[
    list[InstructionInput] | None,
    Field(description="The steps in order. Put `section` on the first step of each section."),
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
    list[NewFoodInput | str] | None,
    Field(
        description="Foods to create, each {name, label} or just a name. The name is the exact one an ingredient "
        "uses. Only list a food after search_foods found no food it is: a name that is an existing food's name, "
        "plural or alias is rejected. Give each a label (list_labels lists them) so shopping lists sort it."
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
    nutrition: NutritionInput | None = None
    source_url: str | None = None
    new_foods: list[NewFoodInput | str] | None = None
    new_units: list[str] | None = None

    def scalar_data(self, existing: RecipeOut | None = None) -> dict[str, Any]:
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
        if self.nutrition is not None:
            # Only the values sent change, so an update that sets calories keeps the protein
            sent = self.nutrition.model_dump(include=self.nutrition.model_fields_set)
            current = existing.nutrition.model_dump() if existing else {}
            data["nutrition"] = Nutrition(**{**current, **sent})
        if self.source_url is not None:
            data["org_url"] = self.source_url
        return data


def _section(value: str | None) -> str | None:
    return value.strip() if value and value.strip() else None


def _id_of(item: Any) -> Any:
    return getattr(item, "id", None) if item is not None else None


def _ingredient_content(ingredient: RecipeIngredient) -> tuple[Any, ...]:
    """What an ingredient's original text describes: its quantity, unit, food and note."""
    return (ingredient.quantity or 0, _id_of(ingredient.unit), _id_of(ingredient.food), (ingredient.note or "").strip())


class _Lookups:
    """The foods, units and linked recipes a write's ingredients name, resolved before anything is written."""

    def __init__(self, names: ResolvedNames, links: dict[str, RecipeDraft]) -> None:
        self.names = names
        self.links = links

    def link(self, recipe: str | RecipeLinkInput | None) -> RecipeDraft | None:
        key = recipe_key(recipe)
        return self.links[key] if key is not None else None

    def new_ingredient(self, entry: IngredientEntry) -> RecipeIngredient:
        return RecipeIngredient(
            title=_section(entry.section),
            quantity=entry.quantity,
            unit=self.names.unit(entry.unit),
            food=self.names.food(entry.food),
            note=(entry.note or "").strip(),
            referenced_recipe=self.link(entry.recipe),
        )

    def update_ingredient(self, old: RecipeIngredient, change: IngredientUpdate) -> RecipeIngredient:
        """A copy of `old` with the fields `change` sent. Its reference id, which steps link to, and its
        substitutions are kept; its original text only while it still describes the ingredient."""
        sent = change.model_fields_set
        new = old.model_copy(deep=True)
        if "section" in sent:
            new.title = _section(change.section)
        if "quantity" in sent:
            new.quantity = change.quantity or 0
        if "unit" in sent:
            new.unit = self.names.unit(change.unit)
        if "food" in sent:
            new.food = self.names.food(change.food)
        if "note" in sent:
            new.note = (change.note or "").strip()
        if "recipe" in sent:
            new.referenced_recipe = self.link(change.recipe)

        if _ingredient_content(new) != _ingredient_content(old):
            new.original_text = None
        new.display = ""
        if heading_only(new) and not new.title:
            raise ToolError(f"Ingredient {change.id} would have nothing left. Remove it instead.")
        return new


INGREDIENT_HEADINGS = Headings[RecipeIngredient](
    get=lambda ingredient: ingredient.title or None,
    set=lambda ingredient, heading: ingredient.model_copy(update={"title": heading}),
    only=heading_only,
)


def _new_step(entry: InstructionEntry) -> RecipeStep:
    return RecipeStep(
        title=_section(entry.section) or "",
        summary=(entry.summary or "").strip(),
        text=(entry.text or "").strip(),
        duration_seconds=entry.timer_seconds,
    )


def _update_step(old: RecipeStep, change: InstructionUpdate) -> RecipeStep:
    """A copy of `old` with the fields `change` sent. Its links to ingredients and notes are kept."""
    sent = change.model_fields_set
    new = old.model_copy(deep=True)
    if "section" in sent:
        new.title = _section(change.section) or ""
    if "summary" in sent:
        new.summary = (change.summary or "").strip()
    if "text" in sent:
        new.text = (change.text or "").strip()
    if "timer_seconds" in sent:
        new.duration_seconds = change.timer_seconds
    if not (new.title or new.summary or new.text):
        raise ToolError(f"Step {change.id} would have nothing left. Remove it instead.")
    return new


STEP_HEADINGS = Headings[RecipeStep](
    get=lambda step: step.title or None,
    set=lambda step, heading: step.model_copy(update={"title": heading}),
    only=lambda step: not (step.summary or step.text),
)


def _timer_warnings(old_steps: Sequence[RecipeStep], changes: InstructionChanges) -> list[str]:
    """
    Steps whose text changed while a timer they had didn't: the timer may no longer match. A new summary or section
    doesn't count, nor does text sent back unchanged.
    """
    steps = dict(zip(item_ids(STEP_PREFIX, len(old_steps)), old_steps, strict=True))
    warnings = []
    for change in changes.update:
        old = steps[change.id]
        sent = change.model_fields_set
        text_changed = "text" in sent and (change.text or "").strip() != (old.text or "").strip()
        if old.duration_seconds and "timer_seconds" not in sent and text_changed:
            warnings.append(
                f"Step {change.id}'s text changed but its {old.duration_seconds}-second timer didn't. If the "
                "step's time changed, update timer_seconds too."
            )
    return warnings


def _new_note(entry: NoteEntry) -> RecipeNote:
    return RecipeNote(title=entry.title, text=entry.text)


def _update_note(old: RecipeNote, change: NoteUpdate) -> RecipeNote:
    """A copy of `old` with the fields `change` sent. Its reference id, which steps link to, is kept."""
    new = old.model_copy(deep=True)
    if change.title is not None:
        new.title = change.title
    if change.text is not None:
        new.text = change.text
    return new


ORGANIZER_KINDS: dict[type[Tag] | type[Category] | type[Tool], str] = {Tag: "tag", Category: "category", Tool: "tool"}


class _Organizers:
    """
    Resolves organizer names to the group's organizers, creating missing ones, and remembers what it created so a
    write that then fails can delete them again.
    """

    def __init__(self, ctx: ToolContext) -> None:
        self.ctx = ctx
        self.created: list[tuple[type[Tag] | type[Category] | type[Tool], str]] = []

    def resolve[T: OrganizerDraft](
        self, model: type[Tag] | type[Category] | type[Tool], draft: type[T], names: list[str]
    ) -> list[T]:
        """The group's organizers with these names, ignoring case, creating the missing ones."""
        names = [name for name in names if name.strip()]
        if not names:
            return []
        repo = self.ctx.repos.recipes
        before = repo.organizer_ids(model)
        found: dict[str, T] = {}
        for name in names:
            organizer = repo.resolve_organizer(model, name)
            if organizer["id"] not in before and organizer["id"] not in found:
                self.created.append((model, organizer["id"]))
            found.setdefault(organizer["id"], draft.model_validate(organizer))
        return list(found.values())

    def changed[T: OrganizerDraft](
        self,
        model: type[Tag] | type[Category] | type[Tool],
        draft: type[T],
        current: Sequence[Any],
        changes: OrganizerChanges,
    ) -> list[T]:
        """The recipe's organizers of one kind after `changes`. Check them with `check_removals` first."""
        removed = {name.strip().lower() for name in changes.remove}
        kept = [
            draft.model_validate(organizer.model_dump())
            for organizer in current
            if organizer.name.strip().lower() not in removed
        ]
        added = [
            organizer
            for organizer in self.resolve(model, draft, changes.add)
            if organizer.id not in {k.id for k in kept}
        ]
        return kept + added

    def discard_created(self) -> None:
        """Deletes the organizers this write created. Nothing links to them, since the write failed."""
        for model in ORGANIZER_KINDS:
            self.ctx.repos.recipes.delete_organizers(model, [id for kind, id in self.created if kind is model])
        self.created = []


def _check_removals(
    model: type[Tag] | type[Category] | type[Tool], current: Sequence[Any], changes: OrganizerChanges
) -> None:
    names = {organizer.name.strip().lower() for organizer in current}
    missing = [name for name in changes.remove if name.strip().lower() not in names]
    if missing:
        kind = ORGANIZER_KINDS[model]
        listed = ", ".join(f"'{name}'" for name in missing)
        raise ToolError(f"The recipe has no {kind} named {listed}, so there's nothing to remove.")


def _recipe_links(ctx: ToolContext, keys: Sequence[str | None], recipe: RecipeOut | None) -> dict[str, RecipeDraft]:
    """
    The recipes the ingredients link to, keyed by the id or slug each entry names. Each must be a recipe of the group,
    and an update can't link `recipe` to itself or to a recipe that leads back to it.
    """
    links: dict[str, RecipeDraft] = {}
    unknown: list[str] = []
    for key in keys:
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


def _lookups(
    ctx: ToolContext,
    fields: RecipeFields,
    entries: Sequence[IngredientEntry | IngredientUpdate],
    recipe: RecipeOut | None,
) -> _Lookups:
    """Resolves the foods, units and linked recipes `entries` name. Raises before anything is written."""

    def sent(entry: IngredientEntry | IngredientUpdate, field: str) -> str | None:
        return getattr(entry, field) if field in entry.model_fields_set else None

    names = NameResolver(ctx.repos).resolve(
        (sent(entry, "food") for entry in entries),
        (sent(entry, "unit") for entry in entries),
        fields.new_foods or [],
        fields.new_units or [],
    )
    links = _recipe_links(ctx, [recipe_key(entry.recipe) for entry in entries], recipe)
    return _Lookups(names, links)


def _write(
    ctx: ToolContext,
    lookups: _Lookups,
    organizers: _Organizers,
    build: Callable[[], dict[str, Any]],
    write: Callable[[RecipeDraft], RecipeOut],
) -> RecipeOut:
    """
    Creates the foods and units the call listed, builds the draft and writes it. A failure anywhere removes the
    foods, units and organizers the call created, so a refused write leaves nothing behind.
    """
    lookups.names.create_new()
    try:
        return write(RecipeDraft(**build()))
    except Exception:
        lookups.names.discard_new()
        organizers.discard_created()
        raise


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


def _write_result(
    ctx: ToolContext,
    recipe: RecipeOut,
    names: ResolvedNames | None = None,
    warnings: list[str] | None = None,
    describe: Callable[[RecipeDetail], list[str]] | None = None,
) -> RecipeWriteResult:
    """The result of a write. `describe` lists what changed, given the recipe as saved."""
    detail = recipe_detail(ctx, recipe)
    return RecipeWriteResult(
        **detail.model_dump(),
        created_foods=[food.name for food in names.created_foods] if names else [],
        created_units=[unit.name for unit in names.created_units] if names else [],
        warnings=warnings or [],
        changes=describe(detail) if describe else [],
    )


@dataclass
class _CreateLists:
    ingredients: list[IngredientInput] | None
    instructions: list[InstructionInput] | None
    notes: list[NoteInput] | None
    tags: list[str] | None
    categories: list[str] | None
    tools: list[str] | None


def _create_recipe(ctx: ToolContext, fields: RecipeFields, lists: _CreateLists) -> RecipeWriteResult:
    if fields.name is not None:
        create_recipe_slug(fields.name)
    lookups = _lookups(ctx, fields, lists.ingredients or [], None)
    data = fields.scalar_data()
    if lists.instructions is not None:
        data["recipe_instructions"] = [_new_step(entry) for entry in lists.instructions]
    if lists.notes is not None:
        data["notes"] = [_new_note(entry) for entry in lists.notes]
    RecipeDraft(**data)

    organizers = _Organizers(ctx)

    def build() -> dict[str, Any]:
        if lists.ingredients is not None:
            data["recipe_ingredient"] = [lookups.new_ingredient(entry) for entry in lists.ingredients]
        data["tags"] = organizers.resolve(Tag, TagDraft, lists.tags or [])
        data["recipe_category"] = organizers.resolve(Category, CategoryDraft, lists.categories or [])
        data["tools"] = organizers.resolve(Tool, ToolDraft, lists.tools or [])
        return data

    recipe = _write(ctx, lookups, organizers, build, ctx.recipe_service.create_one)
    _attribute(ctx, recipe, "recipe.created-via-client")
    publish_recipe_created(ctx.publish, ctx.translator, recipe, ctx.group.slug, ctx.base_url)
    return _write_result(ctx, recipe, lookups.names)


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
    choose from. To add a food or unit Spork doesn't have, list it in new_foods (with its shopping list label) or
    new_units. Returns the recipe as saved, with the foods each ingredient linked to.
    """
    fields = RecipeFields(
        name=name,
        description=description,
        servings=servings,
        prep_minutes=prep_minutes,
        cook_minutes=cook_minutes,
        total_minutes=total_minutes,
        nutrition=nutrition,
        source_url=source_url,
        new_foods=new_foods,
        new_units=new_units,
    )
    lists = _CreateLists(ingredients, instructions, notes, tags, categories, tools)
    return await run_tool(lambda ctx: _create_recipe(ctx, fields, lists))


@dataclass
class _UpdateLists:
    ingredients: IngredientChanges | None
    instructions: InstructionChanges | None
    notes: NoteChanges | None
    tags: OrganizerChanges | None
    categories: OrganizerChanges | None
    tools: OrganizerChanges | None


def _update_recipe(
    ctx: ToolContext, recipe: str, version: str, fields: RecipeFields, lists: _UpdateLists
) -> RecipeWriteResult:
    found = find_recipe(ctx, recipe)
    # Checked before the write, which would refuse too, but only after new foods and organizers were created
    if not ctx.recipe_service.can_update([found.slug]):
        raise PermissionDenied("The recipe is locked, or its household doesn't let other households edit it.")
    before = recipe_detail(ctx, found)
    if before.version != version.strip():
        raise ToolError(
            f"'{found.name}' changed since that version was read, so nothing was saved. Call get_recipe for the "
            "current version and its ids, then make the change again."
        )

    # Everything that can refuse the call runs before anything is written
    if fields.name is not None:
        create_recipe_slug(fields.name)
    ingredient_changes = lists.ingredients
    if ingredient_changes is not None:
        check_changes("ingredient", INGREDIENT_PREFIX, len(found.recipe_ingredient), ingredient_changes)
    if lists.instructions is not None:
        check_changes("step", STEP_PREFIX, len(found.recipe_instructions), lists.instructions)
    if lists.notes is not None:
        check_changes("note", NOTE_PREFIX, len(found.notes), lists.notes)
    for model, current, changes in (
        (Tag, found.tags, lists.tags),
        (Category, found.recipe_category, lists.categories),
        (Tool, found.tools, lists.tools),
    ):
        if changes is not None:
            _check_removals(model, current, changes)

    entries: list[IngredientEntry | IngredientUpdate] = (
        [*ingredient_changes.update, *ingredient_changes.add] if ingredient_changes is not None else []
    )
    lookups = _lookups(ctx, fields, entries, found)
    data = fields.scalar_data(found)
    warnings: list[str] = []
    if lists.instructions is not None:
        data["recipe_instructions"], step_warnings = apply_changes(
            "step", STEP_PREFIX, found.recipe_instructions, lists.instructions, _update_step, _new_step, STEP_HEADINGS
        )
        warnings += _timer_warnings(found.recipe_instructions, lists.instructions) + step_warnings
    if lists.notes is not None:
        data["notes"], _ = apply_changes("note", NOTE_PREFIX, found.notes, lists.notes, _update_note, _new_note)
    RecipeDraft(**data)

    organizers = _Organizers(ctx)

    def build() -> dict[str, Any]:
        if ingredient_changes is not None:
            data["recipe_ingredient"], ingredient_warnings = apply_changes(
                "ingredient",
                INGREDIENT_PREFIX,
                found.recipe_ingredient,
                ingredient_changes,
                lookups.update_ingredient,
                lookups.new_ingredient,
                INGREDIENT_HEADINGS,
            )
            warnings[:0] = ingredient_warnings
        if lists.tags is not None:
            data["tags"] = organizers.changed(Tag, TagDraft, found.tags, lists.tags)
        if lists.categories is not None:
            data["recipe_category"] = organizers.changed(
                Category, CategoryDraft, found.recipe_category, lists.categories
            )
        if lists.tools is not None:
            data["tools"] = organizers.changed(Tool, ToolDraft, found.tools, lists.tools)
        return data

    try:
        updated = _write(ctx, lookups, organizers, build, partial(ctx.recipe_service.patch_one, found.slug))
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
    describe = partial(
        describe_changes,
        before,
        ingredients=lists.ingredients,
        instructions=lists.instructions,
        notes=lists.notes,
    )
    return _write_result(ctx, updated, lookups.names, warnings, describe)


OrganizerChangesParam = Annotated[
    OrganizerChanges | None,
    Field(description="Names to add to the recipe and names to remove from it. The others stay."),
]


async def update_recipe(
    recipe: RecipeParam,
    version: Annotated[
        str,
        Field(
            description="The recipe's version from your latest get_recipe. If the recipe changed since, nothing is "
            "saved, and you need to read it again."
        ),
    ],
    name: Annotated[str | None, Field(min_length=1, description="A new name. The slug changes with it.")] = None,
    description: DescriptionParam = None,
    servings: ServingsParam = None,
    prep_minutes: PrepMinutesParam = None,
    cook_minutes: CookMinutesParam = None,
    total_minutes: TotalMinutesParam = None,
    ingredients: Annotated[
        IngredientChanges | None,
        Field(description="Ingredients to update, add or remove, by the ids get_recipe returned."),
    ] = None,
    instructions: Annotated[
        InstructionChanges | None,
        Field(description="Steps to update, add or remove, by the ids get_recipe returned."),
    ] = None,
    notes: Annotated[
        NoteChanges | None,
        Field(description="Notes to update, add or remove, by the ids get_recipe returned."),
    ] = None,
    tags: OrganizerChangesParam = None,
    categories: OrganizerChangesParam = None,
    tools: OrganizerChangesParam = None,
    nutrition: Annotated[
        NutritionInput | None, Field(description="Nutrition values to set. Only the values sent change.")
    ] = None,
    source_url: SourceUrlParam = None,
    new_foods: NewFoodsParam = None,
    new_units: NewUnitsParam = None,
) -> RecipeWriteResult:
    """
    Change a recipe. Call get_recipe first: pass its version, and name ingredients, steps and notes by its ids.
    Only what the call names changes. Every other field, ingredient, step and note stays exactly as it is, so never
    resend the whole recipe to change part of it. A recipe edited in Spork since your get_recipe is refused; read it
    again. Ingredients follow the same rules as create_recipe. A section's heading belongs to the entry that starts
    it: removing that entry moves the heading to an entry added in its place, if that has no section of its own, else
    to the next entry of the section, and `order` moves the heading with its entry. Check the result's warnings, and
    its changes, which list everything that differs from the version you read. The result's version and ids are
    current: use them for a next change without reading the recipe again.
    """
    fields = RecipeFields(
        name=name,
        description=description,
        servings=servings,
        prep_minutes=prep_minutes,
        cook_minutes=cook_minutes,
        total_minutes=total_minutes,
        nutrition=nutrition,
        source_url=source_url,
        new_foods=new_foods,
        new_units=new_units,
    )
    lists = _UpdateLists(ingredients, instructions, notes, tags, categories, tools)
    return await run_tool(lambda ctx: _update_recipe(ctx, recipe, version, fields, lists))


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


def _blocked_url(url: str, error: Exception) -> ToolError:
    """The error for a URL Spork refused to fetch: one whose host doesn't exist, or one it isn't allowed to reach."""
    if "could not resolve host" in str(error):
        return ToolError(f"Spork couldn't find the site at {url}. Check the address.")
    return ToolError(
        f"Spork won't fetch {url}: it points at a private or local network address, or Spork's settings block it."
    )


def _check_not_imported(ctx: ToolContext, url: str) -> None:
    """Refuses to import a page a recipe of the group was already saved from."""
    existing = ctx.group_repos.recipes.get_by_source_url(url)
    if existing is not None:
        raise ToolError(
            f"'{existing.name}' was already saved from {url} ({recipe_ref(ctx, existing).url}), so nothing was "
            "imported. Use that recipe, or ask the user whether they want a second copy and call again with "
            "allow_duplicate: true."
        )


def _import_recipe_from_url(
    ctx: ToolContext, url: str, include_tags: bool, include_categories: bool, allow_duplicate: bool
) -> RecipeWriteResult:
    if not allow_duplicate:
        _check_not_imported(ctx, url)

    scrape = partial(
        create_from_html,
        url,
        ctx.repos,
        ctx.translator,
        include_tags=include_tags,
        include_categories=include_categories,
    )
    try:
        # The scraper is async; this tool body runs on a worker thread, so it runs on the event loop
        draft, extras = from_thread.run(scrape)
    except (HTTPException, NoRecipeDataError) as e:
        raise ToolError(
            f"No recipe could be read from {url}. Check that it's a recipe page, or write the recipe with "
            "create_recipe instead."
        ) from e
    except (ForceTimeoutException, safehttp.ForcedTimeoutException) as e:
        raise ToolError(f"Reading {url} took too long. Try again, or write the recipe with create_recipe.") from e
    except safehttp.InvalidDomainError as e:
        raise _blocked_url(url, e) from e
    except safehttp.ResponseTooLargeError as e:
        raise ToolError(f"The page at {url} is too large for Spork to read.") from e
    except httpx.HTTPError as e:
        raise ToolError(f"Spork couldn't connect to {url}. Check the address, or try again later.") from e

    draft.recipe_ingredient, readings = link_ingredients(ctx, draft.recipe_ingredient)
    recipe = ctx.recipe_service.create_from_scraped(draft, extras, include_tags, include_categories)
    _attribute(ctx, recipe, "recipe.created-via-client")
    publish_recipe_created(ctx.publish, ctx.translator, recipe, ctx.group.slug, ctx.base_url)
    warnings = import_warnings(
        recipe.recipe_ingredient,
        recipe.recipe_instructions,
        {id: reading.describe(id) for id, reading in readings.items()},
    )
    return _write_result(ctx, recipe, warnings=warnings)


async def import_recipe_from_url(
    url: Annotated[str, Field(min_length=1, description="The recipe page's URL.")],
    include_tags: Annotated[bool, Field(description="Also add the tags the page lists.")] = False,
    include_categories: Annotated[bool, Field(description="Also add the categories the page lists.")] = False,
    allow_duplicate: Annotated[
        bool,
        Field(
            description="Import the page even though a recipe was already saved from it. Only once the user said "
            "they want a second copy."
        ),
    ] = False,
) -> RecipeWriteResult:
    """
    Import a recipe from a web page, as the Spork UI's import does, including its image. The recipe is owned by the
    user. A page a recipe was already saved from is refused, naming that recipe. Spork links each ingredient line
    whose food and unit match ones it knows exactly; the rest stay as free text, which won't merge on shopping lists
    or match food searches. The import isn't finished until its warnings are dealt with: they list those lines with
    what Spork's parser read in each, to link with update_recipe.
    """
    return await run_tool(
        lambda ctx: _import_recipe_from_url(ctx, url, include_tags, include_categories, allow_duplicate)
    )


def _set_recipe_image_from_url(ctx: ToolContext, recipe: str, url: str) -> RecipeDetail:
    found = find_recipe(ctx, recipe)
    try:
        from_thread.run(ctx.recipe_service.set_image_from_url, found.slug, url)
    except NotAnImageError as e:
        raise ToolError(f"{url} isn't an image. Pass the address of the image itself, not a page showing it.") from e
    except InvalidDomainError as e:
        raise _blocked_url(url, e) from e
    except safehttp.ResponseTooLargeError as e:
        raise ToolError(f"The image at {url} is too large.") from e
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
