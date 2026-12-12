"""
Input and output models for the MCP tools. They describe tool I/O, not REST bodies, so they live outside
`spork/schema/`, where `just generate` would export them to TypeScript.
"""

import datetime
from typing import Annotated, Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer, model_validator

DEFAULT_PER_PAGE = 20
MAX_PER_PAGE = 100

PageNumber = Annotated[int, Field(ge=1, description="Page number, starting at 1.")]
PerPage = Annotated[int, Field(ge=1, le=MAX_PER_PAGE, description=f"Results per page, at most {MAX_PER_PAGE}.")]


class ToolModel(BaseModel):
    """Base for tool results. Fields that are None are left out, to keep results compact."""

    @model_serializer(mode="wrap")
    def _drop_none(self, handler: SerializerFunctionWrapHandler) -> Any:
        data = handler(self)
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class Page[T](ToolModel):
    """One page of a search or list."""

    page: int
    per_page: int
    total: int = Field(description="How many results there are across all pages.")
    items: list[T]


class ItemSummary(ToolModel):
    """The shape every summary shares: what identifies an item, and its page in the Spork UI."""

    id: UUID
    name: str
    slug: str
    url: str = Field(description="The item's page in the Spork UI.")


class InputModel(BaseModel):
    """Base for structured tool input. Unknown fields are rejected, so a misspelled field isn't silently dropped."""

    model_config = ConfigDict(extra="forbid")


def _blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


# ======================================================================================================================
# Recipe input


class RecipeLinkInput(InputModel):
    """Another recipe, as get_recipe returns it in an ingredient's `recipe`. Its id or slug picks it out."""

    id: UUID | None = None
    slug: str | None = None
    name: str | None = Field(None, description="Ignored: the id or slug decides.")
    url: str | None = Field(None, description="Ignored: the id or slug decides.")

    @model_validator(mode="after")
    def _id_or_slug(self) -> Self:
        if self.id is None and _blank(self.slug):
            raise ValueError("a linked recipe needs its id or slug")
        return self

    @property
    def key(self) -> str:
        """What finds the recipe: its id, else its slug."""
        return str(self.id) if self.id is not None else (self.slug or "").strip()


RecipeLinkField = Field(
    None,
    description="Another recipe this ingredient calls for, such as a sauce made separately: its slug or id, or the "
    "object get_recipe returns.",
)
SectionField = Field(
    None,
    description="Starts a section of the list at this entry, with this heading, such as 'Sauce'. The entries after "
    "it belong to the section until the next entry with a section.",
)
IgnoredIdField = Field(
    None, description="Ignored, so an entry get_recipe returned can be sent as it is. A new entry gets its own id."
)


class IngredientEntry(InputModel):
    """
    One ingredient: at least one of `quantity`, `unit`, `food`, `note` or `recipe`. An entry with only `section`
    is an empty heading.
    """

    section: str | None = SectionField
    quantity: float | None = Field(None, ge=0, description="How much, as a number: 0.5, not '1/2'.")
    unit: str | None = Field(None, description="A unit of measure Spork knows, by name, such as 'cup' or 'tablespoon'.")
    food: str | None = Field(None, description="A food Spork knows, such as 'garlic'. Call search_foods to check.")
    note: str | None = Field(None, description="Anything else, such as 'finely chopped' or 'salt to taste'.")
    recipe: str | RecipeLinkInput | None = RecipeLinkField

    @model_validator(mode="after")
    def _not_empty(self) -> Self:
        values = (self.section, self.quantity, self.unit, self.food, self.note, self.recipe)
        if all(_blank(value) for value in values):
            raise ValueError("an ingredient needs at least one of quantity, unit, food, note or recipe")
        return self

    @property
    def recipe_key(self) -> str | None:
        return recipe_key(self.recipe)


class IngredientInput(IngredientEntry):
    """An ingredient of a new recipe. It may be one get_recipe returned, so a recipe's list can be copied."""

    id: str | None = IgnoredIdField
    display: str | None = Field(None, description="Ignored: Spork builds it from the other fields.")


def recipe_key(recipe: str | RecipeLinkInput | None) -> str | None:
    """The linked recipe's id or slug, when there is one."""
    if isinstance(recipe, RecipeLinkInput):
        return recipe.key
    return recipe.strip() if recipe and recipe.strip() else None


TimerField = Field(
    None,
    ge=1,
    le=2147483647,
    description="The step's timer, in seconds. When a step's duration changes, change its timer to match.",
)


class InstructionEntry(InputModel):
    """One step: `text`, `summary` or both. An entry with only `section` is an empty heading."""

    section: str | None = SectionField
    summary: str | None = Field(None, description="A short title for the step.")
    text: str | None = Field(None, description="What to do in this step.")
    timer_seconds: int | None = TimerField

    @model_validator(mode="after")
    def _not_empty(self) -> Self:
        if all(_blank(value) for value in (self.section, self.summary, self.text)):
            raise ValueError("a step needs text or a summary")
        return self


