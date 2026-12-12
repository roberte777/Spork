"""
Checks on a recipe just imported from a web page, returned as warnings so the model finishes the import.

The scraper leaves every ingredient as free text: no food or unit linked, the whole line in the note. A recipe like
that won't merge on shopping lists or match food searches, so the import result says so and names the next step.
It also flags steps the scraper may have broken. The page's author didn't write those, so fixing them is part of
the import, unlike rewording what the author did write.
"""

from collections.abc import Mapping, Sequence

from spork.schema.recipe.recipe_ingredient import RecipeIngredient
from spork.schema.recipe.recipe_step import RecipeStep

from .recipe_edits import INGREDIENT_PREFIX, STEP_PREFIX, item_ids

MAX_HEADING_LENGTH = 60
"""The longest step or ingredient text read as a section heading when it ends in a colon."""


def heading_only(ingredient: RecipeIngredient) -> bool:
    """An entry that carries a section title alone: no food, unit, note, quantity or linked recipe."""
    return not (
        ingredient.food
        or ingredient.unit
        or (ingredient.note or "").strip()
        or ingredient.quantity
        or ingredient.referenced_recipe
    )


def _collapse(text: str | None) -> str:
    return " ".join((text or "").split())


def _reads_as_heading(text: str) -> bool:
    """Whether collapsed text reads as a section heading: short and ending in a colon."""
    return text.endswith(":") and len(text) <= MAX_HEADING_LENGTH


def heading_note(ingredient: RecipeIngredient) -> bool:
    """An entry whose note alone reads as a section heading, as scrapers save a heading in the ingredient list."""
    return not (
        ingredient.food or ingredient.unit or ingredient.quantity or ingredient.referenced_recipe
    ) and _reads_as_heading(_collapse(ingredient.note))


def _ids(ids: Sequence[str]) -> str:
    return ", ".join(ids)


def _named(ids: Sequence[str], singular: str, plural: str) -> str:
    """The noun for `ids`, singular or plural by count, followed by the ids."""
    return f"{singular if len(ids) == 1 else plural} {_ids(ids)}"


def unlinked_ingredients_warning(
    ingredients: Sequence[RecipeIngredient], readings: Mapping[str, str] | None = None
) -> str | None:
    """
    A warning naming the ingredients that link to no food, or None when every one does. `readings` describes, by id,
    what the parser read in a line the import couldn't link.
    """
    ids = item_ids(INGREDIENT_PREFIX, len(ingredients))
    entries = [
        (id, ingredient)
        for id, ingredient in zip(ids, ingredients, strict=True)
        if not heading_only(ingredient) and not heading_note(ingredient)
    ]
    unlinked = [id for id, ingredient in entries if ingredient.food is None and ingredient.referenced_recipe is None]
    if not unlinked:
        return None
    noun = "ingredient" if len(entries) == 1 else "ingredients"
    one = len(unlinked) == 1
    verb, subject, pronoun, each = ("isn't", "it", "it", "it") if one else ("aren't", "they", "them", "each")
    return (
        f"{len(unlinked)} of {len(entries)} {noun} {verb} linked to foods ({_ids(unlinked)}), so {subject} won't "
        f"merge on shopping lists or match food searches. Linking {pronoun} is part of this import: give {each} a "
        "food with update_recipe, using foods search_foods finds, "
        "and set a quantity and unit only where the line states them, using units search_units finds. Ask the user "
        "before listing any food or unit in new_foods or new_units, and before splitting one line into two."
    ) + _readings(unlinked, readings or {})


def _readings(ids: Sequence[str], readings: Mapping[str, str]) -> str:
    """What the parser read in each unlinked line, for the model to start from."""
    known = [readings[id] for id in ids if id in readings]
    if not known:
        return ""
    return " What Spork's parser read in each, a starting point to check against the line: " + "; ".join(known) + "."


def _heading_targets(ingredients: Sequence[RecipeIngredient]) -> list[tuple[list[str], str | None]]:
    """
    The heading-note entries in runs, each with the id of the first ingredient after it that isn't a heading note:
    the entry its text belongs on as `section`. A run at the end of the list has None, since nothing follows it.
    """
    ids = item_ids(INGREDIENT_PREFIX, len(ingredients))
    runs: list[tuple[list[str], str | None]] = []
    run: list[str] = []
    for id, ingredient in zip(ids, ingredients, strict=True):
        if heading_note(ingredient):
            run.append(id)
        elif run:
            runs.append((run, id))
            run = []
    if run:
        runs.append((run, None))
    return runs


