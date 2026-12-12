"""
Checks on a recipe just imported from a web page, returned as warnings so the model finishes the import.

The scraper leaves every ingredient as free text: no food or unit linked, the whole line in the note. A recipe like
that won't merge on shopping lists or match food searches, so the import result says so and names the next step.
It also flags steps the scraper may have broken. The page's author didn't write those, so fixing them is part of
the import, unlike rewording what the author did write.
"""

from collections.abc import Sequence

from spork.schema.recipe.recipe_ingredient import RecipeIngredient
from spork.schema.recipe.recipe_step import RecipeStep

from .recipe_edits import INGREDIENT_PREFIX, STEP_PREFIX, item_ids

MAX_HEADING_LENGTH = 60
"""The longest step text read as a section heading when it ends in a colon."""


def heading_only(ingredient: RecipeIngredient) -> bool:
    """An entry that carries a section title alone: no food, unit, note, quantity or linked recipe."""
    return not (
        ingredient.food
        or ingredient.unit
        or (ingredient.note or "").strip()
        or ingredient.quantity
        or ingredient.referenced_recipe
    )


def _ids(ids: Sequence[str]) -> str:
    return ", ".join(ids)


def unlinked_ingredients_warning(ingredients: Sequence[RecipeIngredient]) -> str | None:
    """A warning naming the ingredients that link to no food, or None when every one does."""
    ids = item_ids(INGREDIENT_PREFIX, len(ingredients))
    entries = [ingredient for ingredient in ingredients if not heading_only(ingredient)]
    unlinked = [
        id
        for id, ingredient in zip(ids, ingredients, strict=True)
        if not heading_only(ingredient) and ingredient.food is None and ingredient.referenced_recipe is None
    ]
    if not unlinked:
        return None
    count = f"{len(unlinked)} of {len(entries)} ingredients"
    verb = "isn't" if len(unlinked) == 1 else "aren't"
    return (
        f"{count} {verb} linked to foods ({_ids(unlinked)}), so they won't "
        "merge on shopping lists or match food searches. Linking them is part of this import: give each a "
        "quantity, unit and food with update_recipe, using foods and units search_foods and search_units find. "
        "Ask the user before listing any food or unit in new_foods or new_units, and before splitting one line "
        "into two."
    )


def step_warnings(steps: Sequence[RecipeStep]) -> list[str]:
    """Warnings for steps the scraper may have broken: empty, repeated, or a section heading saved as a step."""
    ids = item_ids(STEP_PREFIX, len(steps))
    empty: list[str] = []
    repeated: list[str] = []
    headings: list[str] = []
    seen: dict[str, str] = {}

    for id, step in zip(ids, steps, strict=True):
        text = " ".join((step.text or "").split())
        if not text:
            empty.append(id)
            continue
        key = text.casefold()
        if key in seen:
            repeated.append(f"{id} repeats {seen[key]}")
        else:
            seen[key] = id
        if text.endswith(":") and len(text) <= MAX_HEADING_LENGTH:
            headings.append(id)

    warnings = []
    if empty:
        warnings.append(f"Steps {_ids(empty)} have no text.")
    if repeated:
        warnings.append(f"Some steps repeat an earlier one: {_ids(repeated)}.")
    if headings:
        warnings.append(f"Steps {_ids(headings)} look like section headings saved as steps.")
    if warnings:
        warnings.append(
            "The import may have broken these steps. Fixing them is part of the import: propose a fix and ask the "
            "user first. Don't reword the text the recipe's author wrote."
        )
    return warnings


def import_warnings(ingredients: Sequence[RecipeIngredient], steps: Sequence[RecipeStep]) -> list[str]:
    """Everything an import may have left for the model to finish, ingredients first."""
    warning = unlinked_ingredients_warning(ingredients)
    return ([warning] if warning else []) + step_warnings(steps)
