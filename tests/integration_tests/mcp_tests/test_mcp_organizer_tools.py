from typing import Any

import pytest
from fastapi.testclient import TestClient

from spork.mcp_server.ingredients import NameResolver
from spork.schema.labels import MultiPurposeLabelOut, MultiPurposeLabelSave
from spork.schema.recipe.recipe_organizers import TagSave
from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import tool_data, tool_error
from tests.utils.oauth import BASE_URL


def add_label(user: TestUser, name: str) -> MultiPurposeLabelOut:
    return user.repos.group_multi_purpose_labels.create(MultiPurposeLabelSave(name=name, group_id=user.group_id))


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


def matches(result: dict[str, Any], index: int = 0) -> dict[str, Any]:
    """The matches for the `index`th searched name."""
    return result["results"][index]


def test_search_foods_ranks_the_exact_name_first(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    # Created first so that creation order can't be what puts "garlic" first
    powder = post(api_client, unique_user, api_routes.foods, {"name": "garlic powder"})
    garlic = post(api_client, unique_user, api_routes.foods, {"name": "garlic", "aliases": [{"name": "ajo"}]})
    post(api_client, unique_user, api_routes.foods, {"name": "onion"})

    found = matches(tool_data(mcp_client, api_token, "search_foods", {"names": ["garlic"]}))
    assert found["query"] == "garlic"
    assert found["exact"] is True
    assert [item["id"] for item in found["items"]][:2] == [garlic["id"], powder["id"]]
    assert found["total"] == 2
    assert found["items"][0]["aliases"] == ["ajo"]
    assert found["items"][0]["url"].endswith(f"?foods={garlic['id']}")


def test_search_foods_takes_many_names(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    suffix = random_string(5)
    cumin = post(api_client, unique_user, api_routes.foods, {"name": f"cumin{suffix}"})
    lemon = post(api_client, unique_user, api_routes.foods, {"name": f"lemon{suffix}"})
    post(api_client, unique_user, api_routes.foods, {"name": f"lemon{suffix} zest"})
    queries = [f"lemon{suffix}", f"cumin{suffix}", f"saffron{suffix}"]

    result = tool_data(mcp_client, api_token, "search_foods", {"names": queries, "limit": 1})

    assert [found["query"] for found in result["results"]] == queries
    assert [item["id"] for item in matches(result, 0)["items"]] == [lemon["id"]]
    assert matches(result, 0)["total"] == 2
    assert [item["id"] for item in matches(result, 1)["items"]] == [cumin["id"]]
    assert matches(result, 2) == {"query": queries[2], "exact": False, "total": 0, "items": []}


def test_search_foods_marks_inexact_matches(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    name = f"basil {random_string(5)}"
    post(api_client, unique_user, api_routes.foods, {"name": f"{name} leaves"})

    found = matches(tool_data(mcp_client, api_token, "search_foods", {"names": [name]}))
    assert found["total"] == 1
    assert found["exact"] is False


def test_search_units_matches_abbreviations(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    tablespoon = post(api_client, unique_user, api_routes.units, {"name": "tablespoon", "abbreviation": "tbsp"})
    teaspoon = post(api_client, unique_user, api_routes.units, {"name": "teaspoon", "abbreviation": "tsp"})

    result = tool_data(mcp_client, api_token, "search_units", {"names": ["tbsp", "TSP"]})
    assert matches(result, 0)["items"][0]["id"] == tablespoon["id"]
    assert matches(result, 0)["items"][0]["abbreviation"] == "tbsp"
    assert matches(result, 0)["exact"] is True
    assert matches(result, 1)["items"][0]["id"] == teaspoon["id"]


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

    found = matches(tool_data(mcp_client, api_token, "search_foods", {"names": [alias.upper()]}))
    assert [item["id"] for item in found["items"]] == [food["id"]]
    assert found["items"][0]["aliases"] == [alias]
    assert found["exact"] is True


def test_search_units_matches_aliases(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    alias = f"tbl{random_string(5)}"
    unit = post(
        api_client, unique_user, api_routes.units, {"name": f"spoon {random_string(5)}", "aliases": [{"name": alias}]}
    )

    found = matches(tool_data(mcp_client, api_token, "search_units", {"names": [alias]}))
    assert [item["id"] for item in found["items"]] == [unit["id"]]


def test_search_foods_marks_the_food_a_write_links_as_exact(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    # Two foods share a name once normalized: one as an alias, the other as its name. A write links the name to
    # one of them, and search must put that one first as the exact match, whichever is the closer spelling.
    name = f"scallion{random_string(5)}"
    aliased = post(
        api_client,
        unique_user,
        api_routes.foods,
        {"name": f"green onion {random_string(5)}", "aliases": [{"name": name}]},
    )
    named = post(api_client, unique_user, api_routes.foods, {"name": name})
    linked = NameResolver(unique_user.repos).resolve([name], []).food(name)
    assert linked is not None

    found = matches(tool_data(mcp_client, api_token, "search_foods", {"names": [name]}))
    assert found["exact"] is True
    assert found["items"][0]["id"] == str(linked.id)
    assert {item["id"] for item in found["items"]} == {aliased["id"], named["id"]}
    assert found["total"] == 2


def test_search_units_marks_the_unit_a_write_links_as_exact(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    # 't' and 'T' are the same once normalized, so a write links either to one unit
    suffix = random_string(5)
    tablespoon = post(
        api_client, unique_user, api_routes.units, {"name": f"tablespoon{suffix}", "abbreviation": f"T{suffix}"}
    )
    teaspoon = post(
        api_client, unique_user, api_routes.units, {"name": f"teaspoon{suffix}", "abbreviation": f"t{suffix}"}
    )
    linked = NameResolver(unique_user.repos).resolve([], [f"T{suffix}"]).unit(f"T{suffix}")
    assert linked is not None

    for query in (f"t{suffix}", f"T{suffix}"):
        found = matches(tool_data(mcp_client, api_token, "search_units", {"names": [query]}))
        assert found["exact"] is True
        assert found["items"][0]["id"] == str(linked.id)
        assert {item["id"] for item in found["items"]} == {teaspoon["id"], tablespoon["id"]}
        assert found["total"] == 2


@pytest.mark.parametrize("names", [[], [""]])
def test_search_foods_needs_names(mcp_client: TestClient, api_token: str, names: list[str]):
    assert "names" in tool_error(mcp_client, api_token, "search_foods", {"names": names})


def test_list_labels(mcp_client: TestClient, api_token: str, unique_user: TestUser):
    suffix = random_string(5)
    spices = add_label(unique_user, f"Spices{suffix}")
    add_label(unique_user, f"Produce{suffix}")

    result = tool_data(mcp_client, api_token, "list_labels", {"query": f"spices{suffix}"})
    assert result["total"] == 1
    assert result["items"] == [{"id": str(spices.id), "name": f"Spices{suffix}"}]
