from collections.abc import Generator
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import spork.services.scraper.recipe_scraper as recipe_scraper_module
from spork.pkgs import safehttp
from spork.pkgs.safehttp.fetch import FetchResult
from spork.pkgs.safehttp.transport import AsyncSafeTransport
from spork.repos.all_repositories import get_repositories
from spork.schema.response.pagination import PaginationQuery
from spork.services.recipe.recipe_data_service import RecipeDataService
from spork.services.scraper.recipe_scraper import DEFAULT_SCRAPER_STRATEGIES
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import call_tool, create_api_token, tool_data, tool_error
from tests.utils.oauth import BASE_URL, connect
from tests.utils.recipe_data import get_recipe_test_cases


def post(api_client: TestClient, user: TestUser, route: str, data: dict[str, Any]) -> Any:
    response = api_client.post(route, json=data, headers=user.token)
    assert response.status_code == 201, response.text
    return response.json()


def get_recipe(api_client: TestClient, user: TestUser, slug: str) -> dict:
    response = api_client.get(api_routes.recipes_slug(slug), headers=user.token)
    assert response.status_code == 200, response.text
    return response.json()


def recipe_names(user: TestUser) -> set[str]:
    return {recipe.name for recipe in user.repos.recipes.page_all(PaginationQuery(page=1, per_page=-1)).items}


def food_names(user: TestUser) -> set[str]:
    return {food.name for food in user.repos.ingredient_foods.page_all(PaginationQuery(page=1, per_page=-1)).items}


def names(api_client: TestClient, user: TestUser, route: str) -> list[str]:
    response = api_client.get(route, params={"perPage": -1}, headers=user.token)
    assert response.status_code == 200, response.text
    return [item["name"] for item in response.json()["items"]]


def timeline_subjects(api_client: TestClient, user: TestUser, recipe_id: str) -> list[str]:
    params = {"queryFilter": f"recipe_id={recipe_id}", "perPage": -1}
    response = api_client.get(api_routes.recipes_timeline_events, params=params, headers=user.token)
    assert response.status_code == 200, response.text
    return [event["subject"] for event in response.json()["items"]]


@pytest.fixture(scope="module")
def pantry(api_client: TestClient, unique_user: TestUser) -> dict[str, dict]:
    """The foods and units of the user's group, which is new to this module."""
    return {
        "butter": post(api_client, unique_user, api_routes.foods, {"name": "butter"}),
        "garlic": post(api_client, unique_user, api_routes.foods, {"name": "garlic"}),
        "chicken breast": post(
            api_client, unique_user, api_routes.foods, {"name": "chicken breast", "pluralName": "chicken breasts"}
        ),
        "tablespoon": post(
            api_client,
            unique_user,
            api_routes.units,
            {"name": "tablespoon", "pluralName": "tablespoons", "abbreviation": "tbsp"},
        ),
        "cup": post(api_client, unique_user, api_routes.units, {"name": "cup", "pluralName": "cups"}),
    }


# ======================================================================================================================
# Recipe creation


def test_create_a_full_recipe(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry):
    name = f"Garlic Butter Chicken {random_string(5)}"

    result = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": name,
            "description": "Weeknight dinner.",
            "servings": 4,
            "prep_minutes": 10,
            "cook_minutes": 25,
            "ingredients": [
                {"quantity": 2, "unit": "tbsp", "food": "butter"},
                {"quantity": 3, "food": "garlic", "note": "minced"},
                {"quantity": 2, "food": "chicken breasts"},
            ],
            "instructions": [
                {"title": "Prep"},
                {"text": "Mince the garlic."},
                {"title": "Cook"},
                {"summary": "Sear", "text": "Sear the chicken in butter."},
                {"text": "Add the garlic."},
            ],
            "notes": [{"title": "Leftovers", "text": "Keeps three days."}],
            "tags": ["weeknight"],
            "nutrition": {"calories": "450"},
            "source_url": "https://example.com/chicken",
        },
    )

    assert result["name"] == name
    assert (
        result["url"]
        == f"{BASE_URL}/g/{unique_user.repos.groups.get_one(unique_user.group_id).slug}/r/{result['slug']}"
    )
    assert result["created_foods"] == []
    assert [(i.get("quantity"), i.get("unit"), i.get("food")) for i in result["ingredients"]] == [
        (2, "tablespoon", "butter"),
        (3, None, "garlic"),
        (2, None, "chicken breast"),
    ]
    assert result["instructions"] == [
        {"title": "Prep"},
        {"text": "Mince the garlic."},
        {"title": "Cook"},
        {"summary": "Sear", "text": "Sear the chicken in butter."},
        {"text": "Add the garlic."},
    ]

    saved = get_recipe(api_client, unique_user, result["slug"])
    assert saved["description"] == "Weeknight dinner."
    assert saved["recipeServings"] == 4
    assert saved["prepTimeSeconds"] == 600
    assert saved["performTimeSeconds"] == 1500
    assert saved["orgURL"] == "https://example.com/chicken"
    assert saved["nutrition"]["calories"] == "450"
    assert saved["notes"][0]["title"] == "Leftovers"
    assert [tag["name"] for tag in saved["tags"]] == ["weeknight"]
    assert saved["userId"] == str(unique_user.user_id)
    assert saved["recipeIngredient"][2]["food"]["id"] == pantry["chicken breast"]["id"]
    assert [step["title"] for step in saved["recipeInstructions"]] == ["Prep", "Cook", ""]


