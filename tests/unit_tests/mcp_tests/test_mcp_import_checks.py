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


def test_unlinked_ingredients_come_with_what_the_parser_read():
    ingredients = [free_text("1 Shawarma Spice Blend"), RecipeIngredient(quantity=1, food=food("egg"))]
    readings = {"i1": 'i1 "1 Shawarma Spice Blend" reads as quantity 1, food "Shawarma Spice Blend" (no such food)'}

    warning = unlinked_ingredients_warning(ingredients, readings)

    assert warning is not None
    assert warning.endswith(
        "What Spork's parser read in each, a starting point to check against the line: "
        'i1 "1 Shawarma Spice Blend" reads as quantity 1, food "Shawarma Spice Blend" (no such food).'
    )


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
        "update_recipe set its text, without the trailing colon, as `section` on ingredient i2 and remove i1."
    )


def test_several_heading_notes_name_the_ingredient_each_heads():
    ingredients = [free_text("Dough:"), free_text("2 cups flour"), free_text("Filling:"), free_text("1 apple")]

    warning = ingredient_heading_warning(ingredients)

    assert warning == (
        "Ingredients i1, i3 look like section headings saved as ingredients. To fix, ask the user first, then with "
        "update_recipe set each heading's text, without the trailing colon, as `section` on the ingredient it heads "
        "and remove the heading entry (i1 → i2; i3 → i4)."
    )


def test_consecutive_heading_notes_share_the_ingredient_after_them():
    ingredients = [free_text("Ingredients:"), free_text("For the crust:"), free_text("2 cups flour")]

    warning = ingredient_heading_warning(ingredients)

    assert warning == (
        "Ingredients i1, i2 look like section headings saved as ingredients. To fix, ask the user first, then with "
        "update_recipe use the text of i2, the last heading before ingredient i3, without the trailing colon, as the "
        "`section` of i3 unless the user picks another of i1, i2, and remove i1, i2."
    )
    # The run gets one instruction: never one that sets every heading on the ingredient it shares.
    assert "set each heading's text" not in warning
    assert "i1, i2 → i3" not in warning


def test_a_heading_run_and_a_lone_heading_each_get_one_instruction():
    ingredients = [
        free_text("Ingredients:"),
        free_text("For the crust:"),
        free_text("2 cups flour"),
        free_text("Filling:"),
        free_text("1 apple"),
    ]

    warning = ingredient_heading_warning(ingredients)

    assert warning == (
        "Ingredients i1, i2, i4 look like section headings saved as ingredients. To fix, ask the user first, then "
        "with update_recipe set the heading's text, without the trailing colon, as `section` on the ingredient it "
        "heads and remove the heading entry (i4 → i5); use the text of i2, the last heading before ingredient i3, "
        "without the trailing colon, as the `section` of i3 unless the user picks another of i1, i2, and remove "
        "i1, i2."
    )


def test_a_trailing_heading_note_is_only_removed():
    warning = ingredient_heading_warning([free_text("1 cup rice"), free_text("Optional garnish:")])

    assert warning == (
        "Ingredient i2 looks like a section heading saved as an ingredient. To fix, ask the user first, then with "
        "update_recipe remove it, since no ingredient follows it."
    )


def test_a_trailing_heading_note_among_others_is_only_removed():
    ingredients = [free_text("Dough:"), free_text("2 cups flour"), free_text("To serve:")]

    warning = ingredient_heading_warning(ingredients)

    assert warning is not None
    assert warning.endswith("remove the heading entry (i1 → i2); remove i3, since no ingredient follows it.")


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