def ingredient_heading_warning(ingredients: Sequence[RecipeIngredient]) -> str | None:
    """A warning naming the ingredients that look like section headings saved as ingredients, or None."""
    runs = _heading_targets(ingredients)
    if not runs:
        return None
    headings = [id for run, _ in runs for id in run]
    moves = [(run, target) for run, target in runs if target is not None]
    trailing = [id for run, target in runs if target is None for id in run]

    if len(headings) == 1:
        found = f"Ingredient {headings[0]} looks like a section heading saved as an ingredient."
        if moves:
            fix = (
                f"set its text, without the trailing colon, as `section` on ingredient {moves[0][1]} "
                f"and remove {headings[0]}"
            )
        else:
            fix = "remove it, since no ingredient follows it"
        return f"{found} To fix, ask the user first, then with update_recipe {fix}."

    found = f"{_named(headings, 'Ingredient', 'Ingredients')} look like section headings saved as ingredients."
    # A lone heading moves onto the ingredient after it. Several headings in a row get their own instruction instead,
    # since that ingredient takes only one section.
    singles = [(run[0], target) for run, target in moves if len(run) == 1]
    fixes = []
    if singles:
        arrows = "; ".join(f"{id} → {target}" for id, target in singles)
        whose = "the heading's" if len(singles) == 1 else "each heading's"
        fixes.append(
            f"set {whose} text, without the trailing colon, as `section` on the ingredient it heads and "
            f"remove the heading entry ({arrows})"
        )
    for run, target in moves:
        if len(run) > 1:
            fixes.append(
                f"use the text of {run[-1]}, the last heading before ingredient {target}, without the trailing colon, "
                f"as the `section` of {target} unless the user picks another of {_ids(run)}, and remove {_ids(run)}"
            )
    if trailing:
        fixes.append(f"remove {_ids(trailing)}, since no ingredient follows {'it' if len(trailing) == 1 else 'them'}")
    return f"{found} To fix, ask the user first, then with update_recipe {'; '.join(fixes)}."


def step_warnings(steps: Sequence[RecipeStep]) -> list[str]:
    """Warnings for steps the scraper may have broken: empty, repeated, or a section heading saved as a step."""
    ids = item_ids(STEP_PREFIX, len(steps))
    empty: list[str] = []
    repeated: list[str] = []
    headings: list[str] = []
    seen: dict[str, str] = {}

    for id, step in zip(ids, steps, strict=True):
        text = _collapse(step.text)
        if not text:
            empty.append(id)
            continue
        key = text.casefold()
        if key in seen:
            repeated.append(f"{id} repeats {seen[key]}")
        else:
            seen[key] = id
        if _reads_as_heading(text):
            headings.append(id)

    warnings = []
    if empty:
        verb = "has" if len(empty) == 1 else "have"
        warnings.append(f"{_named(empty, 'Step', 'Steps')} {verb} no text.")
    if repeated:
        warnings.append(f"Some steps repeat an earlier one: {_ids(repeated)}.")
    if headings:
        looks = (
            "looks like a section heading saved as a step"
            if len(headings) == 1
            else "look like section headings saved as steps"
        )
        warnings.append(f"{_named(headings, 'Step', 'Steps')} {looks}.")
    if warnings:
        warnings.append(
            "The import may have broken these steps. Fixing them is part of the import: propose a fix and ask the "
            "user first. Don't reword the text the recipe's author wrote."
        )
    return warnings


def import_warnings(
    ingredients: Sequence[RecipeIngredient],
    steps: Sequence[RecipeStep],
    readings: Mapping[str, str] | None = None,
) -> list[str]:
    """Everything an import may have left for the model to finish, ingredients first."""
    ingredient_warnings = [unlinked_ingredients_warning(ingredients, readings), ingredient_heading_warning(ingredients)]
    return [warning for warning in ingredient_warnings if warning] + step_warnings(steps)
