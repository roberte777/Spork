from uuid import uuid4

from spork.mcp_server.import_checks import (
    import_warnings,
    ingredient_heading_warning,
    step_warnings,
    unlinked_ingredients_warning,
)
from spork.schema.recipe.recipe import RecipeDraft
from spork.schema.recipe.recipe_ingredient import IngredientFoodOut, RecipeIngredient
from spork.schema.recipe.recipe_step import RecipeStep


def food(name: str) -> IngredientFoodOut:
    return IngredientFoodOut(id=uuid4(), name=name)


def free_text(note: str) -> RecipeIngredient:
    return RecipeIngredient(note=note)


def steps(*texts: str) -> list[RecipeStep]:
    return [RecipeStep(text=text) for text in texts]


def test_every_ingredient_linked_has_no_warning():
    assert unlinked_ingredients_warning([RecipeIngredient(quantity=2, food=food("egg"))]) is None


def test_unlinked_ingredients_are_counted_and_named():
    ingredients = [
        free_text("2 cups flour"),
        RecipeIngredient(quantity=1, food=food("egg")),
        free_text("1 tsp salt"),
    ]

    warning = unlinked_ingredients_warning(ingredients)

    assert warning is not None
    assert warning.startswith("2 of 3 ingredients aren't linked to foods (i1, i3), so they won't")
    assert "give each a food with update_recipe" in warning
    assert "set a quantity and unit only where the line states them" in warning
    assert "Ask the user before listing any food or unit in new_foods or new_units" in warning


def test_section_headings_are_not_ingredients():
    ingredients = [RecipeIngredient(title="Sauce"), free_text("1 tbsp soy sauce")]

    warning = unlinked_ingredients_warning(ingredients)

    assert warning is not None
    assert warning.startswith("1 of 1 ingredient isn't linked to foods (i2), so it won't")
    assert "give it a food" in warning


def test_heading_notes_are_not_counted_as_unlinked_ingredients():
    ingredients = [
        free_text("For the sauce:"),
        free_text("1 tbsp soy sauce"),
        RecipeIngredient(quantity=1, food=food("egg")),
    ]

    warning = unlinked_ingredients_warning(ingredients)

    assert warning is not None
    assert warning.startswith("1 of 2 ingredients isn't linked to foods (i2)")


def test_a_heading_note_alone_has_no_unlinked_warning():
    assert unlinked_ingredients_warning([free_text("  For   the sauce:  ")]) is None


def test_heading_notes_are_named_with_the_fix():
    warning = ingredient_heading_warning([free_text("For the sauce:"), free_text("1 tbsp soy sauce")])

    assert warning == (
        "Ingredient i1 looks like a section heading saved as an ingredient. To fix, ask the user first, then with "
        "update_recipe put its text as `section` on the next ingredient and remove the entry."
    )


def test_several_heading_notes_are_named_together():
    ingredients = [free_text("Dough:"), free_text("2 cups flour"), free_text("Filling:"), free_text("1 apple")]

    warning = ingredient_heading_warning(ingredients)

    assert warning is not None
    assert warning.startswith("Ingredients i1, i3 look like section headings saved as ingredients.")


def test_an_ingredient_with_an_amount_or_long_note_is_not_a_heading():
    long_note = "Combine the flour, sugar, baking powder and salt in a large bowl, then add the following:"
    ingredients = [
        RecipeIngredient(quantity=1, note="Sauce:"),
        RecipeIngredient(food=food("salt"), note="To taste:"),
        free_text(long_note),
        free_text("1 tsp salt"),
    ]

    assert ingredient_heading_warning(ingredients) is None


def test_ingredient_linked_to_a_recipe_counts_as_linked():
    sauce = RecipeDraft(id=uuid4(), name="Sauce", slug="sauce")

    assert unlinked_ingredients_warning([RecipeIngredient(quantity=1, referenced_recipe=sauce)]) is None


def test_clean_steps_have_no_warnings():
    assert step_warnings(steps("Boil the water.", "Add the pasta.")) == []


def test_empty_repeated_and_heading_steps_are_flagged():
    warnings = step_warnings(steps("For the sauce:", "Whisk it.", "  ", "whisk  it.", "Serve."))

    assert warnings[:3] == [
        "Step s3 has no text.",
        "Some steps repeat an earlier one: s4 repeats s2.",
        "Step s1 looks like a section heading saved as a step.",
    ]
    assert "ask the user first" in warnings[3]


def test_several_flagged_steps_use_plural_wording():
    warnings = step_warnings(steps("Dough:", "", "Filling:", " "))

    assert warnings[:2] == [
        "Steps s2, s4 have no text.",
        "Steps s1, s3 look like section headings saved as steps.",
    ]


def test_a_long_step_ending_in_a_colon_is_not_a_heading():
    text = "Combine the flour, sugar, baking powder and salt in a large bowl, then add the following:"

    assert step_warnings(steps(text)) == []


def test_import_warnings_put_ingredients_first():
    warnings = import_warnings([free_text("Spices:"), free_text("salt")], steps("", "Serve."))

    assert warnings[0].startswith("1 of 1 ingredient isn't linked")
    assert warnings[1].startswith("Ingredient i1 looks like a section heading")
    assert warnings[2] == "Step s1 has no text."
