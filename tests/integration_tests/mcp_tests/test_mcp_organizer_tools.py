from typing import Any

import pytest
from fastapi.testclient import TestClient

from spork.schema.recipe.recipe_organizers import TagSave
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import tool_data, tool_error
from tests.utils.oauth import BASE_URL


def post(api_client: TestClient, user: TestUser, route: str, data: dict[str, Any]) -> Any:
    response = api_client.post(route, json=data, headers=user.token)
    assert response.status_code == 201, response.text
    return response.json()


def group_slug(api_client: TestClient, user: TestUser) -> str:
    return api_client.get(api_routes.groups_self, headers=user.token).json()["slug"]


@pytest.mark.parametrize(
    ("tool", "route", "filter_name"),
    [
        ("list_tags", api_routes.organizers_tags, "tags"),
        ("list_categories", api_routes.organizers_categories, "categories"),
        ("list_tools", api_routes.organizers_tools, "tools"),
    ],
)
def test_list_organizers(
    mcp_client: TestClient,
    api_client: TestClient,
    api_token: str,
    unique_user: TestUser,
    tool: str,
    route: str,
    filter_name: str,
):
    organizer = post(api_client, unique_user, route, {"name": f"Organizer {random_string()}"})
    field = {"tags": "tags", "categories": "recipeCategory", "tools": "tools"}[filter_name]
    slug = post(api_client, unique_user, api_routes.recipes, {"name": random_string()})
    response = api_client.patch(api_routes.recipes_slug(slug), json={field: [organizer]}, headers=unique_user.token)
    assert response.status_code == 200, response.text

    result = tool_data(mcp_client, api_token, tool, {"per_page": 100})
    listed = {item["id"]: item for item in result["items"]}
    assert listed[organizer["id"]] == {
        "id": organizer["id"],
        "name": organizer["name"],
        "slug": organizer["slug"],
        "url": f"{BASE_URL}/g/{group_slug(api_client, unique_user)}?{filter_name}={organizer['id']}",
        "recipe_count": 1,
    }

    # Filtered by name
    filtered = tool_data(mcp_client, api_token, tool, {"query": organizer["name"]})
    assert [item["id"] for item in filtered["items"]] == [organizer["id"]]


def test_list_organizers_is_scoped_to_the_group(mcp_client: TestClient, api_token: str, g2_user: TestUser):
    other = g2_user.repos.tags.create(TagSave(name=random_string(), group_id=g2_user.group_id))

    result = tool_data(mcp_client, api_token, "list_tags", {"per_page": 100})
    assert str(other.id) not in {item["id"] for item in result["items"]}


def test_list_cookbooks(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    cookbook = post(
        api_client,
        unique_user,
        api_routes.households_cookbooks,
        {"name": f"Cookbook {random_string()}", "description": "Quick dinners"},
    )

    result = tool_data(mcp_client, api_token, "list_cookbooks", {"per_page": 100})
    listed = {item["id"]: item for item in result["items"]}
    assert listed[cookbook["id"]]["name"] == cookbook["name"]
    assert listed[cookbook["id"]]["slug"] == cookbook["slug"]
    assert listed[cookbook["id"]]["description"] == "Quick dinners"
    assert listed[cookbook["id"]]["url"] == (
        f"{BASE_URL}/g/{group_slug(api_client, unique_user)}/cookbooks/{cookbook['slug']}"
    )


def test_search_foods_ranks_the_exact_name_first(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    # Created first so that creation order can't be what puts "garlic" first
    powder = post(api_client, unique_user, api_routes.foods, {"name": "garlic powder"})
    garlic = post(api_client, unique_user, api_routes.foods, {"name": "garlic", "aliases": [{"name": "ajo"}]})
    post(api_client, unique_user, api_routes.foods, {"name": "onion"})

    result = tool_data(mcp_client, api_token, "search_foods", {"query": "garlic"})
    ids = [item["id"] for item in result["items"]]
    assert ids[:2] == [garlic["id"], powder["id"]]
    assert result["total"] == 2
    assert result["items"][0]["aliases"] == ["ajo"]
    assert result["items"][0]["url"].endswith(f"?foods={garlic['id']}")


def test_search_units_matches_abbreviations(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    tablespoon = post(api_client, unique_user, api_routes.units, {"name": "tablespoon", "abbreviation": "tbsp"})
    post(api_client, unique_user, api_routes.units, {"name": "teaspoon", "abbreviation": "tsp"})

    result = tool_data(mcp_client, api_token, "search_units", {"query": "tbsp"})
    assert result["items"][0]["id"] == tablespoon["id"]
    assert result["items"][0]["abbreviation"] == "tbsp"


def test_search_foods_matches_aliases(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    alias = f"scallion{random_string(5)}"
    food = post(
        api_client,
        unique_user,
        api_routes.foods,
        {"name": f"green onion {random_string(5)}", "aliases": [{"name": alias}]},
    )

    result = tool_data(mcp_client, api_token, "search_foods", {"query": alias.upper()})
    assert [item["id"] for item in result["items"]] == [food["id"]]
    assert result["items"][0]["aliases"] == [alias]


def test_search_units_matches_aliases(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    alias = f"tbl{random_string(5)}"
    unit = post(
        api_client, unique_user, api_routes.units, {"name": f"spoon {random_string(5)}", "aliases": [{"name": alias}]}
    )

    result = tool_data(mcp_client, api_token, "search_units", {"query": alias})
    assert [item["id"] for item in result["items"]] == [unit["id"]]


def test_search_foods_needs_a_query(mcp_client: TestClient, api_token: str):
    assert "query" in tool_error(mcp_client, api_token, "search_foods", {"query": ""})
