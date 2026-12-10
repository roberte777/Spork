"""
The recipe, meal plan and shopping list events that REST routes, MCP tools and scheduled tasks all publish.

Each helper takes a `PublishEvent`: a route passes its controller's `publish_event`, which hands listeners to
FastAPI's background tasks, and code outside a request passes `event_publisher(EventBusService(...), ...)`, which
publishes right away when the bus has no background tasks.
"""

from typing import Protocol

from pydantic import UUID4

from spork.lang.providers import Translator
from spork.schema.household.group_shopping_list import (
    ShoppingListItemOut,
    ShoppingListItemsCollectionOut,
    ShoppingListOut,
)
from spork.schema.meal_plan.new_meal import PlanEntryOut
from spork.schema.recipe.recipe import RecipeOut
from spork.services.urls import url_constructors as urls

from .event_bus_service import EventBusService
from .event_types import (
    EventDocumentDataBase,
    EventMealplanData,
    EventOperation,
    EventRecipeData,
    EventShoppingListData,
    EventShoppingListItemBulkData,
    EventTypes,
)


class PublishEvent(Protocol):
    def __call__(
        self,
        event_type: EventTypes,
        document_data: EventDocumentDataBase,
        group_id: UUID4,
        household_id: UUID4 | None,
        message: str = "",
    ) -> None: ...


def event_publisher(event_bus: EventBusService, integration_id: str) -> PublishEvent:
    """A `PublishEvent` that dispatches on `event_bus` under `integration_id`."""

    def publish(
        event_type: EventTypes,
        document_data: EventDocumentDataBase,
        group_id: UUID4,
        household_id: UUID4 | None,
        message: str = "",
    ) -> None:
        event_bus.dispatch(
            integration_id=integration_id,
            group_id=group_id,
            household_id=household_id,
            event_type=event_type,
            document_data=document_data,
            message=message,
        )

    return publish


# ======================================================================================================================
# Recipes


def publish_recipe_created(
    publish: PublishEvent, translator: Translator, recipe: RecipeOut, group_slug: str, base_url: str
) -> None:
    publish(
        EventTypes.recipe_created,
        document_data=EventRecipeData(operation=EventOperation.create, recipe_slug=recipe.slug),
        group_id=recipe.group_id,
        household_id=recipe.household_id,
        message=translator.t(
            "notifications.generic-created-with-url",
            name=recipe.name,
            url=urls.recipe_url(group_slug, recipe.slug, base_url),
        ),
    )


def publish_recipe_updated(
    publish: PublishEvent, translator: Translator, recipe: RecipeOut, group_slug: str, base_url: str
) -> None:
    publish(
        EventTypes.recipe_updated,
        document_data=EventRecipeData(operation=EventOperation.update, recipe_slug=recipe.slug),
        group_id=recipe.group_id,
        household_id=recipe.household_id,
        message=translator.t(
            "notifications.generic-updated-with-url",
            name=recipe.name,
            url=urls.recipe_url(group_slug, recipe.slug, base_url),
        ),
    )


def publish_recipe_deleted(publish: PublishEvent, translator: Translator, recipe: RecipeOut) -> None:
    publish(
        EventTypes.recipe_deleted,
        document_data=EventRecipeData(operation=EventOperation.delete, recipe_slug=recipe.slug),
        group_id=recipe.group_id,
        household_id=recipe.household_id,
        message=translator.t("notifications.generic-deleted", name=recipe.name),
    )


# ======================================================================================================================
# Meal plans

MEALPLAN_NOTIFICATION_KEYS: dict[EventOperation, tuple[str, str]] = {
    EventOperation.create: ("notifications.mealplan-entry-created", "notifications.mealplan-range-entry-created"),
    EventOperation.update: ("notifications.mealplan-entry-updated", "notifications.mealplan-range-entry-updated"),
    EventOperation.delete: ("notifications.mealplan-entry-deleted", "notifications.mealplan-range-entry-deleted"),
}
"""Notification message translation keys per operation, as `(day entry key, date range entry key)`"""

MEALPLAN_EVENT_TYPES: dict[EventOperation, EventTypes] = {
    EventOperation.create: EventTypes.mealplan_entry_created,
    EventOperation.update: EventTypes.mealplan_entry_updated,
    EventOperation.delete: EventTypes.mealplan_entry_deleted,
}


def mealplan_notification_message(translator: Translator, operation: EventOperation, entry: PlanEntryOut) -> str:
    day_key, range_key = MEALPLAN_NOTIFICATION_KEYS[operation]
    entry_type = getattr(entry.entry_type, "value", entry.entry_type)
    return translator.t(
        range_key if entry.end_date else day_key,
        date=entry.date,
        end_date=entry.end_date,
        entry_type=translator.t(f"mealplan.entry-type.{entry_type}", default=str(entry_type)),
    )


def publish_mealplan_event(
    publish: PublishEvent, translator: Translator, operation: EventOperation, entry: PlanEntryOut
) -> None:
    publish(
        MEALPLAN_EVENT_TYPES[operation],
        document_data=EventMealplanData(
            operation=operation,
            mealplan_id=entry.id,
            recipe_id=entry.recipe_id,
            recipe_name=entry.recipe.name if entry.recipe else None,
            recipe_slug=entry.recipe.slug if entry.recipe else None,
            date=entry.date,
            end_date=entry.end_date,
        ),
        group_id=entry.group_id,
        household_id=entry.household_id,
        message=mealplan_notification_message(translator, operation, entry),
    )


# ======================================================================================================================
# Shopping lists


def publish_shopping_list_deleted(
    publish: PublishEvent, translator: Translator, shopping_list: ShoppingListOut
) -> None:
    publish(
        EventTypes.shopping_list_deleted,
        document_data=EventShoppingListData(operation=EventOperation.delete, shopping_list_id=shopping_list.id),
        group_id=shopping_list.group_id,
        household_id=shopping_list.household_id,
        message=translator.t("notifications.generic-deleted", name=shopping_list.name),
    )


def publish_list_item_events(publish: PublishEvent, items_collection: ShoppingListItemsCollectionOut) -> None:
    """One `shopping_list_updated` event per list and operation (create, update, delete) in the collection."""
    changes = (
        (EventOperation.create, items_collection.created_items),
        (EventOperation.update, items_collection.updated_items),
        (EventOperation.delete, items_collection.deleted_items),
    )
    for operation, changed_items in changes:
        items_by_list_id: dict[UUID4, list[ShoppingListItemOut]] = {}
        for item in changed_items:
            items_by_list_id.setdefault(item.shopping_list_id, []).append(item)

        for shopping_list_id, items in items_by_list_id.items():
            publish(
                EventTypes.shopping_list_updated,
                document_data=EventShoppingListItemBulkData(
                    operation=operation,
                    shopping_list_id=shopping_list_id,
                    shopping_list_item_ids=[item.id for item in items],
                ),
                # since these are all the same shopping list, they share a group_id and household_id
                group_id=items[0].group_id,
                household_id=items[0].household_id,
            )
