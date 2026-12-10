from datetime import date
from functools import cached_property
from uuid import UUID

from dateutil.tz import tzlocal
from fastapi import APIRouter, Depends, HTTPException, Request

from spork.core.exceptions import MealPlanEntriesChanged, spork_registered_exceptions
from spork.repos.all_repositories import get_repositories
from spork.repos.repository_meals import RepositoryMeals
from spork.routes._base import controller
from spork.routes._base.base_controllers import BaseCrudController
from spork.routes._base.mixins import HttpRepo
from spork.routes._base.permissions import not_found
from spork.schema import mapper
from spork.schema.meal_plan import PlanEntryCreate, PlanEntryOut, PlanEntrySave, PlanEntryUpdate
from spork.schema.meal_plan.new_meal import (
    PlanEntryPagination,
    PlanEntryReorderUpdate,
    PlanEntryType,
    RandomPlanEntryCreate,
)
from spork.schema.meal_plan.plan_rules import PlanRulesDay
from spork.schema.recipe.recipe import RecipeOut
from spork.schema.response.pagination import OrderDirection, PaginationQuery
from spork.services.event_bus_service.event_types import (
    EventMealplanData,
    EventOperation,
    EventTypes,
)
from spork.services.event_bus_service.publishers import (
    MEALPLAN_NOTIFICATION_KEYS as MEALPLAN_NOTIFICATION_KEYS,  # re-exported for existing importers
)
from spork.services.event_bus_service.publishers import mealplan_notification_message, publish_mealplan_event
from spork.services.query_filter.builder import QueryFilterBuilder

router = APIRouter(prefix="/households/mealplans", tags=["Households: Meal Plans"])


