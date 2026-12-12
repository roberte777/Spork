from uuid import uuid4

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import TypeAdapter, ValidationError

from spork.mcp_server.ingredients import NameResolver, ResolvedNames, normalize, suggest
from spork.mcp_server.schemas import (
    IngredientAdd,
    IngredientInput,
    InstructionInput,
    NewFoodInput,
    ShoppingListItemInput,
)
from spork.schema.labels import MultiPurposeLabelOut, MultiPurposeLabelSave
from spork.schema.recipe.recipe_ingredient import (
    IngredientFoodAliasCreate,
    IngredientFoodOut,
    IngredientFoodSave,
    IngredientUnitOut,
    IngredientUnitSave,
)
from spork.schema.response.pagination import PaginationQuery
from tests.utils.fixture_schemas import TestUser


def food_names(user: TestUser) -> set[str]:
    return {food.name for food in user.repos.ingredient_foods.page_all(PaginationQuery(page=1, per_page=-1)).items}


def unit_names(user: TestUser) -> set[str]:
    return {unit.name for unit in user.repos.ingredient_units.page_all(PaginationQuery(page=1, per_page=-1)).items}


@pytest.fixture(scope="module")
def foods(unique_user: TestUser) -> dict[str, IngredientFoodOut]:
    """A fresh group's foods: each test module gets its own user and group."""
    created = {}
    for name, plural, aliases in [
        ("chicken breast", "chicken breasts", []),
        ("garlic", None, []),
        ("garlic powder", None, []),
        ("scallion", None, ["green onion"]),
        ("peas", None, []),
    ]:
        created[name] = unique_user.repos.ingredient_foods.create(
            IngredientFoodSave(
                name=name,
                plural_name=plural,
                aliases=[IngredientFoodAliasCreate(name=alias) for alias in aliases],
                group_id=unique_user.group_id,
            )
        )
    return created


@pytest.fixture(scope="module")
def units(unique_user: TestUser) -> dict[str, IngredientUnitOut]:
    created = {}
    for name, abbreviation in [("tablespoon", "tbsp"), ("cup", "c")]:
        created[name] = unique_user.repos.ingredient_units.create(
            IngredientUnitSave(name=name, abbreviation=abbreviation, group_id=unique_user.group_id)
        )
    return created


def resolve(user: TestUser, foods=(), units=(), new_foods=(), new_units=(), allow_creation=True) -> ResolvedNames:
    return NameResolver(user.repos, allow_creation=allow_creation).resolve(foods, units, new_foods, new_units)


# ======================================================================================================================
# Food and unit matching


def test_exact_names_match_ignoring_case(unique_user: TestUser, foods, units):
    names = resolve(unique_user, foods=["Garlic"], units=["CUP"])

    assert names.food("Garlic") == foods["garlic"]
    assert names.unit("CUP") == units["cup"]


def test_plural_matches_singular(unique_user: TestUser, foods, units):
    before = food_names(unique_user)

    names = resolve(unique_user, foods=["chicken breasts"])

    assert names.food("chicken breasts") == foods["chicken breast"]
    assert not names.new_foods
    assert food_names(unique_user) == before


def test_alias_matches(unique_user: TestUser, foods, units):
    assert resolve(unique_user, foods=["green onion"]).food("green onion") == foods["scallion"]


def test_unit_abbreviation_matches(unique_user: TestUser, foods, units):
    assert resolve(unique_user, units=["tbsp"]).unit("tbsp") == units["tablespoon"]


def test_near_miss_is_suggested_not_linked(unique_user: TestUser, foods, units):
    # Unlike the ingredient parser, a fuzzy match doesn't link: it leads the suggestions
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["chiken breast"])

    message = str(error.value)
    assert "The food 'chiken breast' matches no food in Spork. Closest foods: 'chicken breast'" in message


def test_close_but_distinct_food_is_not_linked(unique_user: TestUser, foods, units):
    # 'pears' scores 88.9 against 'peas', over the parser's fuzzy threshold of 85
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["pears"])

    message = str(error.value)
    assert "The food 'pears' matches no food in Spork. Closest foods: 'peas'" in message
    assert "list 'pears' in new_foods to create it" in message


def test_close_but_distinct_food_can_be_created(unique_user: TestUser, foods, units):
    names = resolve(unique_user, foods=["pears", "peas"], new_foods=["pears"])

    assert names.new_foods == {"pears": "pears"}
    assert names.food("peas") == foods["peas"]


def test_close_but_distinct_unit_is_not_linked(unique_user: TestUser, foods, units):
    # 'cups' isn't a name, plural or abbreviation of 'cup' here, though the parser would match it fuzzily
    with pytest.raises(ToolError) as error:
        resolve(unique_user, units=["cups"])

    assert "The unit 'cups' matches no unit in Spork. Closest units: 'cup'" in str(error.value)
    assert resolve(unique_user, units=["cups"], new_units=["cups"]).new_units == {"cups": "cups"}


