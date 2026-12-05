from datetime import datetime

from pydantic import UUID4, ConfigDict, field_validator
from sqlalchemy.orm import joinedload
from sqlalchemy.orm.interfaces import LoaderOption

from spork.db.models.recipe import RecipeComment
from spork.db.models.recipe.recipe import RecipeModel
from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel, UpdatedAtField
from spork.schema.response.pagination import PaginationBase


class RecipeCommentUser(SporkModel):
    id: UUID4
    username: str | None = None
    admin: bool
    full_name: str | None = None
    model_config = ConfigDict(from_attributes=True)


def validate_comment_text(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("comment text must not be empty")
    return stripped


class RecipeCommentCreate(SporkModel):
    recipe_id: UUID4
    text: str

    _validate_text = field_validator("text")(validate_comment_text)


class RecipeCommentSave(RecipeCommentCreate):
    user_id: UUID4


class RecipeCommentUpdate(SporkModel):
    id: UUID4
    text: str

    _validate_text = field_validator("text")(validate_comment_text)


class RecipeCommentOut(SporkOutModel):
    id: UUID4
    recipe_id: UUID4
    text: str
    created_at: datetime
    updated_at: datetime = UpdatedAtField(...)
    user_id: UUID4
    user: RecipeCommentUser
    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def loader_options(cls) -> list[LoaderOption]:
        return [
            joinedload(RecipeComment.user),
            joinedload(RecipeComment.recipe).joinedload(RecipeModel.user),
        ]


class RecipeCommentPagination(PaginationBase):
    items: list[RecipeCommentOut]
