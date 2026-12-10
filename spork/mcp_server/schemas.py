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


class IngredientInput(InputModel):
    """
    One entry of a recipe's ingredient list: either a section heading (`title` alone), which starts a section that
    the ingredients after it belong to, or an ingredient (`quantity`, `unit`, `food`, `note`, `recipe`, at least one
    of them). This is the shape get_recipe returns, so its list can be sent back as it is.
    """

    title: str | None = Field(None, description="A section heading, such as 'Sauce'. Send it alone.")
    quantity: float | None = Field(None, ge=0, description="How much, as a number: 0.5, not '1/2'.")
    unit: str | None = Field(
        None, description="A unit of measure Spork knows, by name or abbreviation, such as 'cup' or 'tbsp'."
    )
    food: str | None = Field(None, description="A food Spork knows, such as 'garlic'. Call search_foods to check.")
    note: str | None = Field(None, description="Anything else, such as 'finely chopped' or 'salt to taste'.")
    recipe: str | RecipeLinkInput | None = Field(
        None,
        description="Another recipe this ingredient calls for, such as a sauce made separately: its slug or id, or "
        "the object get_recipe returns. Leave it out to keep the link the ingredient has; send null to remove it.",
    )
    display: str | None = Field(None, description="Ignored: get_recipe returns it, and Spork recomputes it.")

    @model_validator(mode="after")
    def _heading_or_ingredient(self) -> Self:
        values = (self.quantity, self.unit, self.food, self.note, self.recipe)
        has_ingredient = not all(_blank(value) for value in values)
        if _blank(self.title) and not has_ingredient:
            raise ValueError(
                "an ingredient needs at least one of quantity, unit, food, note or recipe, or a section title"
            )
        if not _blank(self.title) and has_ingredient:
            raise ValueError(
                "a section title is an entry of its own: send {title} first, then the section's ingredients"
            )
        return self

    @property
    def is_heading(self) -> bool:
        return not _blank(self.title)

    @property
    def recipe_key(self) -> str | None:
        """The linked recipe's id or slug, when the entry names one."""
        if isinstance(self.recipe, RecipeLinkInput):
            return self.recipe.key
        return self.recipe.strip() if self.recipe and self.recipe.strip() else None


class InstructionInput(InputModel):
    """
    One entry of a recipe's instructions: either a section heading (`title` alone), which starts a section that the
    steps after it belong to, or a step (`text`, `summary` or both). This is the shape get_recipe returns.
    """

    title: str | None = Field(None, description="A section heading, such as 'Make the sauce'. Send it alone.")
    summary: str | None = Field(None, description="A short title for the step.")
    text: str | None = Field(None, description="What to do in this step.")

    @model_validator(mode="after")
    def _heading_or_step(self) -> Self:
        if _blank(self.title) and _blank(self.text) and _blank(self.summary):
            raise ValueError("a step needs text or a summary, or send a section title alone")
        if not _blank(self.title) and not (_blank(self.text) and _blank(self.summary)):
            raise ValueError("a section title is an entry of its own: send {title} first, then the section's steps")
        return self

    @property
    def is_heading(self) -> bool:
        return not _blank(self.title)


class NoteInput(InputModel):
    title: str = Field(description="The note's heading, such as 'Storage'.")
    text: str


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
    """
    One entry of a recipe's ingredient list: a section heading (`title` alone), or an ingredient. The headings
    come before the ingredients of their section.
    """

    title: str | None = Field(None, description="A section heading. Section entries have no other field.")
    quantity: float | None = None
    unit: str | None = None
    food: str | None = None
    note: str | None = None
    recipe: RecipeRef | None = Field(
        None, description="Another recipe this ingredient calls for, such as a sauce made separately."
    )
    display: str | None = Field(None, description="The ingredient as the recipe page shows it.")


class InstructionResult(ToolModel):
    """One entry of a recipe's instructions: a section heading (`title` alone), or a step."""

    title: str | None = Field(None, description="A section heading. Section entries have no other field.")
    summary: str | None = None
    text: str | None = None


class NoteResult(ToolModel):
    title: str
    text: str


class RecipeDetail(ItemSummary):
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
