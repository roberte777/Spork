from pydantic import UUID4

from spork.core.config import get_app_settings


def _base_or(base_url: str | None) -> str:
    if base_url is None:
        settings = get_app_settings()
        return settings.BASE_URL

    return base_url


def recipe_url(group_slug: str, recipe_slug: str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/g/{group_slug}/r/{recipe_slug}"


def shopping_list_url(shopping_list_id: UUID4 | str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/shopping-list/{shopping_list_id}"


def tag_url(tag_slug: str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/recipes/tags/{tag_slug}"


def category_url(category_slug: str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/recipes/categories/{category_slug}"


def tool_url(tool_slug: str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/recipes/tool/{tool_slug}"


def recipe_image_url(recipe_id: UUID4 | str, image_version: str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/api/media/recipes/{recipe_id}/images/original.webp?version={image_version}"


def filtered_recipes_url(group_slug: str, filter_name: str, item_id: UUID4 | str, base_url: str | None) -> str:
    """The group's recipe list filtered to one tag, category, tool or food (`filter_name` is its query param)."""
    base = _base_or(base_url)
    return f"{base}/g/{group_slug}?{filter_name}={item_id}"


def cookbook_url(group_slug: str, cookbook_slug: str, base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/g/{group_slug}/cookbooks/{cookbook_slug}"


def meal_plan_url(base_url: str | None) -> str:
    base = _base_or(base_url)
    return f"{base}/household/mealplan/planner/view"
