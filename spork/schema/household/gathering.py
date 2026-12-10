import datetime
from enum import StrEnum
from typing import Annotated, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import UUID4, ConfigDict, Field, StringConstraints, field_validator, model_validator
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from spork.db.models.household import Gathering, GatheringItem
from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel
from spork.schema.recipe.recipe import RecipeSummary
from spork.schema.user.user import UserSummary

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class GatheringAudience(StrEnum):
    """Who can see and contribute to a gathering: the owning household, or every household in the group."""

    household = "household"
    group = "group"


def validate_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as e:
        raise ValueError(f"unknown timezone: {value}") from e
    return value


def gathering_is_past(date: datetime.date, timezone: str, now: datetime.datetime | None = None) -> bool:
    """A gathering is past once its date has ended in its own timezone."""
    try:
        tz = ZoneInfo(timezone)
    except ZoneInfoNotFoundError, ValueError:
        tz = ZoneInfo("UTC")
    now = now or datetime.datetime.now(datetime.UTC)
    return date < now.astimezone(tz).date()


class GatheringCreate(SporkModel):
    name: NonEmptyStr
    date: datetime.date
    start_time: datetime.time | None = None
    timezone: str
    location: str | None = None
    description: str | None = None
    audience: GatheringAudience = GatheringAudience.household

    _validate_timezone = field_validator("timezone")(validate_timezone)


class GatheringUpdate(GatheringCreate):
    pass


class GatheringSave(GatheringCreate):
    group_id: UUID4
    household_id: UUID4
    created_by_id: UUID4 | None = None


class GatheringHousehold(SporkOutModel):
    id: UUID4
    name: str
    model_config = ConfigDict(from_attributes=True)


class GatheringItemCreate(SporkModel):
    """A recipe from the gathering's group, or a free-text entry with a title."""

    recipe_id: UUID4 | None = None
    title: str | None = None
    note: str | None = None
    assigned_user_id: UUID4 | None = None

    @model_validator(mode="after")
    def recipe_or_title(self) -> Self:
        if self.title is not None:
            self.title = self.title.strip() or None
        if self.recipe_id is None and not self.title:
            raise ValueError("`recipeId` or `title` must be provided")
        return self


class GatheringItemUpdate(SporkModel):
    """Changes the content of an item; who it's assigned to changes through GatheringItemAssign."""

    recipe_id: UUID4 | None = None
    title: str | None = None
    note: str | None = None

    @model_validator(mode="after")
    def recipe_or_title(self) -> Self:
        if self.title is not None:
            self.title = self.title.strip() or None
        if self.recipe_id is None and not self.title:
            raise ValueError("`recipeId` or `title` must be provided")
        return self


class GatheringItemAssign(SporkModel):
    """Assign an item to an audience member, or pass null to unassign it."""

    user_id: UUID4 | None = None


class GatheringItemSave(SporkModel):
    gathering_id: UUID4
    recipe_id: UUID4 | None = None
    title: str
    note: str | None = None
    added_by_id: UUID4 | None = None
    assigned_user_id: UUID4 | None = None


class GatheringItemOut(SporkOutModel):
    id: UUID4
    gathering_id: UUID4
    recipe_id: UUID4 | None = None
    recipe: RecipeSummary | None = None
    title: str
    note: str | None = None
    added_by_id: UUID4 | None = None
    added_by: UserSummary | None = None
    assigned_user_id: UUID4 | None = None
    assigned_user: UserSummary | None = None
    created_at: datetime.datetime | None = None
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [
            selectinload(GatheringItem.recipe).options(*RecipeSummary.loader_options()),
            joinedload(GatheringItem.added_by),
            joinedload(GatheringItem.assigned_user),
        ]


class _GatheringBase(SporkOutModel):
    id: UUID4
    group_id: UUID4
    household_id: UUID4
    household: GatheringHousehold
    created_by_id: UUID4 | None = None
    created_by: UserSummary | None = None
    name: str
    date: datetime.date
    start_time: datetime.time | None = None
    timezone: str
    location: str | None = None
    audience: GatheringAudience
    is_past: bool = False
    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def set_is_past(self) -> Self:
        self.is_past = gathering_is_past(self.date, self.timezone)
        return self


class GatheringOut(_GatheringBase):
    description: str | None = None
    items: list[GatheringItemOut] = Field(default_factory=list)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [
            joinedload(Gathering.household),
            joinedload(Gathering.created_by),
            selectinload(Gathering.items).options(*GatheringItemOut.loader_options()),
        ]


class GatheringSummary(_GatheringBase):
    """A gathering as the list page shows it, with item counts instead of the items."""

    item_count: int = 0
    unclaimed_count: int = 0

    @classmethod
    def from_out(cls, gathering: GatheringOut) -> GatheringSummary:
        data = gathering.model_dump(exclude={"items", "description"})
        return cls(
            **data,
            item_count=len(gathering.items),
            unclaimed_count=sum(1 for item in gathering.items if item.assigned_user_id is None),
        )


class GatheringAudienceMember(SporkOutModel):
    """A user who can see a gathering and be assigned its items."""

    id: UUID4
    full_name: str
    username: str
    household_id: UUID4
    household_name: str


class GatheringRecipeUsage(SporkOutModel):
    """How many gatherings in the group reference a recipe."""

    count: int
