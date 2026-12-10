import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, String, Time, orm
from sqlalchemy.orm import Mapped, mapped_column

from .._model_base import BaseMixins, FilterableColumn, SqlAlchemyBase
from .._model_utils.auto_init import AutoInitOptions, auto_init
from .._model_utils.guid import GUID

if TYPE_CHECKING:
    from ..group import Group
    from ..recipe import RecipeModel
    from ..users import User
    from .household import Household


class Gathering(SqlAlchemyBase, BaseMixins):
    """A single-day get-together whose audience collects the recipes and other items they plan to bring."""

    __tablename__ = "gatherings"

    id: FilterableColumn[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)

    group_id: FilterableColumn[GUID] = mapped_column(GUID, ForeignKey("groups.id"), nullable=False, index=True)
    group: Mapped[Group] = orm.relationship("Group", back_populates="gatherings")
    household_id: FilterableColumn[GUID] = mapped_column(GUID, ForeignKey("households.id"), nullable=False, index=True)
    household: Mapped[Household] = orm.relationship("Household", back_populates="gatherings")

    # Null once the creator is deleted; household managers keep control of the gathering
    created_by_id: FilterableColumn[GUID | None] = mapped_column(GUID, ForeignKey("users.id"), index=True)
    created_by: Mapped[User | None] = orm.relationship("User", foreign_keys=[created_by_id])

    name: FilterableColumn[str] = mapped_column(String, nullable=False)
    # Wall-clock date and time in `timezone`, an IANA name such as "America/Chicago"
    date: FilterableColumn[datetime.date] = mapped_column(Date, nullable=False, index=True)
    start_time: FilterableColumn[datetime.time | None] = mapped_column(Time, nullable=True)
    timezone: Mapped[str] = mapped_column(String, nullable=False)
    location: FilterableColumn[str | None] = mapped_column(String, nullable=True)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    # "household" or "group"; see GatheringAudience
    audience: FilterableColumn[str] = mapped_column(String, nullable=False, default="household")

    items: Mapped[list[GatheringItem]] = orm.relationship(
        "GatheringItem",
        back_populates="gathering",
        cascade="all, delete-orphan",
        order_by="(GatheringItem.created_at, GatheringItem.id)",
    )

    model_config = AutoInitOptions(exclude={"items", "group", "household", "created_by"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass


class GatheringItem(SqlAlchemyBase, BaseMixins):
    """A recipe or free-text entry on a gathering, optionally assigned to the person bringing it."""

    __tablename__ = "gathering_items"

    id: FilterableColumn[GUID] = mapped_column(GUID, primary_key=True, default=GUID.generate)

    gathering_id: FilterableColumn[GUID] = mapped_column(GUID, ForeignKey("gatherings.id"), nullable=False, index=True)
    gathering: Mapped[Gathering] = orm.relationship("Gathering", back_populates="items")

    recipe_id: FilterableColumn[GUID | None] = mapped_column(GUID, ForeignKey("recipes.id"), index=True)
    recipe: Mapped[RecipeModel | None] = orm.relationship("RecipeModel", back_populates="gathering_items")

    title: FilterableColumn[str] = mapped_column(String, nullable=False)
    note: Mapped[str | None] = mapped_column(String, nullable=True)

    # Null once the user is deleted ("former member")
    added_by_id: FilterableColumn[GUID | None] = mapped_column(GUID, ForeignKey("users.id"), index=True)
    added_by: Mapped[User | None] = orm.relationship("User", foreign_keys=[added_by_id])
    # Null means unclaimed
    assigned_user_id: FilterableColumn[GUID | None] = mapped_column(GUID, ForeignKey("users.id"), index=True)
    assigned_user: Mapped[User | None] = orm.relationship("User", foreign_keys=[assigned_user_id])

    model_config = AutoInitOptions(exclude={"gathering", "recipe", "added_by", "assigned_user"})

    @auto_init()
    def __init__(self, **_) -> None:
        pass
