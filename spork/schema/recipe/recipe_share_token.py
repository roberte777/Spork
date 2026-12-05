from datetime import UTC, datetime, timedelta

from pydantic import UUID4, ConfigDict, Field
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel

from ...db.models.recipe import RecipeShareTokenModel
from .recipe import RecipeOut


def defaut_expires_at_time() -> datetime:
    return datetime.now(UTC) + timedelta(days=30)


class RecipeShareTokenCreate(SporkModel):
    recipe_id: UUID4
    expires_at: datetime = Field(default_factory=defaut_expires_at_time)

    @property
    def is_expired(self) -> bool:
        return self.expires_at < datetime.now(UTC)


class RecipeShareTokenSave(RecipeShareTokenCreate):
    group_id: UUID4


class RecipeShareTokenSummary(RecipeShareTokenSave, SporkOutModel):
    id: UUID4
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class RecipeShareTokenOut(RecipeShareTokenSummary):
    recipe: RecipeOut
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        # Reuse the recipe's loaders so independent collections are fetched separately,
        # rather than multiplying ingredients, instructions, notes, tags, etc. in one query.
        return [selectinload(RecipeShareTokenModel.recipe).options(*RecipeOut.loader_options())]
