import json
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
from spork.schema.labels import MultiPurposeLabelOut, MultiPurposeLabelSave
from spork.schema.response.pagination import PaginationQuery
from spork.services.recipe.recipe_data_service import RecipeDataService
from spork.services.scraper.recipe_scraper import DEFAULT_SCRAPER_STRATEGIES
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import call_tool, create_api_token, tool_data, tool_error
from tests.utils.oauth import BASE_URL, connect
from tests.utils.recipe_data import get_recipe_test_cases


def add_label(user: TestUser, name: str) -> MultiPurposeLabelOut:
    return user.repos.group_multi_purpose_labels.create(MultiPurposeLabelSave(name=name, group_id=user.group_id))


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
                {"section": "Prep", "text": "Mince the garlic."},
                {"section": "Cook", "summary": "Sear", "text": "Sear the chicken in butter.", "timer_seconds": 300},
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
        {"id": "s1", "section": "Prep", "text": "Mince the garlic."},
        {"id": "s2", "section": "Cook", "summary": "Sear", "text": "Sear the chicken in butter.", "timer_seconds": 300},
        {"id": "s3", "text": "Add the garlic."},
    ]
    assert result["notes"] == [{"id": "n1", "title": "Leftovers", "text": "Keeps three days."}]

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


def test_sections_are_set_on_the_entry_that_starts_them(mcp_client: TestClient, api_token: str, unique_user, pantry):
    ingredients = [{"section": "Sauce", "quantity": 2, "unit": "tablespoon", "food": "butter"}, {"section": "Empty"}]

    result = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string(), "ingredients": ingredients})

    assert result["ingredients"] == [
        {
            "id": "i1",
            "section": "Sauce",
            "quantity": 2,
            "unit": "tablespoon",
            "food": "butter",
            "display": "2 tablespoons butter",
        },
        {"id": "i2", "section": "Empty"},
    ]


def test_steps_with_only_a_summary(mcp_client: TestClient, api_token: str, unique_user):
    instructions = [{"text": "Mix."}, {"summary": "Rest"}]

    result = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string(), "instructions": instructions})
    assert result["instructions"] == [{"id": "s1", "text": "Mix."}, {"id": "s2", "summary": "Rest"}]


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


def test_new_food_with_a_label(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry):
    label = add_label(unique_user, "Spices")

    result = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"food": "shawarma seasoning"}, {"food": "chicken bouillon"}],
            "new_foods": [{"name": "shawarma seasoning", "label": "spices"}, "chicken bouillon"],
        },
    )

    assert sorted(result["created_foods"]) == ["chicken bouillon", "shawarma seasoning"]
    foods = {
        food.name: food
        for food in unique_user.repos.ingredient_foods.page_all(PaginationQuery(page=1, per_page=-1)).items
    }
    assert foods["shawarma seasoning"].label_id == label.id
    assert foods["chicken bouillon"].label_id is None


def test_new_food_with_an_unknown_label(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry
):
    add_label(unique_user, "Canned Goods")
    name = random_string()

    message = tool_error(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": name,
            "ingredients": [{"food": "tomato paste"}],
            "new_foods": [{"name": "tomato paste", "label": "Canned Good"}],
        },
    )

    assert "The label 'Canned Good' for the new food 'tomato paste' matches no label" in message
    assert "'Canned Goods'" in message
    assert name not in recipe_names(unique_user)
    assert "tomato paste" not in food_names(unique_user)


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
            "ingredients": [{"section": "Base", "quantity": 1, "unit": "cup", "food": "butter"}],
            "instructions": [{"text": "Melt."}],
            "tags": ["one", "two"],
        },
    )


def read(mcp_client: TestClient, token: str, recipe: dict) -> dict:
    return tool_data(mcp_client, token, "get_recipe", {"recipe": recipe["id"]})


def update(mcp_client: TestClient, token: str, recipe: dict, changes: dict) -> dict:
    """update_recipe with the version a fresh get_recipe returns, as an assistant calls it."""
    version = read(mcp_client, token, recipe)["version"]
    return tool_data(mcp_client, token, "update_recipe", {"recipe": recipe["id"], "version": version, **changes})


