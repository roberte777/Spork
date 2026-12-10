from pydantic import UUID4

from spork.lang.providers import Translator
from spork.repos.repository_factory import AllRepositories
from spork.routes._base.permissions import forbidden, not_found
from spork.schema.household.gathering import (
    GatheringAudience,
    GatheringAudienceMember,
    GatheringCreate,
    GatheringItemAssign,
    GatheringItemCreate,
    GatheringItemOut,
    GatheringItemSave,
    GatheringItemUpdate,
    GatheringOut,
    GatheringSave,
    GatheringSummary,
    GatheringUpdate,
)
from spork.schema.recipe.recipe import RecipeSummary
from spork.schema.user.user import PrivateUser
from spork.services._base_service import BaseService


class GatheringService(BaseService):
    """
    Every access rule for gatherings lives here:

    - Visibility: the owning household's members see a gathering; with a group audience, so does the
      rest of the group. Anyone else gets a 404, as if it didn't exist.
    - Managing (edit details, change audience, delete): the creator, or a household manager of the
      owning household.
    - Items: anyone in the audience adds and (un)assigns items; the adder, the assignee or the
      gathering's creator edits or removes one.
    """

    def __init__(self, repos: AllRepositories, user: PrivateUser, translator: Translator) -> None:
        # `repos` must be scoped to the user's group and not to a household: other households'
        # members write to group-audience gatherings
        self.repos = repos
        self.user = user
        self.t = translator.t
        super().__init__()

    # ================================================================
    # Access rules

    def can_see(self, gathering: GatheringOut) -> bool:
        if gathering.group_id != self.user.group_id:
            return False
        return gathering.audience == GatheringAudience.group or gathering.household_id == self.user.household_id

    def can_manage(self, gathering: GatheringOut) -> bool:
        if gathering.created_by_id is not None and gathering.created_by_id == self.user.id:
            return True
        return bool(self.user.can_manage_household) and gathering.household_id == self.user.household_id

    def can_edit_item(self, gathering: GatheringOut, item: GatheringItemOut) -> bool:
        return self.user.id in {item.added_by_id, item.assigned_user_id, gathering.created_by_id}

    def audience(self, gathering: GatheringOut) -> list[GatheringAudienceMember]:
        return [
            GatheringAudienceMember(
                id=user.id,
                full_name=user.full_name or user.username or "",
                username=user.username or "",
                household_id=user.household_id,
                household_name=user.household.name if user.household else "",
            )
            for user in self.repos.gatherings.get_audience(gathering)
        ]

    def is_in_audience(self, gathering: GatheringOut, user_id: UUID4) -> bool:
        return any(member.id == user_id for member in self.audience(gathering))

    # ================================================================
    # Gatherings

    def get_all(self) -> list[GatheringSummary]:
        return [GatheringSummary.from_out(g) for g in self.repos.gatherings.get_visible(self.user.household_id)]

    def get_one(self, gathering_id: UUID4) -> GatheringOut:
        gathering = self.repos.gatherings.get_one(gathering_id)
        if gathering is None or not self.can_see(gathering):
            raise not_found(self.t("gathering.not-found"))
        return gathering

    def create(self, data: GatheringCreate) -> GatheringOut:
        save = data.cast(
            GatheringSave,
            group_id=self.user.group_id,
            household_id=self.user.household_id,
            created_by_id=self.user.id,
        )
        created = self.repos.gatherings.create(save)
        return self.get_one(created.id)

    def update(self, gathering_id: UUID4, data: GatheringUpdate) -> GatheringOut:
        gathering = self._get_managed(gathering_id)
        save = data.cast(
            GatheringSave,
            group_id=gathering.group_id,
            household_id=gathering.household_id,
            created_by_id=gathering.created_by_id,
        )
        self.repos.gatherings.update(gathering_id, save)

        if gathering.audience != data.audience:
            self.repos.gatherings.unassign_outside_audience(gathering_id)

        return self.get_one(gathering_id)

    def delete(self, gathering_id: UUID4) -> GatheringOut:
        gathering = self._get_managed(gathering_id)
        self.repos.gatherings.delete(gathering.id)
        return gathering

    def recipe_usage(self, recipe_id: UUID4) -> int:
        """Gatherings in the group that would lose an item if the recipe were deleted, visible or not."""
        return self.repos.gatherings.count_with_recipe(recipe_id)

    def _get_managed(self, gathering_id: UUID4) -> GatheringOut:
        gathering = self.get_one(gathering_id)
        if not self.can_manage(gathering):
            raise forbidden(self.t("gathering.manage-forbidden"))
        return gathering

    # ================================================================
    # Items

    def add_item(self, gathering_id: UUID4, data: GatheringItemCreate) -> GatheringItemOut:
        gathering = self.get_one(gathering_id)
        recipe = self._get_group_recipe(data.recipe_id)
        if data.assigned_user_id is not None:
            self._check_assignee(gathering, data.assigned_user_id)

        save = GatheringItemSave(
            gathering_id=gathering.id,
            recipe_id=recipe.id if recipe else None,
            title=recipe.name if recipe and recipe.name else data.title or "",
            note=data.note,
            added_by_id=self.user.id,
            assigned_user_id=data.assigned_user_id,
        )
        created = self.repos.gathering_items.create(save)
        return self._get_item(gathering.id, created.id)

    def update_item(self, gathering_id: UUID4, item_id: UUID4, data: GatheringItemUpdate) -> GatheringItemOut:
        gathering = self.get_one(gathering_id)
        item = self._get_editable_item(gathering, item_id)
        recipe = self._get_group_recipe(data.recipe_id)

        save = GatheringItemSave(
            gathering_id=gathering.id,
            recipe_id=recipe.id if recipe else None,
            title=recipe.name if recipe and recipe.name else data.title or "",
            note=data.note,
            added_by_id=item.added_by_id,
            assigned_user_id=item.assigned_user_id,
        )
        self.repos.gathering_items.update(item.id, save)
        return self._get_item(gathering.id, item.id)

    def assign_item(self, gathering_id: UUID4, item_id: UUID4, data: GatheringItemAssign) -> GatheringItemOut:
        gathering = self.get_one(gathering_id)
        item = self._get_item(gathering.id, item_id)
        if data.user_id is not None:
            self._check_assignee(gathering, data.user_id)

        self.repos.gathering_items.set_assignee(item.id, data.user_id)
        return self._get_item(gathering.id, item.id)

    def delete_item(self, gathering_id: UUID4, item_id: UUID4) -> GatheringItemOut:
        gathering = self.get_one(gathering_id)
        item = self._get_editable_item(gathering, item_id)
        self.repos.gathering_items.delete(item.id)
        return item

    def _get_item(self, gathering_id: UUID4, item_id: UUID4) -> GatheringItemOut:
        item = self.repos.gathering_items.get_in_gathering(gathering_id, item_id)
        if item is None:
            raise not_found(self.t("gathering.item-not-found"))
        return item

    def _get_editable_item(self, gathering: GatheringOut, item_id: UUID4) -> GatheringItemOut:
        item = self._get_item(gathering.id, item_id)
        if not self.can_edit_item(gathering, item):
            raise forbidden(self.t("gathering.item-forbidden"))
        return item

    def _get_group_recipe(self, recipe_id: UUID4 | None) -> RecipeSummary | None:
        """The recipe, which must belong to the gathering's group (the repos are scoped to it)."""
        if recipe_id is None:
            return None
        recipe = self.repos.recipes.get_one(recipe_id, "id", override_schema=RecipeSummary)
        if recipe is None:
            raise not_found(self.t("gathering.recipe-not-found"))
        return recipe

    def _check_assignee(self, gathering: GatheringOut, user_id: UUID4) -> None:
        if not self.is_in_audience(gathering, user_id):
            raise forbidden(self.t("gathering.assignee-not-in-audience"))
