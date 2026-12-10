from pydantic import UUID4
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session, aliased, joinedload

from spork.db.models.household.gathering import Gathering, GatheringItem
from spork.db.models.users import User
from spork.repos.repository_generic import GroupRepositoryGeneric, RepositoryGeneric
from spork.schema.household.gathering import GatheringAudience, GatheringItemOut, GatheringOut


def unassign_items_outside_audience(
    session: Session, *, gathering_id: UUID4 | None = None, user_id: UUID4 | None = None
) -> int:
    """
    Clears the assignee of every item whose assignee is no longer in its gathering's audience: they left
    the group, or the audience is the household and they are in another household. Narrow it to one
    gathering or one user. Doesn't commit.
    """
    g = aliased(Gathering)
    u = aliased(User)
    outside_audience = (
        select(g.id)
        .join(u, u.id == GatheringItem.assigned_user_id)
        .where(
            g.id == GatheringItem.gathering_id,
            or_(
                u.group_id != g.group_id,
                u.household_id.is_(None),
                and_(g.audience == GatheringAudience.household.value, u.household_id != g.household_id),
            ),
        )
        .exists()
    )

    stmt = update(GatheringItem).where(GatheringItem.assigned_user_id.is_not(None), outside_audience)
    if gathering_id is not None:
        stmt = stmt.where(GatheringItem.gathering_id == gathering_id)
    if user_id is not None:
        stmt = stmt.where(GatheringItem.assigned_user_id == user_id)

    result = session.execute(stmt.values(assigned_user_id=None).execution_options(synchronize_session=False))
    return result.rowcount  # type: ignore[attr-defined]


def release_user_from_gatherings(session: Session, user_id: UUID4) -> None:
    """
    Detaches a user who is about to be deleted: their items go back to unclaimed, items they added show
    as from a former member, and gatherings they created stay with the household. Doesn't commit.
    """
    no_sync = {"synchronize_session": False}
    session.execute(
        update(GatheringItem)
        .where(GatheringItem.assigned_user_id == user_id)
        .values(assigned_user_id=None)
        .execution_options(**no_sync)
    )
    session.execute(
        update(GatheringItem)
        .where(GatheringItem.added_by_id == user_id)
        .values(added_by_id=None)
        .execution_options(**no_sync)
    )
    session.execute(
        update(Gathering)
        .where(Gathering.created_by_id == user_id)
        .values(created_by_id=None)
        .execution_options(**no_sync)
    )


class RepositoryGatherings(GroupRepositoryGeneric[GatheringOut, Gathering]):
    """Gatherings of one group. Which of them a user can see is decided by GatheringService."""

    def get_visible(self, household_id: UUID4) -> list[GatheringOut]:
        """Gatherings owned by `household_id`, plus every group-audience gathering, soonest first."""
        stmt = (
            self._query()
            .filter_by(**self._filter_builder())
            .where(
                or_(
                    Gathering.household_id == household_id,
                    Gathering.audience == GatheringAudience.group.value,
                )
            )
            .order_by(Gathering.date.asc(), Gathering.start_time.asc().nulls_first(), Gathering.created_at.asc())
        )
        return [self.schema.model_validate(x) for x in self.session.execute(stmt).unique().scalars().all()]

    def count_with_recipe(self, recipe_id: UUID4) -> int:
        """How many gatherings in the group have an item referencing the recipe."""
        stmt = (
            select(func.count(func.distinct(GatheringItem.gathering_id)))
            .join(Gathering, Gathering.id == GatheringItem.gathering_id)
            .where(GatheringItem.recipe_id == recipe_id)
        )
        if self.group_id:
            stmt = stmt.where(Gathering.group_id == self.group_id)
        return self.session.execute(stmt).scalar_one()

    def get_audience(self, gathering: GatheringOut) -> list[User]:
        """Users who can see the gathering and be assigned its items."""
        stmt = select(User).options(joinedload(User.household)).where(User.group_id == gathering.group_id)
        if gathering.audience == GatheringAudience.household:
            stmt = stmt.where(User.household_id == gathering.household_id)
        stmt = stmt.order_by(User.full_name.asc())
        return list(self.session.execute(stmt).unique().scalars().all())

    def unassign_outside_audience(self, gathering_id: UUID4) -> int:
        count = unassign_items_outside_audience(self.session, gathering_id=gathering_id)
        self.session.commit()
        return count


class RepositoryGatheringItems(RepositoryGeneric[GatheringItemOut, GatheringItem]):
    """Items are reached through their gathering, which GatheringService has already checked."""

    def get_in_gathering(self, gathering_id: UUID4, item_id: UUID4) -> GatheringItemOut | None:
        stmt = self._query().where(GatheringItem.gathering_id == gathering_id, GatheringItem.id == item_id)
        item = self.session.execute(stmt).unique().scalars().one_or_none()
        return None if item is None else self.schema.model_validate(item)

    def set_assignee(self, item_id: UUID4, user_id: UUID4 | None) -> GatheringItemOut:
        entry = self._query_one(item_id)
        entry.assigned_user_id = user_id  # type: ignore[assignment]
        self.session.commit()
        self.session.refresh(entry)
        return self.schema.model_validate(entry)
