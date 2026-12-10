from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from tests import utils
from tests.utils import api_routes
from tests.utils.fixture_schemas import TestUser


def today():
    return datetime.now(UTC).date()


@dataclass
class Member:
    id: str
    token: dict
    email: str


def make_member(
    api_client: TestClient,
    admin_token,
    *,
    of: TestUser,
    can_manage_household: bool = False,
    household: str | None = None,
) -> Member:
    """A new user in `of`'s group, in `of`'s household unless `household` names another."""
    of_data = api_client.get(api_routes.users_self, headers=of.token).json()
    data = {
        "fullName": utils.random_string(),
        "username": utils.random_string(),
        "email": utils.random_email(),
        "password": "useruser",
        "group": of_data["group"],
        "household": household or of_data["household"],
        "admin": False,
        "canInvite": False,
        "canManage": False,
        "canManageHousehold": can_manage_household,
        "canOrganize": False,
        "tokens": [],
    }
    response = api_client.post(api_routes.admin_users, json=data, headers=admin_token)
    assert response.status_code == 201
    token = utils.login({"username": data["email"], "password": "useruser"}, api_client)
    return Member(id=response.json()["id"], token=token, email=data["email"])


def create_gathering(api_client: TestClient, token, **overrides) -> dict:
    payload = {
        "name": utils.random_string(),
        "date": (today() + timedelta(days=7)).isoformat(),
        "timezone": "America/Chicago",
        **overrides,
    }
    response = api_client.post(api_routes.households_gatherings, json=payload, headers=token)
    assert response.status_code == 201, response.text
    return response.json()


def update_payload(gathering: dict, **changes) -> dict:
    keys = ["name", "date", "startTime", "timezone", "location", "description", "audience"]
    return {**{k: gathering[k] for k in keys}, **changes}