def update_error(mcp_client: TestClient, token: str, recipe: dict, changes: dict) -> str:
    version = read(mcp_client, token, recipe)["version"]
    return tool_error(mcp_client, token, "update_recipe", {"recipe": recipe["id"], "version": version, **changes})


def without_version(recipe: dict) -> dict:
    return {key: value for key, value in recipe.items() if key != "version"}


def test_update_changes_only_the_fields_sent(mcp_client: TestClient, api_token: str, full_recipe: dict):
    result = update(mcp_client, api_token, full_recipe, {"servings": 6})

    assert without_version(result) == without_version({**full_recipe, "servings": 6, "changes": ["servings: 2 → 6"]})
    assert result["version"] != full_recipe["version"]


def test_update_needs_the_current_version(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe: dict
):
    # The user edits the recipe in Spork after the assistant read it
    response = api_client.patch(
        api_routes.recipes_slug(full_recipe["slug"]), json={"description": "Edited in Spork"}, headers=unique_user.token
    )
    assert response.status_code == 200, response.text

    for version in (full_recipe["version"], "made-up"):
        message = tool_error(
            mcp_client,
            api_token,
            "update_recipe",
            {"recipe": full_recipe["slug"], "version": version, "servings": 9},
        )
        assert "changed since that version was read, so nothing was saved" in message
    tool_error(mcp_client, api_token, "update_recipe", {"recipe": full_recipe["slug"], "servings": 9})

    saved = get_recipe(api_client, unique_user, full_recipe["slug"])
    assert saved["recipeServings"] == 2
    assert saved["description"] == "Edited in Spork"


def test_version_ignores_what_update_recipe_cannot_change(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe: dict
):
    response = api_client.patch(
        api_routes.recipes_slug(full_recipe["slug"]), json={"rating": 4}, headers=unique_user.token
    )
    assert response.status_code == 200, response.text

    assert read(mcp_client, api_token, full_recipe)["version"] == full_recipe["version"]


def test_update_renames(mcp_client: TestClient, api_token: str, full_recipe: dict):
    new_name = f"Renamed {random_string(5)}"

    result = update(mcp_client, api_token, full_recipe, {"name": new_name})

    assert result["name"] == new_name
    assert result["slug"] != full_recipe["slug"]
    assert result["id"] == full_recipe["id"]


def test_update_with_unknown_food_changes_nothing(mcp_client: TestClient, api_token: str, full_recipe: dict):
    message = update_error(
        mcp_client, api_token, full_recipe, {"servings": 9, "ingredients": {"add": [{"food": "dragonfruit"}]}}
    )

    assert "'dragonfruit' matches no food" in message
    assert read(mcp_client, api_token, full_recipe)["servings"] == 2


def test_update_unknown_recipe(mcp_client: TestClient, api_token: str):
    assert "No recipe has the slug or id 'nope'" in tool_error(
        mcp_client, api_token, "update_recipe", {"recipe": "nope", "version": "x", "servings": 1}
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

    message = update_error(
        mcp_client,
        other_token,
        full_recipe,
        {
            "servings": 12,
            "ingredients": {"add": [{"food": "jackfruit"}]},
            "new_foods": ["jackfruit"],
            "tags": {"add": [f"new-{random_string()}"]},
        },
    )

    assert "Permission denied" in message
    saved = get_recipe(api_client, unique_user, full_recipe["slug"])
    assert saved["recipeServings"] == 2
    assert food_names(unique_user) == foods_before


def test_update_to_another_recipes_name_leaves_nothing_behind(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe: dict, pantry
):
    other = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string()})
    new_tag = f"tag-{random_string()}"

    message = update_error(mcp_client, api_token, full_recipe, {"name": other["name"], "tags": {"add": [new_tag]}})

    assert f"A recipe named '{other['name']}' already exists" in message
    assert read(mcp_client, api_token, full_recipe)["name"] == full_recipe["name"]
    # The tag the failed write created is gone again
    assert new_tag not in names(api_client, unique_user, api_routes.organizers_tags)


