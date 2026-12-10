from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient

from tests.utils import api_routes
from tests.utils.factories import random_string
from tests.utils.fixture_schemas import TestUser
from tests.utils.mcp import create_api_token, tool_data, tool_error
from tests.utils.oauth import BASE_URL

MONDAY = date(2031, 3, 3)


def add_entry(api_client: TestClient, user: TestUser, day: date, **fields: Any) -> dict:
    response = api_client.post(
        api_routes.households_mealplans,
        json={"date": day.isoformat(), "entryType": "dinner", **fields},
        headers=user.token,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_get_meal_plan_returns_the_range_in_order(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    slug = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=unique_user.token).json()
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=unique_user.token).json()
    sunday = MONDAY + timedelta(days=6)

    add_entry(api_client, unique_user, MONDAY - timedelta(days=1), title="Before")
    # Added out of order: the dinner first, then the breakfast that goes above it
    dinner = add_entry(api_client, unique_user, MONDAY, recipeId=recipe["id"])
    breakfast = add_entry(api_client, unique_user, MONDAY, entryType="breakfast", title="Oatmeal", text="With berries")
    friday = add_entry(api_client, unique_user, MONDAY + timedelta(days=4), title="Leftovers")
    last = add_entry(api_client, unique_user, sunday, entryType="dessert", title="Pie")
    add_entry(api_client, unique_user, sunday + timedelta(days=1), title="After")

    result = tool_data(
        mcp_client, api_token, "get_meal_plan", {"start_date": MONDAY.isoformat(), "end_date": sunday.isoformat()}
    )

    assert result["start_date"] == MONDAY.isoformat()
    assert result["end_date"] == sunday.isoformat()
    assert result["url"] == f"{BASE_URL}/household/mealplan/planner/view"
    assert [entry["id"] for entry in result["entries"]] == [breakfast["id"], dinner["id"], friday["id"], last["id"]]

    by_id = {entry["id"]: entry for entry in result["entries"]}
    assert by_id[breakfast["id"]] == {
        "id": breakfast["id"],
        "date": MONDAY.isoformat(),
        "entry_type": "breakfast",
        "title": "Oatmeal",
        "text": "With berries",
    }
    assert by_id[dinner["id"]]["entry_type"] == "dinner"
    assert by_id[dinner["id"]]["recipe"]["slug"] == recipe["slug"]
    assert by_id[dinner["id"]]["recipe"]["url"].endswith(f"/r/{recipe['slug']}")
    assert "recipe" not in by_id[friday["id"]]


def test_get_meal_plan_is_scoped_to_the_household(
    mcp_client: TestClient, api_client: TestClient, unique_user: TestUser, h2_user: TestUser
):
    day = MONDAY + timedelta(days=30)
    add_entry(api_client, unique_user, day, title="Ours")
    _, other_token = create_api_token(api_client, h2_user, "other household")

    result = tool_data(
        mcp_client, other_token, "get_meal_plan", {"start_date": day.isoformat(), "end_date": day.isoformat()}
    )
    assert result["entries"] == []


def test_get_meal_plan_rejects_a_reversed_range(mcp_client: TestClient, api_token: str):
    message = tool_error(mcp_client, api_token, "get_meal_plan", {"start_date": "2031-03-10", "end_date": "2031-03-03"})
    assert "end_date" in message