class InstructionInput(InstructionEntry):
    """A step of a new recipe. It may be one get_recipe returned, so a recipe's steps can be copied."""

    id: str | None = IgnoredIdField


class NoteEntry(InputModel):
    title: str = Field(description="The note's heading, such as 'Storage'.")
    text: str


class NoteInput(NoteEntry):
    """A note of a new recipe. It may be one get_recipe returned, so a recipe's notes can be copied."""

    id: str | None = IgnoredIdField


# ======================================================================================================================
# Recipe changes
#
# update_recipe edits the entries of a list by the ids get_recipe returned. Only what a change names is touched, so
# leaving an entry out of a call never changes or deletes it.

ItemId = Annotated[str, Field(description="The entry's id, as get_recipe returned it.")]
AfterField = Field(
    None,
    description="Where to add it: after the entry with this id, or 'start' for the top. Leave it out to add it at "
    "the end. Entries added after the same entry keep the order they're sent in.",
)


class IngredientUpdate(InputModel):
    """Changes to one ingredient. Only the fields sent change; send null to clear one."""

    id: ItemId
    section: str | None = SectionField
    quantity: float | None = Field(None, ge=0)
    unit: str | None = None
    food: str | None = None
    note: str | None = None
    recipe: str | RecipeLinkInput | None = RecipeLinkField


class IngredientAdd(IngredientEntry):
    after: str | None = AfterField


class InstructionUpdate(InputModel):
    """Changes to one step. Only the fields sent change; send null to clear one."""

    id: ItemId
    section: str | None = SectionField
    summary: str | None = None
    text: str | None = None
    timer_seconds: int | None = TimerField


class InstructionAdd(InstructionEntry):
    after: str | None = AfterField


class NoteUpdate(InputModel):
    """Changes to one note. Only the fields sent change."""

    id: ItemId
    title: str | None = None
    text: str | None = None


class NoteAdd(NoteEntry):
    after: str | None = AfterField


RemoveField: Any = Field([], description="The ids of the entries to delete.")
OrderField = Field(
    None,
    description="To reorder the list: every id that remains after `remove`, each once, in the new order. Entries "
    "in `add` are then placed by their `after`.",
)


class IngredientChanges(InputModel):
    update: list[IngredientUpdate] = []
    add: list[IngredientAdd] = []
    remove: list[str] = RemoveField
    order: list[str] | None = OrderField


class InstructionChanges(InputModel):
    update: list[InstructionUpdate] = []
    add: list[InstructionAdd] = []
    remove: list[str] = RemoveField
    order: list[str] | None = OrderField


class NoteChanges(InputModel):
    update: list[NoteUpdate] = []
    add: list[NoteAdd] = []
    remove: list[str] = RemoveField
    order: list[str] | None = OrderField


class OrganizerChanges(InputModel):
    add: list[str] = Field(
        [], description="Names to add. Each links to the one with that name, ignoring case, or creates it."
    )
    remove: list[str] = Field(
        [], description="Names to remove from the recipe, ignoring case. Nothing is deleted from Spork."
    )


class NutritionInput(InputModel):
    """Nutrition per serving, as free text such as '300 kcal' or '12 g'."""

    calories: str | None = None
    carbohydrate_content: str | None = None
    cholesterol_content: str | None = None
    fat_content: str | None = None
    fiber_content: str | None = None
    protein_content: str | None = None
    saturated_fat_content: str | None = None
    sodium_content: str | None = None
    sugar_content: str | None = None
    trans_fat_content: str | None = None
    unsaturated_fat_content: str | None = None


class NewFoodInput(InputModel):
    """A food to create, with the label that sorts it on shopping lists."""

    name: str = Field(min_length=1, description="The food's name, exactly as an ingredient uses it.")
    label: str | None = Field(
        None,
        description="The shopping list label the food is filed under, such as 'Produce' or 'Spices': one of the "
        "group's labels, by name. list_labels lists them.",
    )


# ======================================================================================================================
# Shopping list input


class ShoppingListItemInput(InputModel):
    """An item to buy: a food with a quantity and unit, or just a note such as 'paper towels'."""

    quantity: float | None = Field(None, gt=0, description="How much, as a number. Defaults to 1.")
    unit: str | None = Field(None, description="A unit of measure Spork knows, by name or abbreviation.")
    food: str | None = Field(None, description="A food Spork knows. Call search_foods to check.")
    note: str | None = Field(None, description="Free text, such as 'paper towels' or 'ripe'.")

    @model_validator(mode="after")
    def _food_or_note(self) -> Self:
        if _blank(self.food) and _blank(self.note):
            raise ValueError("an item needs a food or a note")
        return self


# ======================================================================================================================
# Recipes


class RecipeSummaryResult(ItemSummary):
    description: str | None = None
    tags: list[str] = []
    categories: list[str] = []
    tools: list[str] = []
    total_minutes: int | None = None
    servings: float | None = None
    rating: float | None = None


class RecipeRef(ItemSummary):
    """A recipe that something else refers to."""