def test_create_applies_household_defaults(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user):
    preferences = api_client.get(api_routes.households_preferences, headers=unique_user.token).json()
    preferences["recipePublic"] = False
    preferences["recipeShowNutrition"] = True
    response = api_client.put(api_routes.households_preferences, json=preferences, headers=unique_user.token)
    assert response.status_code == 200, response.text

    result = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string()})

    settings = get_recipe(api_client, unique_user, result["slug"])["settings"]
    assert settings["public"] is False
    assert settings["showNutrition"] is True


def test_create_without_a_name_saves_nothing(mcp_client: TestClient, api_token: str, unique_user):
    before = recipe_names(unique_user)

    tool_error(mcp_client, api_token, "create_recipe", {"description": "No name"})
    tool_error(mcp_client, api_token, "create_recipe", {"name": ""})
    assert "Invalid input" in tool_error(mcp_client, api_token, "create_recipe", {"name": "!!!"})

    assert recipe_names(unique_user) == before


# ======================================================================================================================
# Structured ingredients only


def test_section_title_and_ingredients_round_trip(mcp_client: TestClient, api_token: str, unique_user, pantry):
    ingredients = [{"title": "Sauce"}, {"quantity": 2, "unit": "tablespoon", "food": "butter"}]

    result = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string(), "ingredients": ingredients})

    assert result["ingredients"][0] == {"title": "Sauce"}
    butter = result["ingredients"][1]
    assert {key: butter[key] for key in ("quantity", "unit", "food")} == {
        "quantity": 2,
        "unit": "tablespoon",
        "food": "butter",
    }
    assert butter["display"] == "2 tablespoons butter"

    # What get_recipe returns can be sent straight back
    read = tool_data(mcp_client, api_token, "get_recipe", {"recipe": result["slug"]})
    updated = tool_data(
        mcp_client, api_token, "update_recipe", {"recipe": result["slug"], "ingredients": read["ingredients"]}
    )
    assert updated["ingredients"] == read["ingredients"]


def test_steps_with_only_a_summary_round_trip(mcp_client: TestClient, api_token: str, unique_user):
    instructions = [{"text": "Mix."}, {"summary": "Rest"}]

    result = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string(), "instructions": instructions})
    assert result["instructions"] == [{"text": "Mix."}, {"summary": "Rest", "text": ""}]

    resent = {"recipe": result["slug"], "instructions": result["instructions"]}
    assert tool_data(mcp_client, api_token, "update_recipe", resent)["instructions"] == result["instructions"]


def test_free_text_ingredient_is_rejected(mcp_client: TestClient, api_token: str, unique_user, pantry):
    name = random_string()

    tool_error(mcp_client, api_token, "create_recipe", {"name": name, "ingredients": ["2 cups flour"]})

    assert name not in recipe_names(unique_user)


def test_note_only_ingredient(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user):
    result = tool_data(
        mcp_client, api_token, "create_recipe", {"name": random_string(), "ingredients": [{"note": "salt to taste"}]}
    )

    saved = get_recipe(api_client, unique_user, result["slug"])["recipeIngredient"]
    assert len(saved) == 1
    assert saved[0]["note"] == "salt to taste"
    assert saved[0]["food"] is None
    assert saved[0]["unit"] is None


# ======================================================================================================================
# Unmatched names and explicit creation


