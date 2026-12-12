from fastapi.testclient import TestClient

from tests.utils.mcp import list_tools

# The catalog the mcp-server spec names, exactly
EXPECTED_TOOLS = {
    "search_recipes",
    "get_recipe",
    "create_recipe",
    "update_recipe",
    "delete_recipe",
    "import_recipe_from_url",
    "set_recipe_image_from_url",
    "list_tags",
    "list_categories",
    "list_tools",
    "list_cookbooks",
    "search_foods",
    "search_units",
    "list_labels",
    "get_meal_plan",
    "add_meal_plan_entry",
    "update_meal_plan_entry",
    "delete_meal_plan_entry",
    "list_shopping_lists",
    "get_shopping_list",
    "add_shopping_list_items",
    "add_recipe_to_shopping_list",
    "check_shopping_list_items",
    "remove_shopping_list_items",
    "delete_shopping_list",
}

READ_ONLY_TOOLS = {
    "search_recipes",
    "get_recipe",
    "list_tags",
    "list_categories",
    "list_tools",
    "list_cookbooks",
    "search_foods",
    "search_units",
    "list_labels",
    "get_meal_plan",
    "list_shopping_lists",
    "get_shopping_list",
}

CONFIRMED_TOOLS = {"delete_recipe", "delete_meal_plan_entry", "remove_shopping_list_items", "delete_shopping_list"}
"""The destructive tools, which do nothing without `confirm: true`."""


def test_tools_list_returns_exactly_the_catalog(mcp_client: TestClient, api_token: str):
    tools = list_tools(mcp_client, api_token)

    names = [tool["name"] for tool in tools]
    assert len(names) == 25
    assert sorted(names) == sorted(EXPECTED_TOOLS)

    for tool in tools:
        assert tool["description"].strip(), tool["name"]
        assert tool["inputSchema"]["type"] == "object", tool["name"]
        assert tool["outputSchema"]["type"] == "object", tool["name"]


def test_read_only_tools_say_so(mcp_client: TestClient, api_token: str):
    for tool in list_tools(mcp_client, api_token):
        assert tool["annotations"]["readOnlyHint"] is (tool["name"] in READ_ONLY_TOOLS), tool["name"]


def test_destructive_tools_require_the_users_approval(mcp_client: TestClient, api_token: str):
    tools = {tool["name"]: tool for tool in list_tools(mcp_client, api_token)}

    for name in CONFIRMED_TOOLS:
        tool = tools[name]
        assert "Get the user's approval before calling it with confirm: true" in " ".join(tool["description"].split())
        assert tool["annotations"]["destructiveHint"] is True, name
        confirm = tool["inputSchema"]["properties"]["confirm"]
        assert confirm["type"] == "boolean"
        assert confirm["default"] is False
        assert "approve" in confirm["description"]

    # Only those tools take `confirm`
    for name, tool in tools.items():
        assert ("confirm" in tool["inputSchema"]["properties"]) is (name in CONFIRMED_TOOLS), name


def test_paginated_tools_cap_per_page(mcp_client: TestClient, api_token: str):
    for tool in list_tools(mcp_client, api_token):
        per_page = tool["inputSchema"]["properties"].get("per_page")
        if per_page is not None:
            assert per_page["default"] == 20, tool["name"]
            assert per_page["maximum"] == 100, tool["name"]