@controller(router)
class GroupMealplanController(BaseCrudController):
    @cached_property
    def repo(self) -> RepositoryMeals:
        return self.repos.meals

    @cached_property
    def group_recipes(self):
        # Entries may reference recipes from any household in the group, so the household-scoped repo is too narrow.
        return get_repositories(self.session, group_id=self.group_id, household_id=None).recipes

    def _require_group_recipe(self, recipe_id: UUID | None) -> None:
        if recipe_id is not None and self.group_recipes.get_one(recipe_id, "id") is None:
            raise not_found()

    def registered_exceptions(self, ex: type[Exception]) -> str:
        registered = {
            **spork_registered_exceptions(self.translator),
        }
        return registered.get(ex, self.t("generic.server-error"))

    @cached_property
    def mixins(self):
        return HttpRepo[PlanEntryCreate, PlanEntryOut, PlanEntryUpdate](
            self.repo,
            self.logger,
            self.registered_exceptions,
        )

    def _get_random_recipes_from_mealplan(
        self, plan_date: date, entry_type: PlanEntryType, limit: int = 1, end_date: date | None = None
    ) -> list[RecipeOut]:
        """
        Gets rules for a mealplan and returns a list of random recipes based on the rules.
        May return zero recipes if no recipes match the filter criteria.

        Recipes from all households are included unless the rules specify a household filter.
        """

        # date range entries (e.g. a week) aren't on a specific weekday, so only rules for all days apply to them
        day = PlanRulesDay.unset if end_date else PlanRulesDay.from_date(plan_date)
        rules = self.repos.group_meal_plan_rules.get_rules(day, entry_type.value)
        cross_household_recipes = get_repositories(
            self.session, group_id=self.group_id, household_id=None
        ).recipes.by_user(self.user.id)

        qf_string = QueryFilterBuilder.combine_filters(*[rule.query_filter_string for rule in rules])
        recipes_data = cross_household_recipes.page_all(
            pagination=PaginationQuery(
                page=1,
                per_page=limit,
                query_filter=qf_string,
                order_by="random",
                pagination_seed=self.repo._random_seed(),
            )
        )
        return recipes_data.items

    @router.get("", response_model=PlanEntryPagination)
    def get_all(
        self,
        request: Request,
        q: PaginationQuery = Depends(PaginationQuery),
        start_date: date | None = None,
        end_date: date | None = None,
        include_week_entries: bool = False,
    ):
        # week entries are opt-in so existing API clients, which expect every entry to be on a specific day,
        # aren't handed them
        week_filter = None if include_week_entries else "end_date IS NULL"

        # merge start and end dates into pagination query only if either is provided
        date_filters: list[str] = []
        if start_date:
            # a week entry starting before `start_date` still overlaps the range if it ends on or after it
            date_filters.append(f"(date >= {start_date} OR end_date >= {start_date})")
        if end_date:
            date_filters.append(f"date <= {end_date}")

        q.query_filter = QueryFilterBuilder.combine_filters(q.query_filter, week_filter, *date_filters)

        if not q.order_by:
            q.order_by = "date,position"
            if "orderDirection" not in request.query_params:
                q.order_direction = OrderDirection.asc

        return self.repo.page_all(pagination=q)

    @router.post("", response_model=PlanEntryOut, status_code=201)
    def create_one(self, data: PlanEntryCreate):
        self._require_group_recipe(data.recipe_id)
        data = mapper.cast(data, PlanEntrySave, group_id=self.group_id, user_id=self.user.id)
        result = self.mixins.create_one(data)
        publish_mealplan_event(self.publish_event, self.translator, EventOperation.create, result)
        return result

    @router.get("/today")
    def get_todays_meals(self):
        local_tz = tzlocal()
        return self.repo.get_today(tz=local_tz)

    @router.post("/random", response_model=PlanEntryOut)
    def create_random_meal(self, data: RandomPlanEntryCreate):
        """
        `create_random_meal` is a route that provides the randomized functionality for meal planners.
        It operates by following the rules set out in the household's meal plan settings. If no settings
        are set, it will return any random meal.

        Refer to the meal plan settings routes for more information on how rules can be applied
        to the random meal selector.
        """
        random_recipes = self._get_random_recipes_from_mealplan(data.date, data.entry_type, end_date=data.end_date)
        if not random_recipes:
            raise not_found(self.t("mealplan.no-recipes-match-your-rules"))

        recipe = random_recipes[0]
        result = self.mixins.create_one(
            PlanEntrySave(
                date=data.date,
                end_date=data.end_date,
                entry_type=data.entry_type,
                recipe_id=recipe.id,
                group_id=self.group_id,
                user_id=self.user.id,
            )
        )

        self.publish_event(
            event_type=EventTypes.mealplan_entry_created,
            document_data=EventMealplanData(
                operation=EventOperation.create,
                mealplan_id=result.id,
                recipe_id=recipe.id,
                recipe_name=recipe.name,
                recipe_slug=recipe.slug,
                date=data.date,
                end_date=data.end_date,
            ),
            group_id=result.group_id,
            household_id=result.household_id,
            message=mealplan_notification_message(self.translator, EventOperation.create, result),
        )

        return result

    @router.put("/reorder", status_code=204)
    def reorder(self, days: list[PlanEntryReorderUpdate]):
        if not days:
            raise HTTPException(status_code=422, detail="At least one day is required.")

        buckets = [(day.date, day.end_date is not None) for day in days]
        if len(set(buckets)) != len(buckets):
            raise HTTPException(status_code=422, detail="Each day or week may only be included once.")

        requested_ids = [entry_id for day in days for entry_id in day.entry_ids]
        if len(set(requested_ids)) != len(requested_ids):
            raise HTTPException(status_code=422, detail="A meal plan entry may only be included once.")

        try:
            self.repo.reorder(days)
        except MealPlanEntriesChanged:
            raise HTTPException(
                status_code=409,
                detail="Meal plan entries changed. Refresh and try again.",
            ) from None

    @router.get("/{item_id}", response_model=PlanEntryOut)
    def get_one(self, item_id: int):
        return self.mixins.get_one(item_id)

    @router.put("/{item_id}", response_model=PlanEntryOut)
    def update_one(self, item_id: int, data: PlanEntryUpdate):
        self._require_group_recipe(data.recipe_id)
        result = self.mixins.update_one(data, item_id)
        publish_mealplan_event(self.publish_event, self.translator, EventOperation.update, result)
        return result

    @router.delete("/{item_id}", response_model=PlanEntryOut)
    def delete_one(self, item_id: int):
        result = self.mixins.delete_one(item_id)
        publish_mealplan_event(self.publish_event, self.translator, EventOperation.delete, result)
        return result