def test_failed_update_keeps_the_existing_tags_it_adds(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, full_recipe: dict
):
    tag = f"Dinner {random_string(5)}"
    other = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string(), "tags": [tag]})

    message = update_error(mcp_client, api_token, full_recipe, {"name": other["name"], "tags": {"add": [tag]}})

    assert f"A recipe named '{other['name']}' already exists" in message
    # The tag existed before the call, so the failed write leaves it, and the recipes it's on
    assert tag in names(api_client, unique_user, api_routes.organizers_tags)
    assert [saved["name"] for saved in get_recipe(api_client, unique_user, other["slug"])["tags"]] == [tag]
    assert read(mcp_client, api_token, full_recipe)["tags"] == full_recipe["tags"]


def link_step_to_ingredients(api_client: TestClient, user: TestUser, slug: str) -> list[str]:
    """Links the recipe's first step to each of its ingredients, as the recipe editor does. Returns their ids."""
    saved = get_recipe(api_client, user, slug)
    reference_ids = [ingredient["referenceId"] for ingredient in saved["recipeIngredient"]]
    steps = saved["recipeInstructions"]
    steps[0]["ingredientReferences"] = [{"referenceId": reference_id} for reference_id in reference_ids]
    response = api_client.patch(api_routes.recipes_slug(slug), json={"recipeInstructions": steps}, headers=user.token)
    assert response.status_code == 200, response.text
    return reference_ids


def set_step_links(
    api_client: TestClient,
    user: TestUser,
    slug: str,
    ingredients: list[list[int]] | None = None,
    notes: list[list[int]] | None = None,
    timers: list[int | None] | None = None,
) -> dict:
    """
    Links each step to the recipe's ingredients and notes at the given positions, and sets its timer, as the recipe
    editor does. Returns the recipe as saved before the links.
    """
    saved = get_recipe(api_client, user, slug)
    steps = saved["recipeInstructions"]
    for step, positions in zip(steps, ingredients or [], strict=False):
        step["ingredientReferences"] = [{"referenceId": saved["recipeIngredient"][i]["referenceId"]} for i in positions]
    for step, positions in zip(steps, notes or [], strict=False):
        step["noteReferences"] = [{"referenceId": saved["notes"][i]["referenceId"]} for i in positions]
    for step, timer in zip(steps, timers or [], strict=False):
        step["durationSeconds"] = timer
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


@pytest.fixture()
def linked_recipe(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, pantry) -> dict:
    """
    Butter and garlic with substitutions and original text, two steps linked to them and to a note, with timers:
    everything an assistant's edit must not disturb.
    """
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
    saved = get_recipe(api_client, unique_user, created["slug"])
    for ingredient, text in zip(saved["recipeIngredient"], ("1 cup butter, softened", "2 garlic cloves"), strict=True):
        ingredient["originalText"] = text
        ingredient["substitutions"] = [{"note": "something else"}]
    response = api_client.patch(
        api_routes.recipes_slug(created["slug"]),
        json={"recipeIngredient": saved["recipeIngredient"]},
        headers=unique_user.token,
    )
    assert response.status_code == 200, response.text
    set_step_links(api_client, unique_user, created["slug"], ingredients=[[0], [1]], notes=[[0]], timers=[600, None])

    saved = get_recipe(api_client, unique_user, created["slug"])
    return {
        **created,
        "butter_id": saved["recipeIngredient"][0]["referenceId"],
        "garlic_id": saved["recipeIngredient"][1]["referenceId"],
        "note_id": saved["notes"][0]["referenceId"],
        "saved": saved,
    }


def test_entries_a_change_does_not_name_keep_everything(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, linked_recipe: dict
):
    update(mcp_client, api_token, linked_recipe, {"ingredients": {"update": [{"id": "i2", "quantity": 3}]}})

    saved = get_recipe(api_client, unique_user, linked_recipe["slug"])
    butter, garlic = saved["recipeIngredient"]
    assert butter == linked_recipe["saved"]["recipeIngredient"][0]
    assert garlic["quantity"] == 3
    assert garlic["referenceId"] == linked_recipe["garlic_id"]
    assert [substitution["note"] for substitution in garlic["substitutions"]] == ["something else"]
    # The quantity changed, so the original text no longer describes it
    assert not garlic["originalText"]
    assert all_step_links(api_client, unique_user, linked_recipe["slug"]) == [
        ([linked_recipe["butter_id"]], [linked_recipe["note_id"]]),
        ([linked_recipe["garlic_id"]], []),
    ]
    assert [step["durationSeconds"] for step in saved["recipeInstructions"]] == [600, None]