def test_unknown_food_blocks_the_write(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    name = random_string()
    foods_before = food_names(unique_user)

    message = tool_error(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": name, "ingredients": [{"quantity": 1, "food": "garlic bulb"}], "tags": [f"never-{name}"]},
    )

    assert "'garlic bulb' matches no food" in message
    assert "Closest foods: 'garlic'" in message
    assert name not in recipe_names(unique_user)
    assert food_names(unique_user) == foods_before
    assert f"never-{name}" not in names(api_client, unique_user, api_routes.organizers_tags)


def test_new_food_listed(mcp_client: TestClient, api_token: str, unique_user, pantry):
    result = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"quantity": 1, "unit": "tbsp", "food": "gochujang"}, {"food": "garlic"}],
            "new_foods": ["gochujang"],
        },
    )

    assert result["created_foods"] == ["gochujang"]
    assert result["ingredients"][0]["food"] == "gochujang"
    assert "gochujang" in food_names(unique_user)


def test_listed_name_that_duplicates_an_existing_food(mcp_client: TestClient, api_token: str, unique_user, pantry):
    name = random_string()

    message = tool_error(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": name, "ingredients": [{"food": "chicken breasts"}], "new_foods": ["chicken breasts"]},
    )

    assert "matches the existing food 'chicken breast'" in message
    assert name not in recipe_names(unique_user)
    assert "chicken breasts" not in food_names(unique_user)


def test_new_food_is_removed_when_the_write_fails(
    mcp_client: TestClient, api_token: str, unique_user, pantry, monkeypatch: pytest.MonkeyPatch
):
    from spork.services.recipe.recipe_service import RecipeService

    def fail(*_, **__):
        raise RuntimeError("write failed")

    monkeypatch.setattr(RecipeService, "create_one", fail)

    result = call_tool(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": random_string(), "ingredients": [{"food": "sumac"}], "new_foods": ["sumac"]},
    )

    assert result["isError"]
    assert "sumac" not in food_names(unique_user)


# ======================================================================================================================
# Organizers by name


def test_organizers_by_name(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user):
    existing = post(api_client, unique_user, api_routes.organizers_tags, {"name": "Weeknight Dinner"})
    tags_before = names(api_client, unique_user, api_routes.organizers_tags)

    result = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": random_string(), "tags": ["weeknight dinner"], "categories": ["Korean"], "tools": ["Wok"]},
    )

    saved = get_recipe(api_client, unique_user, result["slug"])
    assert [tag["id"] for tag in saved["tags"]] == [existing["id"]]
    assert names(api_client, unique_user, api_routes.organizers_tags) == tags_before
    assert [category["name"] for category in saved["recipeCategory"]] == ["Korean"]
    assert "Korean" in names(api_client, unique_user, api_routes.organizers_categories)
    assert [tool["name"] for tool in saved["tools"]] == ["Wok"]


# ======================================================================================================================
# Recipe update


@pytest.fixture()
def full_recipe(mcp_client: TestClient, api_token: str, pantry) -> dict:
    return tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "description": "Before",
            "servings": 2,
            "ingredients": [{"title": "Base"}, {"quantity": 1, "unit": "cup", "food": "butter"}],
            "instructions": [{"text": "Melt."}],
            "tags": ["one", "two"],
        },
    )


def test_update_changes_only_the_fields_sent(mcp_client: TestClient, api_token: str, full_recipe: dict):
    result = tool_data(mcp_client, api_token, "update_recipe", {"recipe": full_recipe["slug"], "servings": 6})

    assert result == {**full_recipe, "servings": 6}


def test_update_replaces_lists(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe
):
    result = tool_data(
        mcp_client,
        api_token,
        "update_recipe",
        {
            "recipe": full_recipe["id"],
            "ingredients": [{"quantity": 2, "food": "garlic"}],
            "tags": ["three"],
        },
    )

    assert [(i.get("quantity"), i.get("food")) for i in result["ingredients"]] == [(2, "garlic")]
    assert result["tags"] == ["three"]
    assert result["instructions"] == full_recipe["instructions"]
    assert len(get_recipe(api_client, unique_user, full_recipe["slug"])["recipeIngredient"]) == 1


def test_update_renames(mcp_client: TestClient, api_token: str, full_recipe: dict):
    new_name = f"Renamed {random_string(5)}"

    result = tool_data(mcp_client, api_token, "update_recipe", {"recipe": full_recipe["slug"], "name": new_name})

    assert result["name"] == new_name
    assert result["slug"] != full_recipe["slug"]
    assert result["id"] == full_recipe["id"]