class IngredientResult(ToolModel):
    id: str = Field(description="Names this entry in update_recipe, for this version of the recipe only.")
    section: str | None = Field(None, description="The heading of the section this entry starts.")
    quantity: float | None = None
    unit: str | None = None
    food: str | None = None
    note: str | None = None
    recipe: RecipeRef | None = Field(
        None, description="Another recipe this ingredient calls for, such as a sauce made separately."
    )
    display: str | None = Field(None, description="The ingredient as the recipe page shows it.")


class InstructionResult(ToolModel):
    id: str = Field(description="Names this step in update_recipe, for this version of the recipe only.")
    section: str | None = Field(None, description="The heading of the section this step starts.")
    summary: str | None = None
    text: str | None = None
    timer_seconds: int | None = Field(None, description="The step's timer, in seconds.")


class NoteResult(ToolModel):
    id: str = Field(description="Names this note in update_recipe, for this version of the recipe only.")
    title: str
    text: str


class RecipeDetail(ItemSummary):
    version: str = Field(
        description="Pass it to update_recipe, which refuses the change if the recipe changed since this read."
    )
    description: str | None = None
    image_url: str | None = None
    source_url: str | None = None
    servings: float | None = None
    yield_quantity: float | None = None
    yield_text: str | None = None
    prep_minutes: int | None = None
    cook_minutes: int | None = None
    total_minutes: int | None = None
    prep_time: str | None = Field(None, description="Free text about the prep time, as the recipe states it.")
    cook_time: str | None = Field(None, description="Free text about the cook time, as the recipe states it.")
    total_time: str | None = Field(None, description="Free text about the total time, as the recipe states it.")
    ingredients: list[IngredientResult] = []
    instructions: list[InstructionResult] = []
    notes: list[NoteResult] = []
    tags: list[str] = []
    categories: list[str] = []
    tools: list[str] = []
    nutrition: dict[str, str] = {}
    rating: float | None = None


class RecipeWriteResult(RecipeDetail):
    """The recipe as saved, with the foods and units the call created."""

    created_foods: list[str] = Field([], description="Foods this call created, from new_foods.")
    created_units: list[str] = Field([], description="Units this call created, from new_units.")
    warnings: list[str] = Field([], description="Things the change may have left wrong. Tell the user about them.")
    changes: list[str] = Field(
        [],
        description="update_recipe only: everything that differs from the version you read, one line each, as the "
        "recipe page shows it, before → after. Check each line is what you meant, and tell the user what changed.",
    )


class DeleteResult(ToolModel):
    deleted: bool = True
    id: str
    name: str | None = None


# ======================================================================================================================
# Organizers, foods and units


class OrganizerResult(ItemSummary):
    """A tag, category or tool."""

    recipe_count: int


class CookbookResult(ItemSummary):
    description: str | None = None
    household: str | None = Field(None, description="The household that owns the cookbook.")


class FoodResult(ToolModel):
    id: UUID
    name: str
    plural_name: str | None = None
    aliases: list[str] = []
    label: str | None = None
    url: str = Field(description="The group's recipes that use this food, in the Spork UI.")


class UnitResult(ToolModel):
    id: UUID
    name: str
    plural_name: str | None = None
    abbreviation: str | None = None
    aliases: list[str] = []


class LabelResult(ToolModel):
    """A shopping list label, such as 'Produce', that foods are filed under."""

    id: UUID
    name: str


class NameMatches[T](ToolModel):
    """The closest matches to one searched name, best first."""

    query: str
    exact: bool = Field(
        description="True when the first item is this name exactly, so recipes and lists can use the name as given."
    )
    total: int = Field(description="How many matches there are, including any past the limit.")
    items: list[T]


class NameSearchResult[T](ToolModel):
    """The matches for each searched name, in the order the names were given."""

    results: list[NameMatches[T]]


# ======================================================================================================================
# Meal plans


class MealPlanEntryResult(ToolModel):
    id: int
    date: datetime.date
    end_date: datetime.date | None = Field(None, description="Set when the entry is planned for a whole week.")
    entry_type: str
    title: str | None = None
    text: str | None = None
    recipe: RecipeRef | None = None
    recipe_scale: float | None = None


class MealPlanResult(ToolModel):
    start_date: datetime.date
    end_date: datetime.date
    url: str = Field(description="The meal planner in the Spork UI.")
    entries: list[MealPlanEntryResult]


# ======================================================================================================================
# Shopping lists


class ShoppingListSummaryResult(ToolModel):
    id: UUID
    name: str
    url: str = Field(description="The list's page in the Spork UI.")


class ShoppingListItemResult(ToolModel):
    id: UUID
    checked: bool
    quantity: float | None = None
    unit: str | None = None
    food: str | None = None
    note: str | None = None
    label: str | None = None
    display: str | None = Field(None, description="The item as the list shows it.")


class ShoppingListRecipeResult(RecipeRef):
    quantity: float = Field(description="How many times the recipe was added.")


class ShoppingListResult(ShoppingListSummaryResult):
    items: list[ShoppingListItemResult]
    recipes: list[ShoppingListRecipeResult] = []