def test_update_sets_and_clears_ingredient_fields(mcp_client: TestClient, api_token: str, full_recipe: dict):
    result = update(
        mcp_client,
        api_token,
        full_recipe,
        {
            "ingredients": {
                "update": [{"id": "i1", "quantity": 3, "unit": "tablespoon", "note": "soft", "section": None}]
            }
        },
    )
    assert result["ingredients"] == [
        {
            "id": "i1",
            "quantity": 3,
            "unit": "tablespoon",
            "food": "butter",
            "note": "soft",
            "display": "3 tablespoons butter soft",
        }
    ]

    result = update(mcp_client, api_token, full_recipe, {"ingredients": {"update": [{"id": "i1", "note": None}]}})
    assert "note" not in result["ingredients"][0]

    message = update_error(
        mcp_client,
        api_token,
        full_recipe,
        {"ingredients": {"update": [{"id": "i1", "quantity": None, "unit": None, "food": None}]}},
    )
    assert "Ingredient i1 would have nothing left. Remove it instead." in message


def test_add_remove_and_reorder_ingredients(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, linked_recipe: dict
):
    result = update(
        mcp_client,
        api_token,
        linked_recipe,
        {
            "ingredients": {
                "remove": ["i1"],
                "add": [
                    {"note": "salt to taste", "after": "i2"},
                    {"section": "Topping", "food": "butter", "after": "start"},
                ],
            }
        },
    )
    assert [(i.get("section"), i.get("food"), i.get("note")) for i in result["ingredients"]] == [
        ("Topping", "butter", None),
        (None, "garlic", None),
        (None, None, "salt to taste"),
    ]
    # The removed ingredient's step link goes; the others stay on their own steps
    assert all_step_links(api_client, unique_user, linked_recipe["slug"]) == [
        ([], [linked_recipe["note_id"]]),
        ([linked_recipe["garlic_id"]], []),
    ]

    result = update(mcp_client, api_token, linked_recipe, {"ingredients": {"order": ["i3", "i2", "i1"]}})
    assert [i.get("note") or i.get("food") for i in result["ingredients"]] == ["salt to taste", "garlic", "butter"]
    saved = get_recipe(api_client, unique_user, linked_recipe["slug"])
    assert saved["recipeIngredient"][1]["referenceId"] == linked_recipe["garlic_id"]
    assert all_step_links(api_client, unique_user, linked_recipe["slug"])[1] == ([linked_recipe["garlic_id"]], [])


