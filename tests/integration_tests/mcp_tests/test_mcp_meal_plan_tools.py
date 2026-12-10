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


# ======================================================================================================================
# Writing entries

FRIDAY = MONDAY + timedelta(days=60 + 4)


def entries_on(api_client: TestClient, user: TestUser, day: date) -> list[dict]:
    params = {"start_date": day.isoformat(), "end_date": day.isoformat(), "perPage": -1}
    response = api_client.get(api_routes.households_mealplans, params=params, headers=user.token)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def test_add_a_recipe_entry(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    slug = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=unique_user.token).json()
    day = FRIDAY + timedelta(days=7)

    result = tool_data(
        mcp_client,
        api_token,
        "add_meal_plan_entry",
        {"date": day.isoformat(), "entry_type": "dinner", "recipe": slug, "recipe_scale": 2},
    )

    assert result["recipe"]["slug"] == slug
    assert result["recipe_scale"] == 2
    [saved] = entries_on(api_client, unique_user, day)
    assert saved["id"] == result["id"]
    assert saved["entryType"] == "dinner"
    assert saved["recipe"]["slug"] == slug


def test_add_a_free_text_entry(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    result = tool_data(
        mcp_client,
        api_token,
        "add_meal_plan_entry",
        {"date": FRIDAY.isoformat(), "entry_type": "dinner", "title": "Leftovers"},
    )

    assert result == {"id": result["id"], "date": FRIDAY.isoformat(), "entry_type": "dinner", "title": "Leftovers"}
    [saved] = entries_on(api_client, unique_user, FRIDAY)
    assert saved["title"] == "Leftovers"
    assert saved["recipeId"] is None


def test_add_needs_a_recipe_or_title(mcp_client: TestClient, api_token: str):
    message = tool_error(
        mcp_client, api_token, "add_meal_plan_entry", {"date": FRIDAY.isoformat(), "entry_type": "lunch"}
    )
    assert "recipe" in message


def test_add_a_recipe_from_another_group(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser, g2_user: TestUser
):
    other = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=g2_user.token).json()
    day = FRIDAY + timedelta(days=14)

    message = tool_error(
        mcp_client, api_token, "add_meal_plan_entry", {"date": day.isoformat(), "entry_type": "dinner", "recipe": other}
    )

    assert f"No recipe has the slug or id '{other}'" in message
    assert entries_on(api_client, unique_user, day) == []


def test_move_an_entry(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    old_day = FRIDAY + timedelta(days=21)
    new_day = old_day + timedelta(days=1)
    entry = add_entry(api_client, unique_user, old_day, title="Tacos")

    result = tool_data(
        mcp_client,
        api_token,
        "update_meal_plan_entry",
        {"entry_id": entry["id"], "date": new_day.isoformat(), "entry_type": "lunch"},
    )

    assert result["date"] == new_day.isoformat()
    assert result["entry_type"] == "lunch"
    assert result["title"] == "Tacos"
    assert entries_on(api_client, unique_user, old_day) == []
    assert [saved["id"] for saved in entries_on(api_client, unique_user, new_day)] == [entry["id"]]


def test_update_swaps_a_recipe_for_free_text(
    mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser
):
    slug = api_client.post(api_routes.recipes, json={"name": random_string()}, headers=unique_user.token).json()
    recipe = api_client.get(api_routes.recipes_slug(slug), headers=unique_user.token).json()
    entry = add_entry(api_client, unique_user, FRIDAY + timedelta(days=28), recipeId=recipe["id"])

    result = tool_data(mcp_client, api_token, "update_meal_plan_entry", {"entry_id": entry["id"], "title": "Eat out"})

    assert result["title"] == "Eat out"
    assert "recipe" not in result


def test_update_unknown_entry(mcp_client: TestClient, api_token: str):
    message = tool_error(mcp_client, api_token, "update_meal_plan_entry", {"entry_id": 999999999, "title": "x"})
    assert "No meal plan entry has the id 999999999" in message


def test_delete_an_entry(mcp_client: TestClient, api_client: TestClient, api_token: str, unique_user: TestUser):
    day = FRIDAY + timedelta(days=35)
    entry = add_entry(api_client, unique_user, day, title="Pizza")

    message = tool_error(mcp_client, api_token, "delete_meal_plan_entry", {"entry_id": entry["id"]})
    assert "Confirmation required" in message
    assert len(entries_on(api_client, unique_user, day)) == 1

    result = tool_data(mcp_client, api_token, "delete_meal_plan_entry", {"entry_id": entry["id"], "confirm": True})
    assert result == {"deleted": True, "id": str(entry["id"]), "name": "Pizza"}
    assert entries_on(api_client, unique_user, day) == []


def test_another_households_entry_is_not_found(
    mcp_client: TestClient, api_client: TestClient, unique_user: TestUser, h2_user: TestUser
):
    entry = add_entry(api_client, unique_user, FRIDAY + timedelta(days=42), title="Ours")
    _, other_token = create_api_token(api_client, h2_user, "other household writes")

    for tool, arguments in (
        ("update_meal_plan_entry", {"title": "Theirs"}),
        ("delete_meal_plan_entry", {"confirm": True}),
    ):
        message = tool_error(mcp_client, other_token, tool, {"entry_id": entry["id"], **arguments})
        assert f"No meal plan entry has the id {entry['id']}" in message
