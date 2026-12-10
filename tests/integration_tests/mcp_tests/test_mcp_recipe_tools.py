from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import create_api_token, tool_data, tool_error
from tests.utils.oauth import BASE_URL


def post(api_client: TestClient, user: TestUser, route: str, data: dict[str, Any]) -> Any:
    response = api_client.post(route, json=data, headers=user.token)
    assert response.status_code == 201, response.text
    return response.json()


def create_recipe(api_client: TestClient, user: TestUser, name: str, **fields: Any) -> dict:
    slug = post(api_client, user, api_routes.recipes, {"name": name})
    if fields:
        response = api_client.patch(api_routes.recipes_slug(slug), json=fields, headers=user.token)
        assert response.status_code == 200, response.text
    return api_client.get(api_routes.recipes_slug(slug), headers=user.token).json()


def group_slug(api_client: TestClient, user: TestUser) -> str:
    return api_client.get(api_routes.groups_self, headers=user.token).json()["slug"]


@pytest.fixture(scope="module")
def chili_and_pot_pie(api_client: TestClient, unique_user: TestUser) -> tuple[dict, dict, dict]:
    """ "Chicken Chili" tagged "Weeknight" and "Chicken Pot Pie" without it, plus the tag."""
    tag = post(api_client, unique_user, api_routes.organizers_tags, {"name": "Weeknight"})
    chili = create_recipe(api_client, unique_user, f"Chicken Chili {random_string(5)}", tags=[tag])
    pot_pie = create_recipe(api_client, unique_user, f"Chicken Pot Pie {random_string(5)}")
    return chili, pot_pie, tag


def test_search_by_text_and_tag(mcp_client: TestClient, api_token: str, chili_and_pot_pie: tuple[dict, dict, dict]):
    chili, pot_pie, _ = chili_and_pot_pie

    everything = tool_data(mcp_client, api_token, "search_recipes", {"query": "chicken"})
    assert {chili["slug"], pot_pie["slug"]} <= {item["slug"] for item in everything["items"]}

    # The tag is named in another case, as a model is likely to write it
    result = tool_data(mcp_client, api_token, "search_recipes", {"query": "chicken", "tags": ["weeknight"]})
    assert [item["name"] for item in result["items"]] == [chili["name"]]
    assert result["items"][0]["tags"] == ["Weeknight"]


def test_search_by_cookbook(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, chili_and_pot_pie
):
    chili, _, tag = chili_and_pot_pie
    cookbook = post(
        api_client,
        unique_user,
        api_routes.households_cookbooks,
        {"name": f"Weeknights {random_string(5)}", "queryFilterString": f'tags.id IN ["{tag["id"]}"]'},
    )

    result = tool_data(mcp_client, api_token, "search_recipes", {"cookbook": cookbook["slug"]})
    assert [item["slug"] for item in result["items"]] == [chili["slug"]]