def test_sections_survive_removing_the_entry_that_starts_them(
    mcp_client: TestClient, api_token: str, unique_user, pantry
):
    recipe = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [
                {"section": "Sauce", "quantity": 2, "unit": "tablespoon", "food": "butter"},
                {"quantity": 3, "food": "garlic"},
                {"quantity": 1, "unit": "cup", "food": "butter"},
            ],
            "instructions": [
                {"section": "Sauce", "text": "Melt the butter."},
                {"text": "Add the garlic."},
                {"section": "Serve", "text": "Plate it."},
            ],
        },
    )

    # The next entry of each section takes over its heading
    result = update(
        mcp_client, api_token, recipe, {"ingredients": {"remove": ["i1"]}, "instructions": {"remove": ["s1"]}}
    )
    assert [(i.get("section"), i.get("food")) for i in result["ingredients"]] == [("Sauce", "garlic"), (None, "butter")]
    assert [(s.get("section"), s["text"]) for s in result["instructions"]] == [
        ("Sauce", "Add the garlic."),
        ("Serve", "Plate it."),
    ]
    assert result.get("warnings", []) == []

    # A section left with no entry loses its heading, and the result says so
    result = update(mcp_client, api_token, recipe, {"instructions": {"remove": ["s1"]}})
    assert [(s.get("section"), s["text"]) for s in result["instructions"]] == [("Serve", "Plate it.")]
    assert result["warnings"] == [
        "The section 'Sauce' was removed with step s1, since no step of it is left to carry the heading. To keep it, "
        "set its section on the step that should start it."
    ]

    # Reordering moves a heading with its entry, and the result says so
    result = update(mcp_client, api_token, recipe, {"ingredients": {"order": ["i2", "i1"]}})
    assert [(i.get("section"), i.get("food")) for i in result["ingredients"]] == [(None, "butter"), ("Sauce", "garlic")]
    assert result["warnings"] == [
        "The section 'Sauce' moved with ingredient i1, which starts it. If the section should stay where it was, set "
        "it on the entry that should start it and clear it from this one."
    ]

    # Headings set by the same call that reorders are where the call meant them, so nothing warns
    result = update(
        mcp_client,
        api_token,
        recipe,
        {
            "ingredients": {
                "update": [{"id": "i1", "section": "Base"}, {"id": "i2", "section": "Garlic"}],
                "order": ["i2", "i1"],
            }
        },
    )
    assert [(i.get("section"), i.get("food")) for i in result["ingredients"]] == [
        ("Garlic", "garlic"),
        ("Base", "butter"),
    ]
    assert result["warnings"] == []


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"ingredients": {"update": [{"id": "i9", "quantity": 1}]}}, "no ingredient with the id 'i9'"),
        ({"ingredients": {"remove": ["s1"]}}, "no ingredient with the id 's1'"),
        ({"instructions": {"update": [{"id": "s1", "text": "x"}], "remove": ["s1"]}}, "both updated and removed"),
        ({"notes": {"order": []}}, "leaves out 'n1'"),
        ({"tags": {"remove": ["not-a-tag"]}}, "The recipe has no tag named 'not-a-tag'"),
    ],
)
def test_wrong_ids_change_nothing(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, linked_recipe: dict, changes, message
):
    assert message in update_error(mcp_client, api_token, linked_recipe, {"servings": 9, **changes})
    assert get_recipe(api_client, unique_user, linked_recipe["slug"]) == linked_recipe["saved"]


def test_edit_steps_by_id(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, linked_recipe: dict
):
    butter_id, garlic_id, note_id = (linked_recipe[key] for key in ("butter_id", "garlic_id", "note_id"))

    # Text edited without the timer: the timer stays, and the result says it may be wrong now
    result = update(
        mcp_client,
        api_token,
        linked_recipe,
        {"instructions": {"update": [{"id": "s1", "text": "Melt it for 20 minutes."}]}},
    )
    assert result["instructions"][0] == {"id": "s1", "text": "Melt it for 20 minutes.", "timer_seconds": 600}
    assert result["warnings"] == [
        "Step s1's text changed but its 600-second timer didn't. If the step's time changed, update timer_seconds too."
    ]
    assert all_step_links(api_client, unique_user, linked_recipe["slug"]) == [
        ([butter_id], [note_id]),
        ([garlic_id], []),
    ]

    result = update(
        mcp_client, api_token, linked_recipe, {"instructions": {"update": [{"id": "s1", "timer_seconds": 1200}]}}
    )
    assert result["instructions"][0]["timer_seconds"] == 1200
    assert "warnings" not in result or result["warnings"] == []

    # A new title, or the same text sent back, leaves the step's time as it was: no warning
    result = update(
        mcp_client,
        api_token,
        linked_recipe,
        {"instructions": {"update": [{"id": "s1", "summary": "Melt", "text": " Melt it for 20 minutes. "}]}},
    )
    assert result["instructions"][0]["summary"] == "Melt"
    assert result["warnings"] == []

    # One step removed and another added: the step that stays keeps its own links, and the new one has none
    result = update(
        mcp_client,
        api_token,
        linked_recipe,
        {"instructions": {"remove": ["s1"], "add": [{"text": "Serve.", "after": "s2"}]}},
    )
    assert [step["text"] for step in result["instructions"]] == ["Add the garlic.", "Serve."]
    assert all_step_links(api_client, unique_user, linked_recipe["slug"]) == [([garlic_id], []), ([], [])]


