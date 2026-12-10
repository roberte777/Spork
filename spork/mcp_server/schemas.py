"""
Input and output models for the MCP tools. They describe tool I/O, not REST bodies, so they live outside
`spork/schema/`, where `just generate` would export them to TypeScript.
"""

import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, Field, SerializerFunctionWrapHandler, model_serializer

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
