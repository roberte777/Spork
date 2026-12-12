from uuid import uuid4

from spork.mcp_server.import_checks import import_warnings, step_warnings, unlinked_ingredients_warning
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
    assert warning.startswith("2 of 3 ingredients aren't linked to foods (i1, i3)")
    assert "update_recipe" in warning
    assert "Ask the user before listing any food or unit in new_foods or new_units" in warning


def test_section_headings_are_not_ingredients():
    ingredients = [RecipeIngredient(title="Sauce"), free_text("1 tbsp soy sauce")]

    warning = unlinked_ingredients_warning(ingredients)

    assert warning is not None
    assert warning.startswith("1 of 1 ingredients isn't linked to foods (i2)")


def test_ingredient_linked_to_a_recipe_counts_as_linked():
    sauce = RecipeDraft(id=uuid4(), name="Sauce", slug="sauce")

    assert unlinked_ingredients_warning([RecipeIngredient(quantity=1, referenced_recipe=sauce)]) is None


def test_clean_steps_have_no_warnings():
    assert step_warnings(steps("Boil the water.", "Add the pasta.")) == []


def test_empty_repeated_and_heading_steps_are_flagged():
    warnings = step_warnings(steps("For the sauce:", "Whisk it.", "  ", "whisk  it.", "Serve."))

    assert warnings[:3] == [
        "Steps s3 have no text.",
        "Some steps repeat an earlier one: s4 repeats s2.",
        "Steps s1 look like section headings saved as steps.",
    ]
    assert "ask the user first" in warnings[3]


def test_a_long_step_ending_in_a_colon_is_not_a_heading():
    text = "Combine the flour, sugar, baking powder and salt in a large bowl, then add the following:"

    assert step_warnings(steps(text)) == []


def test_import_warnings_put_ingredients_first():
    warnings = import_warnings([free_text("salt")], steps("", "Serve."))

    assert warnings[0].startswith("1 of 1 ingredients")
    assert warnings[1] == "Steps s1 have no text."