def test_edit_notes_by_id(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user, linked_recipe: dict
):
    note_id = linked_recipe["note_id"]

    result = update(
        mcp_client,
        api_token,
        linked_recipe,
        {"notes": {"update": [{"id": "n1", "text": "Use unsalted."}], "add": [{"title": "", "text": "Serve warm."}]}},
    )
    assert result["notes"] == [
        {"id": "n1", "title": "Butter", "text": "Use unsalted."},
        {"id": "n2", "title": "", "text": "Serve warm."},
    ]
    saved = get_recipe(api_client, unique_user, linked_recipe["slug"])
    assert saved["notes"][0]["referenceId"] == note_id
    assert all_step_links(api_client, unique_user, linked_recipe["slug"])[0][1] == [note_id]

    update(mcp_client, api_token, linked_recipe, {"notes": {"remove": ["n1"]}})
    assert all_step_links(api_client, unique_user, linked_recipe["slug"])[0][1] == []


def test_organizers_are_added_and_removed_by_name(mcp_client: TestClient, api_token: str, full_recipe: dict):
    result = update(mcp_client, api_token, full_recipe, {"tags": {"add": ["three", "ONE"], "remove": ["Two"]}})

    assert result["tags"] == ["one", "three"]


def test_nutrition_changes_only_the_values_sent(mcp_client: TestClient, api_token: str, full_recipe: dict):
    update(mcp_client, api_token, full_recipe, {"nutrition": {"calories": "450", "protein_content": "20 g"}})

    result = update(mcp_client, api_token, full_recipe, {"nutrition": {"protein_content": "25 g"}})

    assert result["nutrition"]["calories"] == "450"
    assert result["nutrition"]["protein_content"] == "25 g"


def test_linked_recipes(mcp_client: TestClient, api_token: str, unique_user, pantry):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": f"Sauce {random_string(5)}"})
    created = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [{"food": "garlic"}, {"quantity": 1, "unit": "cup", "recipe": sauce["slug"]}],
        },
    )
    sauce_ref = {key: sauce[key] for key in ("id", "name", "slug", "url")}
    assert created["ingredients"][1]["recipe"] == sauce_ref

    # Its quantity changed and its position moved, the ingredient keeps its link
    kept = update(
        mcp_client,
        api_token,
        created,
        {"ingredients": {"update": [{"id": "i2", "quantity": 2}], "order": ["i2", "i1"]}},
    )
    assert kept["ingredients"][0]["recipe"] == sauce_ref
    assert kept["ingredients"][0]["quantity"] == 2
    assert "recipe" not in kept["ingredients"][1]

    # Sent as null, it's removed
    removed = update(mcp_client, api_token, created, {"ingredients": {"update": [{"id": "i1", "recipe": None}]}})
    assert "recipe" not in removed["ingredients"][0]


def test_create_a_copy_from_get_recipes_lists(mcp_client: TestClient, api_token: str, unique_user, pantry):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": f"Sauce {random_string(5)}"})
    source = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": [
                {"section": "Base", "quantity": 1, "unit": "cup", "food": "butter", "note": "soft"},
                {"quantity": 1, "recipe": sauce["slug"]},
            ],
            "instructions": [{"section": "Cook", "summary": "Melt", "text": "Melt the butter.", "timer_seconds": 60}],
            "notes": [{"title": "Storage", "text": "Keeps a week."}],
        },
    )

    # As an assistant copies a recipe: get_recipe's lists, ids and all, sent back unchanged
    copy = tool_data(
        mcp_client,
        api_token,
        "create_recipe",
        {
            "name": random_string(),
            "ingredients": source["ingredients"],
            "instructions": source["instructions"],
            "notes": source["notes"],
        },
    )

    assert copy["id"] != source["id"]
    for field in ("ingredients", "instructions", "notes"):
        assert copy[field] == source[field]