def test_update_with_unknown_food_changes_nothing(mcp_client: TestClient, api_token: str, full_recipe: dict):
    message = tool_error(
        mcp_client,
        api_token,
        "update_recipe",
        {"recipe": full_recipe["slug"], "servings": 9, "ingredients": [{"food": "dragonfruit"}]},
    )

    assert "'dragonfruit' matches no food" in message
    assert tool_data(mcp_client, api_token, "get_recipe", {"recipe": full_recipe["slug"]})["servings"] == 2


def test_update_unknown_recipe(mcp_client: TestClient, api_token: str):
    assert "No recipe has the slug or id 'nope'" in tool_error(
        mcp_client, api_token, "update_recipe", {"recipe": "nope", "servings": 1}
    )


def test_locked_recipe_cannot_be_updated_by_another_user(
    mcp_client: TestClient, api_client: TestClient, unique_user: TestUser, h2_user: TestUser, full_recipe: dict
):
    response = api_client.patch(
        api_routes.recipes_slug(full_recipe["slug"]), json={"settings": {"locked": True}}, headers=unique_user.token
    )
    assert response.status_code == 200, response.text
    _, other_token = create_api_token(api_client, h2_user, "other")
    foods_before = food_names(unique_user)

    message = tool_error(
        mcp_client,
        other_token,
        "update_recipe",
        {
            "recipe": full_recipe["slug"],
            "servings": 12,
            "ingredients": [{"food": "jackfruit"}],
            "new_foods": ["jackfruit"],
            "tags": [f"new-{random_string()}"],
        },
    )

    assert "Permission denied" in message
    saved = get_recipe(api_client, unique_user, full_recipe["slug"])
    assert saved["recipeServings"] == 2
    assert food_names(unique_user) == foods_before


def test_update_to_another_recipes_name(mcp_client: TestClient, api_token: str, full_recipe: dict, pantry):
    other = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string()})

    message = tool_error(mcp_client, api_token, "update_recipe", {"recipe": full_recipe["slug"], "name": other["name"]})

    assert f"A recipe named '{other['name']}' already exists" in message
    assert (
        tool_data(mcp_client, api_token, "get_recipe", {"recipe": full_recipe["slug"]})["name"] == full_recipe["name"]
    )


def link_step_to_ingredients(api_client: TestClient, user: TestUser, slug: str) -> list[str]:
    """Links the recipe's first step to each of its ingredients, as the recipe editor does. Returns their ids."""
    saved = get_recipe(api_client, user, slug)
    reference_ids = [ingredient["referenceId"] for ingredient in saved["recipeIngredient"]]
    steps = saved["recipeInstructions"]
    steps[0]["ingredientReferences"] = [{"referenceId": reference_id} for reference_id in reference_ids]
    response = api_client.patch(api_routes.recipes_slug(slug), json={"recipeInstructions": steps}, headers=user.token)
    assert response.status_code == 200, response.text
    return reference_ids


def step_links(api_client: TestClient, user: TestUser, slug: str) -> list[str]:
    step = get_recipe(api_client, user, slug)["recipeInstructions"][0]
    return [reference["referenceId"] for reference in step["ingredientReferences"]]


def test_update_keeps_the_steps_links_to_ingredients(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"quantity": 1, "unit": "cup", "food": "butter"}, {"quantity": 2, "food": "garlic"}],
            "instructions": [{"text": "Melt the butter with the garlic."}],
        },
    )
    butter_id, garlic_id = link_step_to_ingredients(api_client, unique_user, created["slug"])

    # A new quantity, sent the way get_recipe returns the list
    ingredients = tool_data(mcp_client, api_token, "get_recipe", {"recipe": created["slug"]})["ingredients"]
    ingredients[0]["quantity"] = 3
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": ingredients})

    saved = get_recipe(api_client, unique_user, created["slug"])
    assert [ingredient["referenceId"] for ingredient in saved["recipeIngredient"]] == [butter_id, garlic_id]
    assert saved["recipeIngredient"][0]["quantity"] == 3
    assert step_links(api_client, unique_user, created["slug"]) == [butter_id, garlic_id]

    # Dropping an ingredient drops the step's link to it, and only that link
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": ingredients[1:]})
    assert step_links(api_client, unique_user, created["slug"]) == [garlic_id]


