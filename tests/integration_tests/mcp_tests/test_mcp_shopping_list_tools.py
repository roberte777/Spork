from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import tool_data, tool_error
from tests.utils.oauth import BASE_URL


def post(api_client: TestClient, user: TestUser, route: str, data: dict[str, Any]) -> Any:
    response = api_client.post(route, json=data, headers=user.token)
    assert response.status_code in (200, 201), response.text
    return response.json()


def create_list(api_client: TestClient, user: TestUser) -> dict:
    return post(api_client, user, api_routes.households_shopping_lists, {"name": random_string()})


def add_item(api_client: TestClient, user: TestUser, list_id: str, **fields: Any) -> dict:
    created = post(api_client, user, api_routes.households_shopping_items, {"shoppingListId": list_id, **fields})
    return created["createdItems"][0]


def test_list_shopping_lists(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    shopping_list = create_list(api_client, unique_user)

    result = tool_data(mcp_client, api_token, "list_shopping_lists", {"per_page": 100})
    assert {
        "id": shopping_list["id"],
        "name": shopping_list["name"],
        "url": f"{BASE_URL}/shopping-list/{shopping_list['id']}",
    } in result["items"]
    assert result["page"] == 1
    assert result["total"] >= 1


def test_get_shopping_list_returns_every_item(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    shopping_list = create_list(api_client, unique_user)
    label = post(api_client, unique_user, api_routes.groups_labels, {"name": f"Produce {random_string(5)}"})
    food = post(api_client, unique_user, api_routes.foods, {"name": f"rice {random_string(5)}"})
    unit = post(api_client, unique_user, api_routes.units, {"name": f"cup {random_string(5)}"})

    towels = add_item(api_client, unique_user, shopping_list["id"], note="paper towels", quantity=1)
    rice = add_item(
        api_client,
        unique_user,
        shopping_list["id"],
        quantity=2,
        foodId=food["id"],
        unitId=unit["id"],
        labelId=label["id"],
        checked=True,
    )

    result = tool_data(mcp_client, api_token, "get_shopping_list", {"shopping_list_id": shopping_list["id"]})

    assert result["id"] == shopping_list["id"]
    assert result["name"] == shopping_list["name"]
    items = {item["id"]: item for item in result["items"]}
    assert items.keys() == {towels["id"], rice["id"]}
    assert items[towels["id"]]["checked"] is False
    assert items[towels["id"]]["note"] == "paper towels"
    assert "food" not in items[towels["id"]]
    assert items[rice["id"]]["checked"] is True
    assert items[rice["id"]]["quantity"] == 2
    assert items[rice["id"]]["food"] == food["name"]
    assert items[rice["id"]]["unit"] == unit["name"]
    assert items[rice["id"]]["label"] == label["name"]


def test_another_households_list_is_not_found(
    mcp_client: TestClient, api_client: TestClient, api_token: str, h2_user: TestUser, g2_user: TestUser
):
    for owner in (h2_user, g2_user):
        other = create_list(api_client, owner)

        message = tool_error(mcp_client, api_token, "get_shopping_list", {"shopping_list_id": other["id"]})
        assert f"No shopping list has the id '{other['id']}'" in message

        listed = tool_data(mcp_client, api_token, "list_shopping_lists", {"per_page": 100})
        assert other["id"] not in {item["id"] for item in listed["items"]}


# ======================================================================================================================
# Changing lists


def get_list(api_client: TestClient, user: TestUser, list_id: str) -> dict:
    response = api_client.get(api_routes.households_shopping_lists_item_id(list_id), headers=user.token)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture(scope="module")
def pantry(api_client: TestClient, unique_user: TestUser) -> dict[str, dict]:
    """Foods and units with distinct names, so they match only themselves in the module's group."""
    return {
        "rice": post(api_client, unique_user, api_routes.foods, {"name": "jasmine rice"}),
        "cup": post(api_client, unique_user, api_routes.units, {"name": "cup", "pluralName": "cups"}),
    }


def test_add_a_free_text_item(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    shopping_list = create_list(api_client, unique_user)

    result = tool_data(
        mcp_client,
        api_token,
        "add_shopping_list_items",
        {"shopping_list_id": shopping_list["id"], "items": [{"note": "paper towels"}]},
    )

    assert [item["note"] for item in result["items"]] == ["paper towels"]
    assert [item["note"] for item in get_list(api_client, unique_user, shopping_list["id"])["listItems"]] == [
        "paper towels"
    ]


def test_add_items_matches_foods_and_merges(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, pantry
):
    shopping_list = create_list(api_client, unique_user)
    arguments = {
        "shopping_list_id": shopping_list["id"],
        "items": [{"quantity": 1, "unit": "cups", "food": "Jasmine Rice"}],
    }

    tool_data(mcp_client, api_token, "add_shopping_list_items", arguments)
    result = tool_data(mcp_client, api_token, "add_shopping_list_items", arguments)

    [rice] = result["items"]
    assert rice["food"] == "jasmine rice"
    assert rice["unit"] == "cup"
    assert rice["quantity"] == 2


def test_add_an_unknown_food(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, pantry
):
    shopping_list = create_list(api_client, unique_user)
    foods_before = api_client.get(api_routes.foods, params={"perPage": -1}, headers=unique_user.token).json()["total"]

    message = tool_error(
        mcp_client,
        api_token,
        "add_shopping_list_items",
        {
            "shopping_list_id": shopping_list["id"],
            "items": [{"note": "paper towels"}, {"quantity": 1, "food": "jasmine tea"}],
        },
    )

    assert "'jasmine tea' matches no food" in message
    assert "'jasmine rice'" in message
    assert "new_foods" not in message
    assert get_list(api_client, unique_user, shopping_list["id"])["listItems"] == []
    after = api_client.get(api_routes.foods, params={"perPage": -1}, headers=unique_user.token).json()["total"]
    assert after == foods_before


def test_new_foods_are_not_accepted(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user):
    shopping_list = create_list(api_client, unique_user)

    tool_error(
        mcp_client,
        api_token,
        "add_shopping_list_items",
        {"shopping_list_id": shopping_list["id"], "items": [{"food": "kimchi"}], "new_foods": ["kimchi"]},
    )


def test_add_a_doubled_recipe(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, pantry
):
    shopping_list = create_list(api_client, unique_user)
    slug = post(api_client, unique_user, api_routes.recipes, {"name": random_string()})
    response = api_client.patch(
        api_routes.recipes_slug(slug),
        json={"recipeIngredient": [{"quantity": 1, "unit": pantry["cup"], "food": pantry["rice"], "note": ""}]},
        headers=unique_user.token,
    )
    assert response.status_code == 200, response.text

    result = tool_data(
        mcp_client,
        api_token,
        "add_recipe_to_shopping_list",
        {"shopping_list_id": shopping_list["id"], "recipe": slug, "scale": 2},
    )

    [rice] = result["items"]
    assert (rice["quantity"], rice["unit"], rice["food"]) == (2, "cup", "jasmine rice")
    assert [(recipe["slug"], recipe["quantity"]) for recipe in result["recipes"]] == [(slug, 2)]


def test_add_a_recipe_from_another_group(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, g2_user: TestUser
):
    shopping_list = create_list(api_client, unique_user)
    other = post(api_client, g2_user, api_routes.recipes, {"name": random_string()})

    message = tool_error(
        mcp_client, api_token, "add_recipe_to_shopping_list", {"shopping_list_id": shopping_list["id"], "recipe": other}
    )
    assert "No recipe has the slug or id" in message


def test_check_items(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    shopping_list = create_list(api_client, unique_user)
    eggs = add_item(api_client, unique_user, shopping_list["id"], note="eggs")
    milk = add_item(api_client, unique_user, shopping_list["id"], note="milk")
    bread = add_item(api_client, unique_user, shopping_list["id"], note="bread")

    result = tool_data(
        mcp_client,
        api_token,
        "check_shopping_list_items",
        {"shopping_list_id": shopping_list["id"], "item_ids": [eggs["id"], milk["id"]], "checked": True},
    )

    checked = {item["note"]: item["checked"] for item in result["items"]}
    assert checked == {"eggs": True, "milk": True, "bread": False}
    saved = {
        item["id"]: item["checked"] for item in get_list(api_client, unique_user, shopping_list["id"])["listItems"]
    }
    assert saved == {eggs["id"]: True, milk["id"]: True, bread["id"]: False}

    result = tool_data(
        mcp_client,
        api_token,
        "check_shopping_list_items",
        {"shopping_list_id": shopping_list["id"], "item_ids": [eggs["id"]], "checked": False},
    )
    assert {item["note"]: item["checked"] for item in result["items"]}["eggs"] is False


def test_item_from_another_list_is_refused(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    shopping_list = create_list(api_client, unique_user)
    other_list = create_list(api_client, unique_user)
    other_item = add_item(api_client, unique_user, other_list["id"], note="elsewhere")

    message = tool_error(
        mcp_client,
        api_token,
        "check_shopping_list_items",
        {"shopping_list_id": shopping_list["id"], "item_ids": [other_item["id"]]},
    )
    assert f"no item with the id {other_item['id']}" in message


def test_remove_items(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    shopping_list = create_list(api_client, unique_user)
    eggs = add_item(api_client, unique_user, shopping_list["id"], note="eggs")
    milk = add_item(api_client, unique_user, shopping_list["id"], note="milk")
    arguments = {"shopping_list_id": shopping_list["id"], "item_ids": [eggs["id"]]}

    message = tool_error(mcp_client, api_token, "remove_shopping_list_items", arguments)
    assert "Confirmation required" in message
    assert len(get_list(api_client, unique_user, shopping_list["id"])["listItems"]) == 2

    result = tool_data(mcp_client, api_token, "remove_shopping_list_items", arguments | {"confirm": True})

    assert [item["id"] for item in result["items"]] == [milk["id"]]
    assert [item["id"] for item in get_list(api_client, unique_user, shopping_list["id"])["listItems"]] == [milk["id"]]


def test_delete_a_list(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    shopping_list = create_list(api_client, unique_user)
    add_item(api_client, unique_user, shopping_list["id"], note="eggs")

    message = tool_error(mcp_client, api_token, "delete_shopping_list", {"shopping_list_id": shopping_list["id"]})
    assert "Confirmation required" in message
    get_list(api_client, unique_user, shopping_list["id"])

    result = tool_data(
        mcp_client, api_token, "delete_shopping_list", {"shopping_list_id": shopping_list["id"], "confirm": True}
    )

    assert result == {"deleted": True, "id": shopping_list["id"], "name": shopping_list["name"]}
    response = api_client.get(
        api_routes.households_shopping_lists_item_id(shopping_list["id"]), headers=unique_user.token
    )
    assert response.status_code == 404


def test_another_households_list_cannot_be_changed(
    mcp_client: TestClient, api_client: TestClient, api_token: str, h2_user: TestUser
):
    other = create_list(api_client, h2_user)
    item = add_item(api_client, h2_user, other["id"], note="theirs")

    for tool, arguments in (
        ("add_shopping_list_items", {"items": [{"note": "ours"}]}),
        ("check_shopping_list_items", {"item_ids": [item["id"]]}),
        ("remove_shopping_list_items", {"item_ids": [item["id"]], "confirm": True}),
        ("delete_shopping_list", {"confirm": True}),
    ):
        message = tool_error(mcp_client, api_token, tool, {"shopping_list_id": other["id"], **arguments})
        assert f"No shopping list has the id '{other['id']}'" in message

    assert [listed["note"] for listed in get_list(api_client, h2_user, other["id"])["listItems"]] == ["theirs"]
