"""
Links a scraped recipe's ingredients to the group's foods and units before the import saves it.

The scraper leaves each ingredient as one line of text in its note. Spork's NLP parser splits each line into
quantity, unit, food and note, and a line is linked only when the food it read matches one of the group's foods
exactly, and the unit it read (if any) matches a unit exactly: by name, plural, alias or abbreviation after
normalizing, the rule every MCP write follows (see `ingredients.py`). The parser's own fuzzy matching isn't used,
since it would link 'pears' to 'peas'. A linked line keeps its text as the ingredient's original text.

A line that doesn't link stays as it was, and the import warning shows what the parser read in it and the closest
foods, so the model can finish it without searching for every name. Lines with alternatives ("butter or oil") and
section headings are left alone.

Meal-kit pages count items with the placeholder unit 'unit' ("2 unit Scallions"). It isn't a unit, so it's dropped.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from anyio import from_thread

from spork.schema.recipe.recipe_ingredient import (
    IngredientFoodOut,
    IngredientUnitOut,
    ParsedIngredient,
    RecipeIngredient,
)
from spork.services.parser_services._base import DataMatcher
from spork.services.parser_services.ingredient_parser import NLPParser

from .context import ToolContext
from .import_checks import heading_note
from .ingredients import normalize, suggest
from .recipe_edits import INGREDIENT_PREFIX

PLACEHOLDER_UNITS = {"unit", "units"}
"""Units meal-kit pages write for a count, which aren't units of measure."""


class _NameOnlyParser(NLPParser):
    """Spork's NLP parser without its fuzzy matching: it returns the names it read, for exact matching here."""

    def find_ingredient_match(self, ingredient: ParsedIngredient) -> ParsedIngredient:
        return ingredient


@dataclass(frozen=True)
class Reading:
    """What the parser read in a line that didn't link, and the closest existing names to what didn't match."""

    line: str
    quantity: float | None
    unit: str | None
    food: str | None
    note: str | None
    food_matched: bool
    unit_matched: bool
    alternatives: bool
    """Whether the line offers alternatives ("butter or oil"), which the user should choose between."""
    closest_foods: list[str]
    closest_units: list[str]

    def describe(self, id: str) -> str:
        parts = []
        if self.quantity:
            parts.append(f"quantity {self.quantity:g}")
        if self.unit:
            parts.append(f'unit "{self.unit}"' + ("" if self.unit_matched else " (no such unit)"))
        if self.food:
            parts.append(f'food "{self.food}"' + ("" if self.food_matched else " (no such food)"))
        else:
            parts.append("no food")
        if self.note:
            parts.append(f'note "{self.note}"')
        if self.alternatives:
            parts.append("with alternatives")
        text = f'{id} "{self.line}" reads as {", ".join(parts)}'
        closest = []
        if self.closest_foods:
            closest.append("closest foods " + ", ".join(f'"{name}"' for name in self.closest_foods))
        if self.closest_units:
            closest.append("closest units " + ", ".join(f'"{name}"' for name in self.closest_units))
        return f"{text}; {'; '.join(closest)}" if closest else text


@dataclass(frozen=True)
class _Match:
    food: IngredientFoodOut | None
    unit: IngredientUnitOut | None
    unit_name: str
    """The unit the line names, placeholder dropped: set while `unit` is None means it named a unit Spork lacks."""

    @property
    def linked(self) -> bool:
        return self.food is not None and (self.unit is not None or not self.unit_name)


def _match(matcher: DataMatcher, parsed: ParsedIngredient) -> _Match:
    ingredient = parsed.ingredient
    food_name = ingredient.food.name.strip() if ingredient.food and ingredient.food.name else ""
    unit_name = ingredient.unit.name.strip() if ingredient.unit and ingredient.unit.name else ""
    if normalize(unit_name) in PLACEHOLDER_UNITS:
        unit_name = ""

    food = matcher.foods_by_alias.get(normalize(food_name)) if food_name else None
    unit = matcher.units_by_alias.get(normalize(unit_name)) if unit_name else None
    if unit_name and unit is None and food_name:
        # The parser can split a food's first word off as a unit ("white" + "wine"): the whole name may be a food
        if (whole := matcher.foods_by_alias.get(normalize(f"{unit_name} {food_name}"))) is not None:
            return _Match(whole, None, "")
    return _Match(food, unit, unit_name)


def _candidate(ingredient: RecipeIngredient) -> bool:
    """A scraped line: nothing but text in the note, and not a section heading."""
    return bool(
        (ingredient.note or "").strip()
        and not (ingredient.food or ingredient.unit or ingredient.quantity or ingredient.referenced_recipe)
        and not heading_note(ingredient)
    )


def link_ingredients(
    ctx: ToolContext, ingredients: Sequence[RecipeIngredient]
) -> tuple[list[RecipeIngredient], dict[str, Reading]]:
    """
    The ingredients with each line that matches exactly linked to its food and unit, and a reading of each line that
    didn't, by the id it will have once saved. Runs the parser on the event loop, so call it from a worker thread.
    """
    result = list(ingredients)
    positions = [position for position, ingredient in enumerate(result) if _candidate(ingredient)]
    if not positions:
        return result, {}

    parser = _NameOnlyParser(ctx.user.group_id, ctx.session, ctx.translator)
    lines = [" ".join((result[position].note or "").split()) for position in positions]
    parsed_lines = from_thread.run(parser.parse, lines)
    matcher = parser.data_matcher

    readings: dict[str, Reading] = {}
    for position, line, parsed in zip(positions, lines, parsed_lines, strict=True):
        match = _match(matcher, parsed)
        old = result[position]
        if match.linked and not parsed.ingredient.substitutions:
            result[position] = RecipeIngredient(
                title=old.title,
                reference_id=old.reference_id,
                original_text=old.original_text or line,
                quantity=parsed.ingredient.quantity or 0,
                unit=match.unit,
                food=match.food,
                note=(parsed.ingredient.note or "").strip(),
            )
            continue

        food_name = parsed.ingredient.food.name if parsed.ingredient.food else None
        unit_missing = bool(match.unit_name) and match.unit is None
        readings[f"{INGREDIENT_PREFIX}{position + 1}"] = Reading(
            line=line,
            quantity=parsed.ingredient.quantity or None,
            unit=match.unit.name if match.unit else match.unit_name or None,
            food=match.food.name if match.food else food_name,
            note=(parsed.ingredient.note or "").strip() or None,
            food_matched=match.food is not None,
            unit_matched=not unit_missing,
            alternatives=bool(parsed.ingredient.substitutions),
            closest_foods=suggest(food_name, matcher.foods_by_alias) if food_name and match.food is None else [],
            closest_units=suggest(match.unit_name, matcher.units_by_alias) if unit_missing else [],
        )
    return result, readings