def test_suggestions_lead_with_the_given_match(foods):
    garlic, powder = foods["garlic"], foods["garlic powder"]
    by_alias = {"garlic": garlic, "garlic powder": powder}

    assert suggest("garlic", by_alias) == ["garlic", "garlic powder"]
    assert suggest("garlic", by_alias, powder) == ["garlic powder", "garlic"]


def test_blank_names_are_ignored(unique_user: TestUser, foods, units):
    names = resolve(unique_user, foods=[None, " "], units=[""])

    assert names.food(None) is None
    assert names.unit(" ") is None


# ======================================================================================================================
# Unmatched names block the write


def test_unknown_food_lists_suggestions_and_saves_nothing(unique_user: TestUser, foods, units):
    before = food_names(unique_user), unit_names(unique_user)

    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["garlic bulb", "garlic"], units=["cup"])

    message = str(error.value)
    assert "Nothing was saved" in message
    assert "'garlic bulb' matches no food" in message
    assert "'garlic'" in message.split("'garlic bulb' matches no food")[1]
    assert "new_foods" in message
    assert (food_names(unique_user), unit_names(unique_user)) == before


def test_every_unmatched_name_is_listed(unique_user: TestUser, foods, units):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["garlic bulb", "dragonfruit"], units=["smidgen"])

    message = str(error.value)
    assert "'garlic bulb'" in message
    assert "'dragonfruit'" in message
    assert "The unit 'smidgen' matches no unit" in message


def test_suggestions_are_distinct_closest_first_and_at_most_five(foods):
    garlic = foods["garlic"]
    # Two keys of one food, as its name and plural are
    assert suggest("garlic bulb", {"garlic": garlic, "garlics": garlic}) == ["garlic"]

    many = {
        f"garlic {letter}": garlic.model_copy(update={"id": uuid4(), "name": f"garlic {letter}"})
        for letter in "abcdefgh"
    }
    assert len(suggest("garlic", many)) == 5


def test_names_below_the_suggestion_cutoff_are_not_suggested(unique_user: TestUser, foods, units):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["xylophone"])

    assert "Closest" not in str(error.value)


# ======================================================================================================================
# Explicit creation of foods and units


def test_listed_new_food_is_created_only_by_create_new(unique_user: TestUser, foods, units):
    before = food_names(unique_user)

    names = resolve(
        unique_user, foods=["gochujang", "garlic"], units=["pinch"], new_foods=["Gochujang"], new_units=["pinch"]
    )
    assert names.new_foods == {"gochujang": "Gochujang"}
    assert names.new_units == {"pinch": "pinch"}
    assert food_names(unique_user) == before

    names.create_new()
    assert "Gochujang" in food_names(unique_user)
    assert "pinch" in unit_names(unique_user)
    assert names.food("gochujang") == names.created_foods[0]
    assert names.unit("pinch") == names.created_units[0]
    assert names.food("garlic") == foods["garlic"]


@pytest.fixture(scope="module")
def labels(unique_user: TestUser) -> dict[str, MultiPurposeLabelOut]:
    return {
        name: unique_user.repos.group_multi_purpose_labels.create(
            MultiPurposeLabelSave(name=name, group_id=unique_user.group_id)
        )
        for name in ("Spices", "Canned Goods")
    }


def test_new_food_is_created_with_its_label(unique_user: TestUser, foods, labels):
    names = resolve(
        unique_user,
        foods=["za'atar", "bouillon"],
        new_foods=[NewFoodInput(name="za'atar", label=" spices "), NewFoodInput(name="bouillon")],
    )
    assert names.new_food_labels == {normalize("za'atar"): labels["Spices"].id}

    names.create_new()
    created = {food.name: food for food in names.created_foods}
    assert created["za'atar"].label_id == labels["Spices"].id
    assert created["bouillon"].label_id is None
    names.discard_new()


def test_unknown_label_is_rejected_with_the_closest(unique_user: TestUser, foods, labels):
    before = food_names(unique_user)

    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["tomato paste"], new_foods=[NewFoodInput(name="tomato paste", label="canned good")])

    message = str(error.value)
    assert "The label 'canned good' for the new food 'tomato paste' matches no label." in message
    assert "Closest labels: 'Canned Goods'." in message
    assert food_names(unique_user) == before


def test_label_of_a_rejected_new_food_is_not_checked(unique_user: TestUser, foods, labels):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["garlic"], new_foods=[NewFoodInput(name="garlic", label="nonsense")])

    message = str(error.value)
    assert "that food exists already" in message
    assert "label" not in message