def test_update_keeps_the_steps_links_to_notes(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "instructions": [{"text": "Rest the dough."}],
            "notes": [{"title": "Resting", "text": "An hour."}, {"title": "Storage", "text": "Freezes well."}],
        },
    )
    saved = get_recipe(api_client, unique_user, created["slug"])
    resting_id, storage_id = [note["referenceId"] for note in saved["notes"]]
    steps = saved["recipeInstructions"]
    steps[0]["noteReferences"] = [{"referenceId": resting_id}, {"referenceId": storage_id}]
    response = api_client.patch(
        api_routes.recipes_slug(created["slug"]), json={"recipeInstructions": steps}, headers=unique_user.token
    )
    assert response.status_code == 200, response.text

    notes = [{"title": "Resting", "text": "Two hours."}]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "notes": notes})

    saved = get_recipe(api_client, unique_user, created["slug"])
    assert [note["referenceId"] for note in saved["notes"]] == [resting_id]
    step = saved["recipeInstructions"][0]
    assert [reference["referenceId"] for reference in step["noteReferences"]] == [resting_id]


def set_step_links(
    api_client: TestClient,
    user: TestUser,
    slug: str,
    ingredients: list[list[int]] | None = None,
    notes: list[list[int]] | None = None,
) -> dict:
    """
    Links each step to the recipe's ingredients and notes at the given positions, as the recipe editor does. Returns
    the recipe as saved before the links.
    """
    saved = get_recipe(api_client, user, slug)
    steps = saved["recipeInstructions"]
    for step, positions in zip(steps, ingredients or [], strict=False):
        step["ingredientReferences"] = [{"referenceId": saved["recipeIngredient"][i]["referenceId"]} for i in positions]
    for step, positions in zip(steps, notes or [], strict=False):
        step["noteReferences"] = [{"referenceId": saved["notes"][i]["referenceId"]} for i in positions]
    response = api_client.patch(api_routes.recipes_slug(slug), json={"recipeInstructions": steps}, headers=user.token)
    assert response.status_code == 200, response.text
    return saved


def all_step_links(api_client: TestClient, user: TestUser, slug: str) -> list[tuple[list[str], list[str]]]:
    """Each step's ingredient and note reference ids."""
    return [
        (
            [reference["referenceId"] for reference in step["ingredientReferences"]],
            [reference["referenceId"] for reference in step["noteReferences"]],
        )
        for step in get_recipe(api_client, user, slug)["recipeInstructions"]
    ]


def test_reordered_linked_ingredients_keep_their_step_links(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user
):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": f"Sauce {random_string(5)}"})
    dough = tool_data(mcp_client, api_token, "create_recipe", {"name": f"Dough {random_string(5)}"})
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"recipe": sauce["slug"]}, {"recipe": dough["slug"]}],
            "instructions": [{"text": "Spread the sauce."}],
        },
    )
    sauce_id = set_step_links(api_client, unique_user, created["slug"], ingredients=[[0]])["recipeIngredient"][0][
        "referenceId"
    ]

    ingredients = tool_data(mcp_client, api_token, "get_recipe", {"recipe": created["slug"]})["ingredients"]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": ingredients[::-1]})

    saved = get_recipe(api_client, unique_user, created["slug"])
    assert [ingredient["referencedRecipe"]["id"] for ingredient in saved["recipeIngredient"]] == [
        dough["id"],
        sauce["id"],
    ]
    assert saved["recipeIngredient"][1]["referenceId"] == sauce_id
    assert all_step_links(api_client, unique_user, created["slug"]) == [([sauce_id], [])]

    # A heading doesn't stand for a linked ingredient, so it takes no link
    updated = tool_data(
        mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": [{"title": "Extras"}]}
    )
    assert updated["ingredients"] == [{"title": "Extras"}]


def test_a_new_untitled_note_does_not_take_the_steps_link(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "instructions": [{"text": "Cool it down."}],
            "notes": [{"title": "", "text": "Store in fridge."}],
        },
    )
    set_step_links(api_client, unique_user, created["slug"], notes=[[0]])

    notes = [{"title": "", "text": "Serve warm."}]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "notes": notes})

    assert all_step_links(api_client, unique_user, created["slug"]) == [([], [])]


