from functools import cached_property

from fastapi import APIRouter
from pydantic import UUID4

from spork.repos.all_repositories import get_repositories
from spork.routes._base import BaseUserController, controller
from spork.routes._base.routers import SporkCrudRoute
from spork.schema.household.gathering import (
    GatheringAudienceMember,
    GatheringCreate,
    GatheringItemAssign,
    GatheringItemCreate,
    GatheringItemOut,
    GatheringItemUpdate,
    GatheringOut,
    GatheringRecipeUsage,
    GatheringSummary,
    GatheringUpdate,
)
from spork.services.household_services.gathering_service import GatheringService

router = APIRouter(prefix="/households/gatherings", tags=["Households: Gatherings"], route_class=SporkCrudRoute)


@controller(router)
class GatheringController(BaseUserController):
    """Any signed-in user can call these routes; GatheringService decides what each user may see and change."""

    @cached_property
    def service(self) -> GatheringService:
        # Scoped to the group, not the household: group-audience gatherings take writes from every household
        repos = get_repositories(self.session, group_id=self.group_id, household_id=None)
        return GatheringService(repos, self.user, self.translator)

    @router.get("", response_model=list[GatheringSummary])
    def get_all(self):
        return self.service.get_all()

    @router.post("", response_model=GatheringOut, status_code=201)
    def create_one(self, data: GatheringCreate):
        return self.service.create(data)

    @router.get("/recipe-usage/{recipe_id}", response_model=GatheringRecipeUsage)
    def get_recipe_usage(self, recipe_id: UUID4):
        return GatheringRecipeUsage(count=self.service.recipe_usage(recipe_id))

    @router.get("/{gathering_id}", response_model=GatheringOut)
    def get_one(self, gathering_id: UUID4):
        return self.service.get_one(gathering_id)

    @router.put("/{gathering_id}", response_model=GatheringOut)
    def update_one(self, gathering_id: UUID4, data: GatheringUpdate):
        return self.service.update(gathering_id, data)

    @router.delete("/{gathering_id}", response_model=GatheringOut)
    def delete_one(self, gathering_id: UUID4):
        return self.service.delete(gathering_id)

    @router.get("/{gathering_id}/audience", response_model=list[GatheringAudienceMember])
    def get_audience(self, gathering_id: UUID4):
        return self.service.audience(self.service.get_one(gathering_id))

    @router.post("/{gathering_id}/items", response_model=GatheringItemOut, status_code=201)
    def create_item(self, gathering_id: UUID4, data: GatheringItemCreate):
        return self.service.add_item(gathering_id, data)

    @router.put("/{gathering_id}/items/{item_id}", response_model=GatheringItemOut)
    def update_item(self, gathering_id: UUID4, item_id: UUID4, data: GatheringItemUpdate):
        return self.service.update_item(gathering_id, item_id, data)

    @router.put("/{gathering_id}/items/{item_id}/assignee", response_model=GatheringItemOut)
    def assign_item(self, gathering_id: UUID4, item_id: UUID4, data: GatheringItemAssign):
        return self.service.assign_item(gathering_id, item_id, data)

    @router.delete("/{gathering_id}/items/{item_id}", response_model=GatheringItemOut)
    def delete_item(self, gathering_id: UUID4, item_id: UUID4):
        return self.service.delete_item(gathering_id, item_id)
