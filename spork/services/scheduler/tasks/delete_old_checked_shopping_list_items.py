from pydantic import UUID4

from spork.db.db_setup import session_context
from spork.repos.all_repositories import get_repositories
from spork.schema.response.pagination import OrderDirection, PaginationQuery
from spork.schema.user.user import DEFAULT_INTEGRATION_ID
from spork.services.event_bus_service.event_bus_service import EventBusService
from spork.services.event_bus_service.publishers import PublishEvent, publish_list_item_events
from spork.services.event_bus_service.publishers import event_publisher as event_publisher_for
from spork.services.household_services.shopping_lists import ShoppingListService

MAX_CHECKED_ITEMS = 100


def _trim_list_items(
    shopping_list_service: ShoppingListService, shopping_list_id: UUID4, event_publisher: PublishEvent
):
    pagination = PaginationQuery(
        page=1,
        per_page=-1,
        query_filter=f'shopping_list_id="{shopping_list_id}" AND checked=true',
        order_by="updated_at",
        order_direction=OrderDirection.desc,
    )
    query = shopping_list_service.list_items.page_all(pagination)
    if len(query.items) <= MAX_CHECKED_ITEMS:
        return

    items_to_delete = query.items[MAX_CHECKED_ITEMS:]
    items_response = shopping_list_service.bulk_delete_items([item.id for item in items_to_delete])
    publish_list_item_events(event_publisher, items_response)


def delete_old_checked_list_items():
    with session_context() as session:
        repos = get_repositories(session)
        groups = repos.groups.page_all(PaginationQuery(page=1, per_page=-1)).items

        for group in groups:
            group_repos = get_repositories(session, group_id=group.id)
            households = group_repos.households.page_all(PaginationQuery(page=1, per_page=-1)).items
            event_bus_service = EventBusService(session=session)
            event_publisher = event_publisher_for(event_bus_service, DEFAULT_INTEGRATION_ID)

            for household in households:
                household_repos = get_repositories(session, group_id=group.id, household_id=household.id)

                shopping_list_service = ShoppingListService(household_repos)
                shopping_list_data = household_repos.group_shopping_lists.page_all(PaginationQuery(page=1, per_page=-1))
                for shopping_list in shopping_list_data.items:
                    _trim_list_items(
                        shopping_list_service,
                        shopping_list.id,
                        event_publisher,
                    )