def test_resent_instructions_keep_the_steps_links(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"quantity": 1, "unit": "cup", "food": "butter"}, {"quantity": 2, "food": "garlic"}],
            "instructions": [{"text": "Melt the butter."}, {"text": "Add the garlic."}],
            "notes": [{"title": "Butter", "text": "Use salted."}],
        },
    )
    saved = set_step_links(api_client, unique_user, created["slug"], ingredients=[[0], [1]], notes=[[0]])
    butter_id, garlic_id = [ingredient["referenceId"] for ingredient in saved["recipeIngredient"]]
    note_id = saved["notes"][0]["referenceId"]

    # One word edited, sent the way get_recipe returns the list
    read = tool_data(mcp_client, api_token, "get_recipe", {"recipe": created["slug"]})
    instructions = read["instructions"]
    instructions[0]["text"] = "Melt the butter slowly."
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "instructions": instructions})
    assert all_step_links(api_client, unique_user, created["slug"]) == [([butter_id], [note_id]), ([garlic_id], [])]

    # Sent with the ingredients and notes, the steps drop their links to the ones left out
    tool_data(
        mcp_client,
        api_token,
        "update_recipe",
        {
            "recipe": created["slug"],
            "instructions": instructions,
            "ingredients": read["ingredients"][:1],
            "notes": [],
        },
    )
    assert all_step_links(api_client, unique_user, created["slug"]) == [([butter_id], []), ([], [])]


def test_resent_instructions_keep_the_steps_timers(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": random_string(), "instructions": [{"text": "Simmer."}, {"text": "Rest."}]},
    )
    steps = get_recipe(api_client, unique_user, created["slug"])["recipeInstructions"]
    steps[0]["durationSeconds"] = 600
    steps[1]["durationSeconds"] = 300
    response = api_client.patch(
        api_routes.recipes_slug(created["slug"]), json={"recipeInstructions": steps}, headers=unique_user.token
    )
    assert response.status_code == 200, response.text

    instructions = [{"text": "Simmer gently."}, {"text": "Rest."}]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "instructions": instructions})

    saved = get_recipe(api_client, unique_user, created["slug"])["recipeInstructions"]
    assert [step["durationSeconds"] for step in saved] == [600, 300]


def test_an_edited_step_does_not_take_a_removed_steps_links(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"quantity": 1, "unit": "cup", "food": "butter"}, {"quantity": 2, "food": "garlic"}],
            "instructions": [{"text": "Melt the butter."}, {"text": "Add the garlic."}],
        },
    )
    set_step_links(api_client, unique_user, created["slug"], ingredients=[[0], [1]])

    # The first step removed and the second edited: neither step is left to stand for the new one
    instructions = [{"text": "Add the garlic and stir."}]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "instructions": instructions})

    assert all_step_links(api_client, unique_user, created["slug"]) == [([], [])]


def test_update_keeps_an_ingredients_substitutions_and_original_text(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": random_string(), "ingredients": [{"quantity": 1, "unit": "cup", "food": "butter"}]},
    )
    saved = get_recipe(api_client, unique_user, created["slug"])
    ingredient = saved["recipeIngredient"][0]
    ingredient["originalText"] = "1 cup butter, softened"
    ingredient["substitutions"] = [{"note": "margarine"}]
    response = api_client.patch(
        api_routes.recipes_slug(created["slug"]),
        json={"recipeIngredient": saved["recipeIngredient"]},
        headers=unique_user.token,
    )
    assert response.status_code == 200, response.text

    ingredients = tool_data(mcp_client, api_token, "get_recipe", {"recipe": created["slug"]})["ingredients"]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": ingredients})

    kept = get_recipe(api_client, unique_user, created["slug"])["recipeIngredient"][0]
    assert kept["originalText"] == "1 cup butter, softened"
    assert [substitution["note"] for substitution in kept["substitutions"]] == ["margarine"]

    # Edited, the original text no longer describes it
    ingredients[0]["quantity"] = 3
    ingredients[0]["unit"] = "tablespoon"
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": ingredients})

    edited = get_recipe(api_client, unique_user, created["slug"])["recipeIngredient"][0]
    assert edited["quantity"] == 3
    assert edited["referenceId"] == kept["referenceId"]
    assert not edited["originalText"]
    assert [substitution["note"] for substitution in edited["substitutions"]] == ["margarine"]


def test_linked_recipes(mcp_client: TestClient, api_token: str, unique_user, pantry):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": f"Sauce {random_string(5)}"})
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {"name": random_string(), "ingredients": [{"quantity": 1, "unit": "cup", "recipe": sauce["slug"]}]},
    )
    sauce_ref = {key: sauce[key] for key in ("id", "name", "slug", "url")}
    assert created["ingredients"][0]["recipe"] == sauce_ref

    # Left out, the link is kept; sent as get_recipe returns it, it round-trips
    kept = tool_data(
        mcp_client,
        api_token,
        "update_recipe",
        {"recipe": created["slug"], "ingredients": [{"quantity": 2, "unit": "cup"}]},
    )
    assert kept["ingredients"][0]["recipe"] == sauce_ref
    assert kept["ingredients"][0]["quantity"] == 2
    resent = tool_data(
        mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": kept["ingredients"]}
    )
    assert resent["ingredients"] == kept["ingredients"]

    # Sent as null, it's removed
    removed = tool_data(
        mcp_client,
        api_token,
        "update_recipe",
        {"recipe": created["slug"], "ingredients": [{"quantity": 2, "unit": "cup", "recipe": None}]},
    )
    assert "recipe" not in removed["ingredients"][0]