def test_linked_recipe_must_exist_and_not_loop(mcp_client: TestClient, api_token: str, unique_user, pantry):
    sauce = tool_data(mcp_client, api_token, "create_recipe", {"name": random_string()})
    dish = tool_data(
        mcp_client, api_token, "create_recipe", {"name": random_string(), "ingredients": [{"recipe": sauce["slug"]}]}
    )

    message = update_error(mcp_client, api_token, dish, {"ingredients": {"add": [{"recipe": "no-such-recipe"}]}})
    assert "No recipe has the slug or id 'no-such-recipe'" in message

    for recipe, link in ((sauce, dish), (sauce, sauce)):
        message = update_error(mcp_client, api_token, recipe, {"ingredients": {"add": [{"recipe": link["id"]}]}})
        assert "links back to it" in message
    assert read(mcp_client, api_token, sauce).get("ingredients") == []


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
    assert "ingredients aren't linked to foods" in result["warnings"][0]
    saved = get_recipe(api_client, unique_user, case.expected_slug)
    assert len(saved["recipeIngredient"]) == case.num_ingredients
    assert saved["userId"] == str(unique_user.user_id)
    assert "created this via claude-code" in " ".join(timeline_subjects(api_client, unique_user, saved["id"]))


def recipe_page(name: str, ingredients: list[str], steps: list[str]) -> str:
    """A recipe page with schema.org data, as recipe sites publish."""
    data = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": name,
        "recipeIngredient": ingredients,
        "recipeInstructions": [{"@type": "HowToStep", "text": text} for text in steps],
    }
    return f'<html><head><script type="application/ld+json">{json.dumps(data)}</script></head><body></body></html>'


def test_import_links_lines_that_match_exactly(
    mcp_client: TestClient,
    api_client: TestClient,
    api_token: str,
    unique_user,
    pantry,
    monkeypatch: pytest.MonkeyPatch,
):
    post(api_client, unique_user, api_routes.foods, {"name": "scallion", "pluralName": "scallions"})
    lines = [
        "2 tablespoons butter, softened",
        "2 unit Scallions",
        "1 cup chicken breasts",
        "For the sauce:",
        "3 cloves garlic",
        "1 Shawarma Spice Blend",
        "1 tablespoon butter or garlic",
    ]
    scrape_html(monkeypatch, recipe_page(f"Turkey Bowls {random_string(5)}", lines, ["Cook it all."]))

    result = tool_data(
        mcp_client, api_token, "import_recipe_from_url", {"url": f"https://example.com/{random_string()}"}
    )

    # The meal kit's 'unit' isn't a unit; a unit Spork lacks ('cloves') or a food it lacks leaves the line as text
    assert [(i.get("quantity"), i.get("unit"), i.get("food"), i.get("note")) for i in result["ingredients"]] == [
        (2, "tablespoon", "butter", "softened"),
        (2, None, "scallion", None),
        (1, "cup", "chicken breast", None),
        (None, None, None, "For the sauce:"),
        (None, None, None, "3 cloves garlic"),
        (None, None, None, "1 Shawarma Spice Blend"),
        (None, None, None, "1 tablespoon butter or garlic"),
    ]
    warning = result["warnings"][0]
    assert warning.startswith("3 of 6 ingredients aren't linked to foods (i5, i6, i7)")
    assert 'i5 "3 cloves garlic" reads as quantity 3, unit "cloves" (no such unit), food "garlic"' in warning
    assert 'i6 "1 Shawarma Spice Blend" reads as quantity 1, food "Shawarma Spice Blend" (no such food)' in warning
    # A line with alternatives is the user's choice
    assert 'i7 "1 tablespoon butter or garlic" reads as' in warning and "with alternatives" in warning
    saved = get_recipe(api_client, unique_user, result["slug"])
    assert saved["recipeIngredient"][0]["originalText"] == "2 tablespoons butter, softened"