def test_search_by_food(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    food = post(api_client, unique_user, api_routes.foods, {"name": f"saffron {random_string(5)}"})
    with_food = create_recipe(
        api_client, unique_user, random_string(), recipeIngredient=[{"quantity": 1, "food": food, "note": ""}]
    )
    create_recipe(api_client, unique_user, random_string())

    result = tool_data(mcp_client, api_token, "search_recipes", {"foods": [food["name"].upper()]})
    assert [item["slug"] for item in result["items"]] == [with_food["slug"]]


def test_search_with_unknown_filter_names_the_lookup_tool(mcp_client: TestClient, api_token: str):
    message = tool_error(mcp_client, api_token, "search_recipes", {"tags": ["no-such-tag"]})
    assert "'no-such-tag'" in message
    assert "list_tags" in message

    message = tool_error(mcp_client, api_token, "search_recipes", {"foods": ["no-such-food"]})
    assert "search_foods" in message


def test_search_paginates_summaries(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    for _ in range(3):
        create_recipe(api_client, unique_user, random_string())
    slug_of_group = group_slug(api_client, unique_user)

    result = tool_data(mcp_client, api_token, "search_recipes", {"per_page": 2})
    assert result["page"] == 1
    assert result["per_page"] == 2
    assert result["total"] >= 3
    assert len(result["items"]) == 2
    for item in result["items"]:
        assert set(item) >= {"id", "slug", "name", "url"}
        assert item["url"] == f"{BASE_URL}/g/{slug_of_group}/r/{item['slug']}"

    second = tool_data(mcp_client, api_token, "search_recipes", {"per_page": 2, "page": 2})
    assert {item["id"] for item in second["items"]}.isdisjoint({item["id"] for item in result["items"]})


def test_search_rejects_more_than_100_per_page(mcp_client: TestClient, api_token: str):
    message = tool_error(mcp_client, api_token, "search_recipes", {"per_page": 101})
    assert "per_page" in message


def test_get_recipe_by_slug(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    butter = post(api_client, unique_user, api_routes.foods, {"name": f"butter {random_string(5)}"})
    tablespoon = post(
        api_client, unique_user, api_routes.units, {"name": f"tablespoon {random_string(5)}", "abbreviation": "tbsp"}
    )
    category = post(api_client, unique_user, api_routes.organizers_categories, {"name": random_string()})
    tool = post(api_client, unique_user, api_routes.organizers_tools, {"name": random_string()})
    recipe = create_recipe(
        api_client,
        unique_user,
        f"Chicken Chili {random_string(5)}",
        description="A weeknight chili.",
        recipeServings=4,
        prepTimeSeconds=600,
        performTime="until thick",
        orgURL="https://example.com/chili",
        recipeIngredient=[
            {"title": "Sauce", "quantity": 2, "unit": tablespoon, "food": butter, "note": "melted"},
            {"quantity": 0, "note": "salt to taste"},
        ],
        recipeInstructions=[
            {"title": "Prep", "text": "Melt the butter."},
            {"text": "Stir it in."},
        ],
        notes=[{"title": "Tip", "text": "Freezes well."}],
        recipeCategory=[category],
        tools=[tool],
        nutrition={"calories": "300", "proteinContent": "20"},
    )

    result = tool_data(mcp_client, api_token, "get_recipe", {"recipe": recipe["slug"]})

    assert result["id"] == recipe["id"]
    assert result["slug"] == recipe["slug"]
    assert result["name"] == recipe["name"]
    assert result["url"] == f"{BASE_URL}/g/{group_slug(api_client, unique_user)}/r/{recipe['slug']}"
    assert result["description"] == "A weeknight chili."
    assert result["servings"] == 4
    assert result["prep_minutes"] == 10
    assert result["cook_time"] == "until thick"
    assert result["source_url"] == "https://example.com/chili"
    assert result["ingredients"][0] == {"title": "Sauce"}
    assert {key: result["ingredients"][1][key] for key in ("quantity", "unit", "food", "note")} == {
        "quantity": 2,
        "unit": tablespoon["name"],
        "food": butter["name"],
        "note": "melted",
    }
    assert result["ingredients"][2]["note"] == "salt to taste"
    assert "food" not in result["ingredients"][2]
    assert result["instructions"] == [{"title": "Prep"}, {"text": "Melt the butter."}, {"text": "Stir it in."}]
    assert result["notes"] == [{"title": "Tip", "text": "Freezes well."}]
    assert result["categories"] == [category["name"]]
    assert result["tools"] == [tool["name"]]
    assert result["nutrition"] == {"calories": "300", "protein_content": "20"}

    # Read by id too
    assert tool_data(mcp_client, api_token, "get_recipe", {"recipe": recipe["id"]})["slug"] == recipe["slug"]


def test_get_recipe_not_found(mcp_client: TestClient, api_token: str):
    message = tool_error(mcp_client, api_token, "get_recipe", {"recipe": "no-such-recipe"})
    assert "No recipe has the slug or id 'no-such-recipe'" in message


def test_get_recipe_from_another_group_is_not_found(
    mcp_client: TestClient, api_client: TestClient, api_token: str, g2_user: TestUser
):
    other = create_recipe(api_client, g2_user, random_string())

    for value in (other["slug"], other["id"]):
        assert "No recipe has the slug or id" in tool_error(mcp_client, api_token, "get_recipe", {"recipe": value})

    # The other group's own token can read it
    _, other_token = create_api_token(api_client, g2_user, "other")
    assert tool_data(mcp_client, other_token, "get_recipe", {"recipe": other["slug"]})["id"] == other["id"]
