from typing import Any
from uuid import uuid4

from spork.mcp_server.change_report import describe_changes
from spork.mcp_server.schemas import (
    IngredientChanges,
    IngredientResult,
    InstructionChanges,
    InstructionResult,
    RecipeDetail,
)


def detail(**fields: Any) -> RecipeDetail:
    return RecipeDetail(id=uuid4(), name="Bowls", slug="bowls", url="http://spork/bowls", version="v", **fields)


def ingredients(*lines: str | tuple[str, str]) -> list[IngredientResult]:
    """Ingredients by display, each optionally (section, display)."""
    results = []
    for position, line in enumerate(lines, start=1):
        section, display = line if isinstance(line, tuple) else (None, line)
        results.append(IngredientResult(id=f"i{position}", section=section, display=display))
    return results


def test_nothing_changed_describes_nothing():
    recipe = detail(servings=2, ingredients=ingredients("1 lemon"))

    assert describe_changes(recipe, recipe) == []


def test_scalar_fields_nutrition_and_organizers():
    before = detail(servings=2, prep_minutes=10, nutrition={"calories": "500"}, tags=["Dinner", "Quick"])
    after = detail(
        servings=4, prep_minutes=None, nutrition={"calories": "500", "protein": "30"}, tags=["dinner", "Easy"]
    )

    assert describe_changes(before, after) == [
        "servings: 2 → 4",
        "prep_minutes: 10 → none",
        'nutrition protein: none → "30"',
        'tags: added "Easy"; removed "Quick"',
    ]


def test_ingredients_as_the_page_shows_them():
    before = detail(ingredients=ingredients("1 Shawarma Spice Blend", "3 Chicken Stock Concentrates", "1 lemon"))
    after = detail(
        ingredients=ingredients("1 tablespoon shawarma seasoning", "1 tablespoon chicken bouillon", "1 lemon")
    )
    changes = IngredientChanges.model_validate(
        {"update": [{"id": "i1", "food": "shawarma seasoning"}, {"id": "i2", "food": "chicken bouillon"}]}
    )

    assert describe_changes(before, after, ingredients=changes) == [
        'ingredient i1: "1 Shawarma Spice Blend" → "1 tablespoon shawarma seasoning"',
        'ingredient i2: "3 Chicken Stock Concentrates" → "1 tablespoon chicken bouillon"',
    ]


def test_added_and_removed_entries_name_their_ids_and_shifted_entries_are_quiet():
    before = detail(ingredients=ingredients("1 tablespoon butter", "1 lemon", "salt"))
    after = detail(ingredients=ingredients("2 tablespoons butter softened", "1 tablespoon butter", "salt"))
    changes = IngredientChanges.model_validate(
        {"add": [{"after": "start", "quantity": 2, "food": "butter"}], "remove": ["i2"]}
    )

    assert describe_changes(before, after, ingredients=changes) == [
        'ingredient i1 added: "2 tablespoons butter softened"',
        'ingredient i2 removed: "1 lemon"',
    ]


def test_a_heading_the_call_did_not_name_is_reported():
    # Removing the entry that starts 'Sauce' moved the heading to the next entry
    before = detail(ingredients=ingredients(("Sauce", "1 cup cream"), "1 clove garlic"))
    after = detail(ingredients=ingredients(("Sauce", "1 clove garlic")))
    changes = IngredientChanges.model_validate({"remove": ["i1"]})

    assert describe_changes(before, after, ingredients=changes) == [
        'ingredient i2, now i1: "1 clove garlic" → "[Sauce] 1 clove garlic"',
        'ingredient i1 removed: "[Sauce] 1 cup cream"',
    ]


def test_reorder_names_only_the_entries_that_moved():
    before = detail(ingredients=ingredients("a", "b", "c", "d"))
    after = detail(ingredients=ingredients("b", "c", "d", "a"))
    changes = IngredientChanges.model_validate({"order": ["i2", "i3", "i4", "i1"]})

    assert describe_changes(before, after, ingredients=changes) == ['ingredient i1 moved, now i4: "a"']


def test_steps_by_field():
    before = detail(instructions=[InstructionResult(id="s1", text="Cook the rice.", timer_seconds=600)])
    after = detail(
        instructions=[InstructionResult(id="s1", summary="Cook rice", text="Cook the rice.", timer_seconds=600)]
    )
    changes = InstructionChanges.model_validate({"update": [{"id": "s1", "summary": "Cook rice"}]})

    assert describe_changes(before, after, instructions=changes) == ['step s1: summary none → "Cook rice"']


def test_long_text_is_cut_short():
    before = detail(instructions=[InstructionResult(id="s1", text="Stir. " * 30)])
    after = detail(instructions=[InstructionResult(id="s1", text="Whisk. " * 30)])
    changes = InstructionChanges.model_validate({"update": [{"id": "s1", "text": "Whisk. " * 30}]})

    [line] = describe_changes(before, after, instructions=changes)

    assert line.startswith('step s1: text "Stir. Stir.')
    assert '…" → "Whisk.' in line
    assert len(line) < 200