def add_item(api_client: TestClient, token, gathering_id: str, **payload) -> dict:
    response = api_client.post(
        api_routes.households_gatherings_gathering_id_items(gathering_id), json=payload, headers=token
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_recipe(api_client: TestClient, user: TestUser) -> dict:
    response = api_client.post(api_routes.recipes, json={"name": utils.random_string()}, headers=user.token)
    assert response.status_code == 201
    return api_client.get(api_routes.recipes_slug(response.json()), headers=user.token).json()


def get_gathering(api_client: TestClient, token, gathering_id: str):
    return api_client.get(api_routes.households_gatherings_gathering_id(gathering_id), headers=token)


# ================================================================
# Creating and validating


def test_create_gathering_with_only_required_fields(api_client: TestClient, unique_user: TestUser):
    gathering = create_gathering(api_client, unique_user.token)

    assert gathering["createdById"] == str(unique_user.user_id)
    assert gathering["householdId"] == unique_user.household_id
    assert gathering["groupId"] == unique_user.group_id
    assert gathering["audience"] == "household"
    assert gathering["timezone"] == "America/Chicago"
    assert gathering["startTime"] is None
    assert gathering["location"] is None
    assert gathering["description"] is None
    assert gathering["isPast"] is False
    assert gathering["items"] == []


@pytest.mark.parametrize(
    "payload",
    [
        {"date": "2026-12-24", "timezone": "UTC"},
        {"name": "  ", "date": "2026-12-24", "timezone": "UTC"},
        {"name": "Dinner", "timezone": "UTC"},
        {"name": "Dinner", "date": "2026-12-24", "timezone": "Not/AZone"},
    ],
)
def test_create_gathering_rejects_invalid_input(api_client: TestClient, unique_user: TestUser, payload: dict):
    response = api_client.post(api_routes.households_gatherings, json=payload, headers=unique_user.token)
    assert response.status_code == 422


def test_item_needs_recipe_or_title(api_client: TestClient, unique_user: TestUser):
    gathering = create_gathering(api_client, unique_user.token)
    response = api_client.post(
        api_routes.households_gatherings_gathering_id_items(gathering["id"]),
        json={"note": "no title"},
        headers=unique_user.token,
    )
    assert response.status_code == 422


# ================================================================
# Visibility and ordering


def test_household_audience_is_hidden_from_other_households(
    api_client: TestClient, unique_user: TestUser, h2_user: TestUser, g2_user: TestUser
):
    gathering = create_gathering(api_client, unique_user.token)

    assert get_gathering(api_client, h2_user.token, gathering["id"]).status_code == 404
    assert get_gathering(api_client, g2_user.token, gathering["id"]).status_code == 404

    listed = api_client.get(api_routes.households_gatherings, headers=h2_user.token).json()
    assert gathering["id"] not in {g["id"] for g in listed}


def test_group_audience_is_visible_to_the_group_only(
    api_client: TestClient, unique_user: TestUser, h2_user: TestUser, g2_user: TestUser
):
    gathering = create_gathering(api_client, unique_user.token, audience="group")

    assert get_gathering(api_client, h2_user.token, gathering["id"]).status_code == 200
    assert get_gathering(api_client, g2_user.token, gathering["id"]).status_code == 404

    listed = api_client.get(api_routes.households_gatherings, headers=h2_user.token).json()
    assert gathering["id"] in {g["id"] for g in listed}


def test_list_orders_by_date_and_flags_past(api_client: TestClient, unique_user_fn_scoped: TestUser):
    user = unique_user_fn_scoped
    now = today()
    last_month = create_gathering(api_client, user.token, date=(now - timedelta(days=30)).isoformat())
    next_week = create_gathering(api_client, user.token, date=(now + timedelta(days=7)).isoformat())
    tomorrow = create_gathering(api_client, user.token, date=(now + timedelta(days=1)).isoformat())

    listed = api_client.get(api_routes.households_gatherings, headers=user.token).json()
    assert [g["id"] for g in listed] == [last_month["id"], tomorrow["id"], next_week["id"]]
    assert [g["isPast"] for g in listed] == [True, False, False]


def test_list_counts_items(api_client: TestClient, unique_user_fn_scoped: TestUser):
    user = unique_user_fn_scoped
    gathering = create_gathering(api_client, user.token)
    add_item(api_client, user.token, gathering["id"], title="Ice")
    add_item(api_client, user.token, gathering["id"], title="Pie", assignedUserId=str(user.user_id))

    (listed,) = api_client.get(api_routes.households_gatherings, headers=user.token).json()
    assert listed["itemCount"] == 2
    assert listed["unclaimedCount"] == 1


def test_past_gathering_stays_editable(api_client: TestClient, unique_user: TestUser):
    gathering = create_gathering(api_client, unique_user.token, date=(today() - timedelta(days=3)).isoformat())
    assert gathering["isPast"] is True

    add_item(api_client, unique_user.token, gathering["id"], title="Leftovers")
    response = api_client.put(
        api_routes.households_gatherings_gathering_id(gathering["id"]),
        json=update_payload(gathering, name="Renamed"),
        headers=unique_user.token,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Renamed"


# ================================================================
# Managing a gathering


def test_creator_edits_details(api_client: TestClient, unprivileged_user: TestUser):
    gathering = create_gathering(api_client, unprivileged_user.token)
    response = api_client.put(
        api_routes.households_gatherings_gathering_id(gathering["id"]),
        json=update_payload(gathering, location="Grandma's", startTime="18:30:00", timezone="America/New_York"),
        headers=unprivileged_user.token,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["location"] == "Grandma's"
    assert data["startTime"] == "18:30:00"
    assert data["timezone"] == "America/New_York"


def test_member_without_rights_cannot_edit_or_delete(
    api_client: TestClient, unique_user: TestUser, unprivileged_user: TestUser, h2_user: TestUser
):
    gathering = create_gathering(api_client, unique_user.token, audience="group")
    route = api_routes.households_gatherings_gathering_id(gathering["id"])

    for user in (unprivileged_user, h2_user):
        response = api_client.put(route, json=update_payload(gathering, name="Nope"), headers=user.token)
        assert response.status_code == 403
        assert api_client.delete(route, headers=user.token).status_code == 403

    assert get_gathering(api_client, unique_user.token, gathering["id"]).json()["name"] == gathering["name"]


def test_household_manager_deletes_another_members_gathering(
    api_client: TestClient, unique_user: TestUser, unprivileged_user: TestUser
):
    gathering = create_gathering(api_client, unprivileged_user.token)
    add_item(api_client, unprivileged_user.token, gathering["id"], title="Rolls")

    response = api_client.delete(
        api_routes.households_gatherings_gathering_id(gathering["id"]), headers=unique_user.token
    )
    assert response.status_code == 200
    assert get_gathering(api_client, unique_user.token, gathering["id"]).status_code == 404


def test_narrowing_audience_unassigns_outside_members(api_client: TestClient, unique_user: TestUser, h2_user: TestUser):
    gathering = create_gathering(api_client, unique_user.token, audience="group")
    theirs = add_item(api_client, h2_user.token, gathering["id"], title="Salad", assignedUserId=str(h2_user.user_id))
    ours = add_item(
        api_client, unique_user.token, gathering["id"], title="Ham", assignedUserId=str(unique_user.user_id)
    )

    response = api_client.put(
        api_routes.households_gatherings_gathering_id(gathering["id"]),
        json=update_payload(gathering, audience="household"),
        headers=unique_user.token,
    )
    assert response.status_code == 200
    items = {item["id"]: item for item in response.json()["items"]}
    assert items[theirs["id"]]["assignedUserId"] is None
    assert items[theirs["id"]]["addedById"] == str(h2_user.user_id)
    assert items[ours["id"]]["assignedUserId"] == str(unique_user.user_id)


# ================================================================
# Items


def test_add_recipe_item_copies_recipe_name(api_client: TestClient, unique_user: TestUser):
    recipe = create_recipe(api_client, unique_user)
    gathering = create_gathering(api_client, unique_user.token)

    item = add_item(api_client, unique_user.token, gathering["id"], recipeId=recipe["id"], title="ignored")
    assert item["recipeId"] == recipe["id"]
    assert item["title"] == recipe["name"]
    assert item["recipe"]["slug"] == recipe["slug"]
    assert item["addedById"] == str(unique_user.user_id)
    assert item["assignedUserId"] is None


def test_same_recipe_twice_is_allowed(api_client: TestClient, unique_user: TestUser, unprivileged_user: TestUser):
    recipe = create_recipe(api_client, unique_user)
    gathering = create_gathering(api_client, unique_user.token)
    add_item(api_client, unique_user.token, gathering["id"], recipeId=recipe["id"])
    add_item(api_client, unprivileged_user.token, gathering["id"], recipeId=recipe["id"])

    items = get_gathering(api_client, unique_user.token, gathering["id"]).json()["items"]
    assert [item["recipeId"] for item in items] == [recipe["id"], recipe["id"]]


def test_recipe_from_another_group_is_rejected(api_client: TestClient, unique_user: TestUser, g2_user: TestUser):
    other_recipe = create_recipe(api_client, g2_user)
    gathering = create_gathering(api_client, unique_user.token)

    response = api_client.post(
        api_routes.households_gatherings_gathering_id_items(gathering["id"]),
        json={"recipeId": other_recipe["id"]},
        headers=unique_user.token,
    )
    assert response.status_code == 404
    assert get_gathering(api_client, unique_user.token, gathering["id"]).json()["items"] == []


def test_any_audience_member_assigns_and_unassigns(
    api_client: TestClient, unique_user: TestUser, unprivileged_user: TestUser, h2_user: TestUser
):
    gathering = create_gathering(api_client, unique_user.token, audience="group")
    item = add_item(api_client, unique_user.token, gathering["id"], title="Wine")
    route = api_routes.households_gatherings_gathering_id_items_item_id_assignee(gathering["id"], item["id"])

    # h2_user didn't add it and isn't the creator, but is in the audience
    response = api_client.put(route, json={"userId": str(unprivileged_user.user_id)}, headers=h2_user.token)
    assert response.status_code == 200
    assert response.json()["assignedUserId"] == str(unprivileged_user.user_id)

    response = api_client.put(route, json={"userId": None}, headers=h2_user.token)
    assert response.status_code == 200
    assert response.json()["assignedUserId"] is None


def test_assignee_outside_audience_is_rejected(api_client: TestClient, unique_user: TestUser, h2_user: TestUser):
    gathering = create_gathering(api_client, unique_user.token)
    item = add_item(api_client, unique_user.token, gathering["id"], title="Wine")

    response = api_client.put(
        api_routes.households_gatherings_gathering_id_items_item_id_assignee(gathering["id"], item["id"]),
        json={"userId": str(h2_user.user_id)},
        headers=unique_user.token,
    )
    assert response.status_code == 403
    response = api_client.post(
        api_routes.households_gatherings_gathering_id_items(gathering["id"]),
        json={"title": "Beer", "assignedUserId": str(h2_user.user_id)},
        headers=unique_user.token,
    )
    assert response.status_code == 403


def test_audience_lists_who_can_be_assigned(api_client: TestClient, unique_user: TestUser, h2_user: TestUser):
    household_only = create_gathering(api_client, unique_user.token)
    whole_group = create_gathering(api_client, unique_user.token, audience="group")

    def audience_ids(gathering: dict) -> set[str]:
        route = api_routes.households_gatherings_gathering_id_audience(gathering["id"])
        return {member["id"] for member in api_client.get(route, headers=unique_user.token).json()}

    assert str(unique_user.user_id) in audience_ids(household_only)
    assert str(h2_user.user_id) not in audience_ids(household_only)
    assert str(h2_user.user_id) in audience_ids(whole_group)


def test_item_edit_rights(
    api_client: TestClient, admin_token, unique_user: TestUser, unprivileged_user: TestUser, h2_user: TestUser
):
    gathering = create_gathering(api_client, unique_user.token, audience="group")
    # added by h2_user, assigned to unprivileged_user; unique_user created the gathering
    item = add_item(
        api_client, h2_user.token, gathering["id"], title="Pie", assignedUserId=str(unprivileged_user.user_id)
    )
    route = api_routes.households_gatherings_gathering_id_items_item_id(gathering["id"], item["id"])
    bystander = make_member(api_client, admin_token, of=unique_user)

    response = api_client.put(route, json={"title": "Pie", "note": "pecan"}, headers=unprivileged_user.token)
    assert response.status_code == 200
    assert response.json()["note"] == "pecan"
    assert response.json()["assignedUserId"] == str(unprivileged_user.user_id)

    assert api_client.put(route, json={"title": "Cake"}, headers=bystander.token).status_code == 403
    assert api_client.delete(route, headers=bystander.token).status_code == 403

    assert api_client.delete(route, headers=unique_user.token).status_code == 200
    assert get_gathering(api_client, unique_user.token, gathering["id"]).json()["items"] == []


# ================================================================
# Recipe and user lifecycle


def test_deleting_recipe_removes_its_items(api_client: TestClient, unique_user: TestUser):
    recipe = create_recipe(api_client, unique_user)
    first = create_gathering(api_client, unique_user.token)
    second = create_gathering(api_client, unique_user.token)
    add_item(api_client, unique_user.token, first["id"], recipeId=recipe["id"])
    add_item(api_client, unique_user.token, second["id"], recipeId=recipe["id"])
    kept = add_item(api_client, unique_user.token, second["id"], title="Napkins")

    usage = api_client.get(
        api_routes.households_gatherings_recipe_usage_recipe_id(recipe["id"]), headers=unique_user.token
    )
    assert usage.json()["count"] == 2

    response = api_client.delete(api_routes.recipes_slug(recipe["slug"]), headers=unique_user.token)
    assert response.status_code == 200

    assert get_gathering(api_client, unique_user.token, first["id"]).json()["items"] == []
    assert [i["id"] for i in get_gathering(api_client, unique_user.token, second["id"]).json()["items"]] == [kept["id"]]
    usage = api_client.get(
        api_routes.households_gatherings_recipe_usage_recipe_id(recipe["id"]), headers=unique_user.token
    )
    assert usage.json()["count"] == 0


def test_bulk_recipe_delete_removes_items(api_client: TestClient, unique_user: TestUser):
    recipe = create_recipe(api_client, unique_user)
    gathering = create_gathering(api_client, unique_user.token)
    add_item(api_client, unique_user.token, gathering["id"], recipeId=recipe["id"])

    unique_user.repos.recipes.delete_many([recipe["slug"]])

    assert get_gathering(api_client, unique_user.token, gathering["id"]).json()["items"] == []


def test_deleted_user_is_released_from_gatherings(api_client: TestClient, admin_token, unique_user: TestUser):
    member = make_member(api_client, admin_token, of=unique_user)
    gathering = create_gathering(api_client, member.token)
    added = add_item(api_client, member.token, gathering["id"], title="Ham")
    assigned = add_item(api_client, unique_user.token, gathering["id"], title="Rolls", assignedUserId=member.id)

    response = api_client.delete(api_routes.admin_users_item_id(member.id), headers=admin_token)
    assert response.status_code == 200

    data = get_gathering(api_client, unique_user.token, gathering["id"]).json()
    assert data["createdById"] is None
    items = {item["id"]: item for item in data["items"]}
    assert items[added["id"]]["addedById"] is None
    assert items[assigned["id"]]["assignedUserId"] is None

    # unique_user manages the household, so they keep control of the creator-less gathering
    response = api_client.put(
        api_routes.households_gatherings_gathering_id(gathering["id"]),
        json=update_payload(data, name="Adopted"),
        headers=unique_user.token,
    )
    assert response.status_code == 200


def test_user_moving_household_is_unassigned(
    api_client: TestClient, admin_token, unique_user: TestUser, h2_user: TestUser
):
    member = make_member(api_client, admin_token, of=unique_user)
    household_only = create_gathering(api_client, unique_user.token)
    whole_group = create_gathering(api_client, unique_user.token, audience="group")
    household_item = add_item(
        api_client, unique_user.token, household_only["id"], title="Pie", assignedUserId=member.id
    )
    group_item = add_item(api_client, unique_user.token, whole_group["id"], title="Pie", assignedUserId=member.id)

    user_data = api_client.get(api_routes.admin_users_item_id(member.id), headers=admin_token).json()
    user_data["household"] = api_client.get(api_routes.users_self, headers=h2_user.token).json()["household"]
    response = api_client.put(api_routes.admin_users_item_id(member.id), json=user_data, headers=admin_token)
    assert response.status_code == 200

    household_items = get_gathering(api_client, unique_user.token, household_only["id"]).json()["items"]
    assert household_items[0]["id"] == household_item["id"]
    assert household_items[0]["assignedUserId"] is None
    # Still in the group, so still in the group gathering's audience
    group_items = get_gathering(api_client, unique_user.token, whole_group["id"]).json()["items"]
    assert group_items[0]["id"] == group_item["id"]
    assert group_items[0]["assignedUserId"] == member.id
