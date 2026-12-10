from fastapi.testclient import TestClient

from tests.utils.mcp import list_tools

# The tools registered so far. Group 9 of the add-mcp-server change grows this to the full catalog of 24.
EXPECTED_TOOLS = {
    "search_recipes",
    "get_recipe",
    "list_tags",
    "list_categories",
    "list_tools",
    "list_cookbooks",
    "search_foods",
    "search_units",
    "get_meal_plan",
    "list_shopping_lists",
    "get_shopping_list",
}

READ_ONLY_TOOLS = EXPECTED_TOOLS


def test_tools_list_returns_exactly_the_catalog(mcp_client: TestClient, api_token: str):
    tools = list_tools(mcp_client, api_token)

    names = [tool["name"] for tool in tools]
    assert sorted(names) == sorted(EXPECTED_TOOLS)

    for tool in tools:
        assert tool["description"].strip(), tool["name"]
        assert tool["inputSchema"]["type"] == "object", tool["name"]
        assert tool["outputSchema"]["type"] == "object", tool["name"]


def test_read_only_tools_say_so(mcp_client: TestClient, api_token: str):
    for tool in list_tools(mcp_client, api_token):
        if tool["name"] in READ_ONLY_TOOLS:
            assert tool["annotations"]["readOnlyHint"] is True, tool["name"]


def test_paginated_tools_cap_per_page(mcp_client: TestClient, api_token: str):
    for tool in list_tools(mcp_client, api_token):
        per_page = tool["inputSchema"]["properties"].get("per_page")
        if per_page is not None:
            assert per_page["default"] == 20, tool["name"]
            assert per_page["maximum"] == 100, tool["name"]