def test_discard_new_deletes_what_create_new_created(unique_user: TestUser, foods, units):
    names = resolve(unique_user, foods=["sumac"], units=["dash"], new_foods=["sumac"], new_units=["dash"])
    names.create_new()
    assert "sumac" in food_names(unique_user)

    names.discard_new()

    assert "sumac" not in food_names(unique_user)
    assert "dash" not in unit_names(unique_user)


def test_listed_name_that_matches_an_existing_food_is_rejected(unique_user: TestUser, foods, units):
    before = food_names(unique_user)

    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["chicken breasts"], new_foods=["chicken breasts"])

    message = str(error.value)
    assert "new_foods lists 'chicken breasts', but it matches the existing food 'chicken breast'" in message
    assert food_names(unique_user) == before


def test_listed_name_that_matches_an_existing_unit_is_rejected(unique_user: TestUser, foods, units):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, units=["tbsp"], new_units=["tbsp"])

    assert "matches the existing unit 'tablespoon'" in str(error.value)


def test_listed_name_no_entry_uses_is_rejected(unique_user: TestUser, foods, units):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["garlic"], new_foods=["za'atar"])

    assert "new_foods lists 'za'atar', but no entry names that food" in str(error.value)


def test_creation_can_be_turned_off(unique_user: TestUser, foods, units):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["gochugaru"], allow_creation=False)

    message = str(error.value)
    assert "new_foods" not in message
    assert "put 'gochugaru' in the note" in message

    with pytest.raises(ToolError, match="can't create foods"):
        resolve(unique_user, foods=["gochugaru"], new_foods=["gochugaru"], allow_creation=False)


# ======================================================================================================================
# Structured input


def test_plain_string_ingredients_are_rejected():
    with pytest.raises(ValidationError):
        TypeAdapter(list[IngredientInput]).validate_python(["2 cups flour"])


@pytest.mark.parametrize(
    "entry",
    [
        {},
        {"section": "  "},
        {"note": ""},
        {"title": "Sauce"},
        {"food": "butter", "extra": "field"},
    ],
)
def test_invalid_ingredient_entries(entry: dict):
    with pytest.raises(ValidationError):
        IngredientInput.model_validate(entry)


@pytest.mark.parametrize("entry", [{"id": "i1", "food": "butter"}, {"display": "butter", "food": "butter"}])
def test_added_ingredients_take_no_id_or_display(entry: dict):
    with pytest.raises(ValidationError):
        IngredientAdd.model_validate(entry)


@pytest.mark.parametrize(
    "entry",
    [
        {"section": "Sauce"},
        {"section": "Sauce", "quantity": 2, "food": "butter"},
        {"note": "salt to taste"},
        {"quantity": 2},
        {"food": "egg"},
        {"recipe": "pesto"},
        {"quantity": 1, "food": "egg", "recipe": {"id": str(uuid4()), "name": "Pesto", "slug": "pesto"}},
        # As get_recipe returns it: the id and display are ignored
        {"id": "i1", "food": "butter", "display": "butter"},
    ],
)
def test_valid_ingredient_entries(entry: dict):
    IngredientInput.model_validate(entry)


def test_ingredient_recipe_link_needs_an_id_or_slug():
    with pytest.raises(ValidationError):
        IngredientInput.model_validate({"food": "egg", "recipe": {"name": "Pesto"}})

    assert IngredientInput.model_validate({"recipe": {"slug": " pesto "}}).recipe_key == "pesto"
    linked_id = uuid4()
    assert IngredientInput.model_validate({"recipe": {"id": str(linked_id), "slug": "x"}}).recipe_key == str(linked_id)
    assert IngredientInput.model_validate({"food": "egg", "recipe": None}).recipe_key is None


@pytest.mark.parametrize(
    "entry",
    [
        {"text": "Stir."},
        {"summary": "Rest", "text": ""},
        {"summary": "Rest"},
        {"section": "Prep", "text": "Chop.", "timer_seconds": 300},
    ],
)
def test_valid_instruction_entries(entry: dict):
    InstructionInput.model_validate(entry)


def test_invalid_instruction_and_item_entries():
    with pytest.raises(ValidationError):
        InstructionInput.model_validate({"summary": " ", "text": ""})
    with pytest.raises(ValidationError):
        InstructionInput.model_validate({"text": "Chop.", "timer_seconds": 0})
    with pytest.raises(ValidationError):
        ShoppingListItemInput.model_validate({"quantity": 2, "unit": "cup"})


def test_listed_name_that_already_exists_is_rejected(unique_user: TestUser, foods, units):
    with pytest.raises(ToolError) as error:
        resolve(unique_user, foods=["Garlic"], new_foods=["Garlic"])

    assert "new_foods lists 'Garlic', but that food exists already" in str(error.value)
