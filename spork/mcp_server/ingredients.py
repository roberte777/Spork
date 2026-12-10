"""
Food and unit names in MCP writes, matched against the group's foods and units.

A name links to an existing food or unit the way the ingredient parser links them (`DataMatcher`): by name, plural,
alias or (for units) abbreviation, ignoring case, then by fuzzy matching. Nothing else is linked or created on the
model's behalf:

- A name that matches nothing fails the whole call, which gets back the closest existing names to choose from.
- A food or unit is created only when the call lists its name in `new_foods` or `new_units`, and only if nothing
  existing matches it, so a model can't add "chicken breasts" next to "chicken breast".
- Every name is resolved before anything is written. Creation happens afterwards, in `ResolvedNames.create_new`,
  and `discard_new` takes the new rows back out if the write they were for then fails.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel
from rapidfuzz import fuzz, process

from spork.db.models._model_base import SqlAlchemyBase
from spork.repos.repository_factory import AllRepositories
from spork.schema.recipe.recipe_ingredient import (
    IngredientFoodOut,
    IngredientFoodSave,
    IngredientUnitOut,
    IngredientUnitSave,
)
from spork.services.parser_services._base import DataMatcher

SUGGESTION_CUTOFF = 60
"""The lowest `fuzz.ratio` score at which an existing name is offered as a suggestion."""

MAX_SUGGESTIONS = 5


def normalize(name: str) -> str:
    """The form names are compared in: what `DataMatcher` keys its lookups by."""
    return SqlAlchemyBase.normalize(name)


def suggest[T: IngredientFoodOut | IngredientUnitOut](name: str, by_alias: dict[str, T]) -> list[str]:
    """Up to five distinct existing foods or units whose names are closest to `name`, best first."""
    results = process.extract(
        normalize(name), by_alias.keys(), scorer=fuzz.ratio, score_cutoff=SUGGESTION_CUTOFF, limit=None
    )
    names: list[str] = []
    seen = set()
    for key, _, _ in results:
        item = by_alias[key]
        if item.id in seen:
            continue
        seen.add(item.id)
        names.append(item.name)
        if len(names) == MAX_SUGGESTIONS:
            break
    return names


def _quoted(names: Iterable[str]) -> str:
    return ", ".join(f"'{name}'" for name in names)


@dataclass
class ResolvedNames:
    """Every food and unit name of a call, linked to an existing row or waiting to be created."""

    repos: AllRepositories
    foods: dict[str, IngredientFoodOut] = field(default_factory=dict)
    units: dict[str, IngredientUnitOut] = field(default_factory=dict)
    new_foods: dict[str, str] = field(default_factory=dict)
    """Foods to create, by normalized name."""
    new_units: dict[str, str] = field(default_factory=dict)
    """Units to create, by normalized name."""
    created_foods: list[IngredientFoodOut] = field(default_factory=list)
    created_units: list[IngredientUnitOut] = field(default_factory=list)

    def food(self, name: str | None) -> IngredientFoodOut | None:
        return self.foods[normalize(name)] if name and name.strip() else None

    def unit(self, name: str | None) -> IngredientUnitOut | None:
        return self.units[normalize(name)] if name and name.strip() else None

    def create_new(self) -> None:
        """Creates the foods and units the call listed. Call it once nothing else can fail before the write."""
        group_id = self.repos.group_id
        for key, name in self.new_foods.items():
            food = self.repos.ingredient_foods.create(IngredientFoodSave(name=name, group_id=group_id))
            self.created_foods.append(food)
            self.foods[key] = food
        for key, name in self.new_units.items():
            unit = self.repos.ingredient_units.create(IngredientUnitSave(name=name, group_id=group_id))
            self.created_units.append(unit)
            self.units[key] = unit

    def discard_new(self) -> None:
        """Deletes what `create_new` created, after the write it was for failed."""
        self.repos.session.rollback()
        if self.created_foods:
            self.repos.ingredient_foods.delete_many([food.id for food in self.created_foods])
        if self.created_units:
            self.repos.ingredient_units.delete_many([unit.id for unit in self.created_units])
        self.created_foods.clear()
        self.created_units.clear()


class NameResolver:
    """
    Resolves the food and unit names of one call. With `allow_creation` off (shopping list items), `new_foods` and
    `new_units` aren't accepted and an unmatched name can only be fixed by choosing an existing one.
    """

    def __init__(self, repos: AllRepositories, allow_creation: bool = True) -> None:
        self.repos = repos
        self.allow_creation = allow_creation
        self.matcher = DataMatcher(repos)

    def resolve(
        self,
        foods: Iterable[str | None],
        units: Iterable[str | None],
        new_foods: Iterable[str] = (),
        new_units: Iterable[str] = (),
    ) -> ResolvedNames:
        """
        Links every name, or raises a `ToolError` listing each name that can't be linked or created, with the
        closest existing names. Nothing is written either way.
        """
        resolved = ResolvedNames(self.repos)
        problems: list[str] = []

        food_names = _distinct(foods)
        unit_names = _distinct(units)
        resolved.new_foods = self._check_new("food", "new_foods", new_foods, food_names, problems)
        resolved.new_units = self._check_new("unit", "new_units", new_units, unit_names, problems)

        for key, name in food_names.items():
            if key in resolved.new_foods:
                continue
            if (food := self.matcher.find_food_match(name)) is not None:
                resolved.foods[key] = food
            else:
                problems.append(self._unmatched("food", "new_foods", name, self.matcher.foods_by_alias))

        for key, name in unit_names.items():
            if key in resolved.new_units:
                continue
            if (unit := self.matcher.find_unit_match(name)) is not None:
                resolved.units[key] = unit
            else:
                problems.append(self._unmatched("unit", "new_units", name, self.matcher.units_by_alias))

        if problems:
            raise ToolError("Nothing was saved. Fix these names and call again:\n" + "\n".join(problems))
        return resolved

    def _check_new(
        self, kind: str, param: str, listed: Iterable[str], used: dict[str, str], problems: list[str]
    ) -> dict[str, str]:
        """The listed names that may be created: used by the call, and matching nothing that exists."""
        to_create: dict[str, str] = {}
        for name in _distinct(listed).values():
            if not self.allow_creation:
                problems.append(f"- This tool can't create {kind}s, so '{name}' can't be listed in {param}.")
                continue

            existing: BaseModel | None = (
                self.matcher.find_food_match(name) if kind == "food" else self.matcher.find_unit_match(name)
            )
            if existing is not None:
                existing_name = getattr(existing, "name", "")
                if normalize(existing_name) == normalize(name):
                    problems.append(f"- {param} lists '{name}', but that {kind} exists already: take it out.")
                else:
                    problems.append(
                        f"- {param} lists '{name}', but it matches the existing {kind} '{existing_name}'. "
                        f"Use '{existing_name}' and take '{name}' out of {param}."
                    )
            elif normalize(name) not in used:
                problems.append(f"- {param} lists '{name}', but no entry names that {kind}.")
            else:
                to_create[normalize(name)] = name
        return to_create

    def _unmatched[T: IngredientFoodOut | IngredientUnitOut](
        self, kind: str, param: str, name: str, by_alias: dict[str, T]
    ) -> str:
        suggestions = suggest(name, by_alias)
        message = f"- The {kind} '{name}' matches no {kind} in Spork."
        if suggestions:
            message += f" Closest {kind}s: {_quoted(suggestions)}."
        if self.allow_creation:
            return f"{message} Use one of those names, or list '{name}' in {param} to create it."
        if kind == "food":
            return f"{message} Use one of those names, or leave out the food and put '{name}' in the note."
        return f"{message} Use one of those names, or leave out the unit."


def _distinct(names: Iterable[str | None]) -> dict[str, str]:
    """The non-blank names, stripped, keyed by their normalized form. The first spelling of a name wins."""
    distinct: dict[str, str] = {}
    for name in names:
        if name and name.strip():
            distinct.setdefault(normalize(name), name.strip())
    return distinct