def test_a_moved_entry_without_recipe_does_not_keep_a_link(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": f"Sauce {random_string(5)}"})
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [
                {"food": "garlic"},
                {"quantity": 1, "unit": "cup", "food": "butter", "recipe": sauce["slug"]},
            ],
        },
    )
    butter_id = get_recipe(api_client, unique_user, created["slug"])["recipeIngredient"][1]["referenceId"]

    ingredients = [{"quantity": 1, "unit": "cup", "food": "butter"}, {"food": "garlic"}]
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": created["slug"], "ingredients": ingredients})

    saved = get_recipe(api_client, unique_user, created["slug"])["recipeIngredient"]
    assert saved[0]["referenceId"] == butter_id
    assert [ingredient["referencedRecipe"] for ingredient in saved] == [None, None]


def test_linked_recipe_must_exist_and_not_loop(mcp_client: TestClient, api_token: str, unique_user, pantry):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string()})
    dish = tool_data(
        mcp_client, api_token, "create_recipe", {"name": random_string(), "ingredients": [{"recipe": sauce["slug"]}]}
    )

    message = tool_error(
        mcp_client, api_token, "update_recipe", {"recipe": dish["slug"], "ingredients": [{"recipe": "no-such-recipe"}]}
    )
    assert "No recipe has the slug or id 'no-such-recipe'" in message

    for recipe, link in ((sauce, dish), (sauce, sauce)):
        message = tool_error(
            mcp_client, api_token, "update_recipe", {"recipe": recipe["slug"], "ingredients": [{"recipe": link["id"]}]}
        )
        assert "links back to it" in message
    assert tool_data(mcp_client, api_token, "get_recipe", {"recipe": sauce["slug"]}).get("ingredients") == []


# ======================================================================================================================
# Recipe delete


def test_delete_needs_confirm(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe):
    for arguments in ({}, {"confirm": False}):
        message = tool_error(mcp_client, api_token, "delete_recipe", {"recipe": full_recipe["slug"], **arguments})
        assert "Confirmation required" in message
        assert "approve" in message

    get_recipe(api_client, unique_user, full_recipe["slug"])


def test_owner_deletes_with_confirm(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe
):
    result = tool_data(mcp_client, api_token, "delete_recipe", {"recipe": full_recipe["slug"], "confirm": True})

    assert result == {"deleted": True, "id": full_recipe["id"], "name": full_recipe["name"]}
    response = api_client.get(api_routes.recipes_slug(full_recipe["slug"]), headers=unique_user.token)
    assert response.status_code == 404


@pytest.fixture()
def admin_and_owner(session: Session, user_tuple: list[TestUser]) -> Generator[tuple[TestUser, TestUser]]:
    """Two users of one household, the first an admin."""
    admin, owner = user_tuple
    unscoped = get_repositories(session, group_id=None, household_id=None)
    unscoped.users.patch(admin.user_id, {"admin": True})
    try:
        yield admin, owner
    finally:
        unscoped.users.patch(admin.user_id, {"admin": False})


def test_admin_cannot_delete_someone_elses_recipe(
    mcp_client: TestClient, api_client: TestClient, admin_and_owner: tuple[TestUser, TestUser]
):
    admin, owner = admin_and_owner
    slug = post(api_client, owner, api_routes.recipes, {"name": random_string()})
    _, admin_token = create_api_token(api_client, admin, "admin")

    message = tool_error(mcp_client, admin_token, "delete_recipe", {"recipe": slug, "confirm": True})

    assert "Permission denied" in message
    get_recipe(api_client, owner, slug)
    # Through the REST API, the same admin may
    assert api_client.delete(api_routes.recipes_slug(slug), headers=admin.token).status_code == 200


# ======================================================================================================================
# Import and image from URL


