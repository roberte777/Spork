from typing import Any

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