def test_import_refuses_a_page_already_saved(
    mcp_client: TestClient, api_token: str, unique_user, monkeypatch: pytest.MonkeyPatch
):
    url = f"https://example.com/{random_string()}"
    scrape_html(monkeypatch, recipe_page(f"Turkey Bowls {random_string(5)}", ["1 lemon"], ["Squeeze it."]))
    first = tool_data(mcp_client, api_token, "import_recipe_from_url", {"url": url})
    before = recipe_names(unique_user)

    # A trailing slash is the same page
    message = tool_error(mcp_client, api_token, "import_recipe_from_url", {"url": f"{url}/"})

    assert f"'{first['name']}' was already saved from {url}/ ({first['url']}), so nothing was imported" in message
    assert "allow_duplicate: true" in message
    assert recipe_names(unique_user) == before

    second = tool_data(mcp_client, api_token, "import_recipe_from_url", {"url": url, "allow_duplicate": True})
    assert second["id"] != first["id"]


def test_import_page_without_a_recipe(
    mcp_client: TestClient, api_token: str, unique_user, monkeypatch: pytest.MonkeyPatch
):
    scrape_html(monkeypatch, "<html><body><p>No recipe here.</p></body></html>")
    before = recipe_names(unique_user)

    message = tool_error(mcp_client, api_token, "import_recipe_from_url", {"url": "https://example.com/not-a-recipe"})

    assert "No recipe could be read from https://example.com/not-a-recipe" in message
    assert recipe_names(unique_user) == before


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://127.0.0.1:9/recipe", "points at a private or local network address"),
        ("http://10.0.0.1/recipe", "points at a private or local network address"),
        ("https://nonexistent.invalid/recipe", "couldn't find the site at https://nonexistent.invalid/recipe"),
    ],
)
@pytest.mark.parametrize("tool", ["import_recipe_from_url", "set_recipe_image_from_url"])
def test_urls_spork_cannot_fetch_say_why(
    mcp_client: TestClient, api_token: str, unique_user, full_recipe: dict, tool: str, url: str, expected: str
):
    before = recipe_names(unique_user)
    arguments = {"url": url} if tool == "import_recipe_from_url" else {"recipe": full_recipe["slug"], "url": url}

    assert expected in tool_error(mcp_client, api_token, tool, arguments)
    assert recipe_names(unique_user) == before


def test_import_of_a_page_too_large(
    mcp_client: TestClient, api_token: str, unique_user, monkeypatch: pytest.MonkeyPatch
):
    async def fetch(url: str, **_: Any) -> FetchResult:
        raise safehttp.ResponseTooLargeError("response body exceeds 1 bytes")

    monkeypatch.setattr(recipe_scraper_module, "resilient_fetch", fetch)

    message = tool_error(mcp_client, api_token, "import_recipe_from_url", {"url": "https://example.com/huge"})
    assert "The page at https://example.com/huge is too large for Spork to read." in message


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
    update(mcp_client, api_token, full_recipe, {"description": "After"})

    subjects = timeline_subjects(api_client, unique_user, full_recipe["id"])
    assert f"{unique_user.full_name} updated this via claude-code" in subjects


def test_update_lists_what_changed_and_its_result_is_current(
    mcp_client: TestClient, api_token: str, linked_recipe: dict
):
    result = update(
        mcp_client,
        api_token,
        linked_recipe,
        {
            "servings": 3,
            "ingredients": {
                "update": [{"id": "i1", "quantity": 2}],
                "add": [{"after": "start", "note": "salt to taste"}],
            },
            "instructions": {"update": [{"id": "s2", "summary": "Garlic"}]},
            "tags": {"add": ["Quick"]},
        },
    )

    assert result["changes"] == [
        "servings: none → 3",
        'tags: added "Quick"',
        'ingredient i1 added: "salt to taste"',
        'ingredient i1, now i2: "1 cup butter" → "2 cups butter"',
        'step s2: summary none → "Garlic"',
    ]

    # The result's version and ids are the recipe's current ones: a next change needs no new read
    chained = tool_data(
        mcp_client,
        api_token,
        "update_recipe",
        {
            "recipe": linked_recipe["id"],
            "version": result["version"],
            "ingredients": {"remove": ["i1"]},
        },
    )
    assert chained["changes"] == ['ingredient i1 removed: "salt to taste"']