def scrape_html(monkeypatch: pytest.MonkeyPatch, html: str) -> None:
    """Serves `html` for any page the scraper fetches, and skips image downloads."""

    async def fetch(url: str) -> FetchResult:
        return FetchResult(html.encode(), 200, url, httpx.Headers(), "utf-8")

    async def get_html(self, url: str) -> str:
        return html

    async def no_request(*args, **kwargs):
        return httpx.Response(200, content=b"")

    monkeypatch.setattr(recipe_scraper_module, "resilient_fetch", fetch)
    for scraper_cls in DEFAULT_SCRAPER_STRATEGIES:
        monkeypatch.setattr(scraper_cls, "get_html", get_html)
    monkeypatch.setattr(AsyncSafeTransport, "handle_async_request", no_request)
    monkeypatch.setattr(RecipeDataService, "scrape_image", lambda *_: None)


def test_import_recipe_from_url(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, monkeypatch: pytest.MonkeyPatch
):
    case = get_recipe_test_cases()[0]
    scrape_html(monkeypatch, case.html_file.read_text())
    api_client.delete(api_routes.recipes_slug(case.expected_slug), headers=unique_user.token)

    result = tool_data(mcp_client, api_token, "import_recipe_from_url", {"url": case.url})

    assert result["slug"] == case.expected_slug
    assert result["url"].endswith(f"/r/{case.expected_slug}")
    assert len(result["instructions"]) >= case.num_steps
    saved = get_recipe(api_client, unique_user, case.expected_slug)
    assert len(saved["recipeIngredient"]) == case.num_ingredients
    assert saved["userId"] == str(unique_user.user_id)
    assert "created this via claude-code" in " ".join(timeline_subjects(api_client, unique_user, saved["id"]))


def test_import_page_without_a_recipe(
    mcp_client: TestClient, api_token: str, unique_user, monkeypatch: pytest.MonkeyPatch
):
    scrape_html(monkeypatch, "<html><body><p>No recipe here.</p></body></html>")
    before = recipe_names(unique_user)

    message = tool_error(mcp_client, api_token, "import_recipe_from_url", {"url": "https://example.com/not-a-recipe"})

    assert "No recipe could be read from https://example.com/not-a-recipe" in message
    assert recipe_names(unique_user) == before


def fake_download(monkeypatch: pytest.MonkeyPatch, content_type: str) -> None:
    async def fetch(url: str, **_: Any) -> FetchResult:
        return FetchResult(b"<html></html>", 200, url, httpx.Headers({"content-type": content_type}), "utf-8")

    monkeypatch.setattr(safehttp, "resilient_fetch", fetch)


def test_image_url_that_is_not_an_image(
    mcp_client: TestClient, api_token: str, full_recipe: dict, monkeypatch: pytest.MonkeyPatch
):
    fake_download(monkeypatch, "text/html")

    message = tool_error(
        mcp_client,
        api_token,
        "set_recipe_image_from_url",
        {"recipe": full_recipe["slug"], "url": "https://example.com/page"},
    )

    assert "isn't an image" in message
    assert "image_url" not in tool_data(mcp_client, api_token, "get_recipe", {"recipe": full_recipe["slug"]})


def test_set_image_from_url(mcp_client: TestClient, api_token: str, full_recipe: dict, monkeypatch: pytest.MonkeyPatch):
    async def scrape_image(self: RecipeDataService, url: str):
        return self.dir_image / "original.webp"

    monkeypatch.setattr(RecipeDataService, "scrape_image", scrape_image)

    result = tool_data(
        mcp_client,
        api_token,
        "set_recipe_image_from_url",
        {"recipe": full_recipe["slug"], "url": "https://example.com/photo.jpg"},
    )

    assert result["image_url"].startswith(f"{BASE_URL}/api/media/recipes/{full_recipe['id']}/images/")


# ======================================================================================================================
# Attribution


def test_created_through_an_oauth_client(mcp_client: TestClient, api_client: TestClient, unique_user: TestUser):
    _, tokens = connect(mcp_client, unique_user, name="Claude")

    result = tool_data(mcp_client, tokens["access_token"], "create_recipe", {"name": random_string()})

    subjects = timeline_subjects(api_client, unique_user, result["id"])
    assert f"{unique_user.full_name} created this via Claude" in subjects
    # The usual "Recipe Created" system event stays
    assert "Recipe Created" in subjects


def test_updated_through_an_api_token(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, full_recipe: dict
):
    tool_data(mcp_client, api_token, "update_recipe", {"recipe": full_recipe["slug"], "description": "After"})

    subjects = timeline_subjects(api_client, unique_user, full_recipe["id"])
    assert f"{unique_user.full_name} updated this via claude-code" in subjects
