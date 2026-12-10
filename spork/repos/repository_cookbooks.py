import re
from collections.abc import Iterable

from fastapi import HTTPException, status
from pydantic import UUID4
from slugify import slugify
from sqlalchemy import ColumnElement, func
from sqlalchemy.exc import IntegrityError

from spork.db.models.household.cookbook import CookBook
from spork.repos._utils import parse_uuid
from spork.repos.repository_generic import HouseholdRepositoryGeneric
from spork.schema.cookbook.cookbook import CookBookOut, CookBookSave
from spork.schema.response.responses import ErrorResponse


class RepositoryCookbooks(HouseholdRepositoryGeneric[CookBookOut, CookBook]):
    def create(self, data: CookBookSave | dict) -> CookBookOut:  # type: ignore[override]
        if isinstance(data, dict):
            data = CookBookSave(**data)
        data.slug = slugify(data.name)

        max_retries = 10
        for i in range(max_retries):
            try:
                return super().create(data)
            except IntegrityError:
                self.session.rollback()
                data.slug = slugify(f"{data.name} ({i + 1})")

        raise  # raise the last IntegrityError

    def find_id(self, value: str) -> UUID4 | None:
        """
        The id of the cookbook in this repo's scope that `value` names, trying in order its id, its slug and its
        name (ignoring case). Cookbooks can share a name, so a slug picks out the one it belongs to.
        """
        text = value.strip()
        conditions: list[ColumnElement[bool]] = []
        if (value_id := parse_uuid(text)) is not None:
            conditions.append(CookBook.id == value_id)
        conditions += [CookBook.slug == text, func.lower(CookBook.name) == text.lower()]
        return self.first_id_matching(*conditions)

    def create_many(self, data: Iterable[CookBookSave | dict]) -> list[CookBookOut]:  # type: ignore[override]
        return [self.create(entry) for entry in data]

    def update(self, match_value: str | int | UUID4, data: CookBookSave | dict) -> CookBookOut:  # type: ignore[override]
        if isinstance(data, dict):
            data = CookBookSave(**data)

        new_slug = slugify(data.name)
        if not (data.slug and re.match(rf"^({new_slug})(-\d+)?$", data.slug)):
            data.slug = new_slug

        max_retries = 10
        for i in range(max_retries):
            try:
                return super().update(match_value, data)
            except IntegrityError:
                self.session.rollback()
                data.slug = slugify(f"{data.name} ({i + 1})")

        raise  # raise the last IntegrityError

    def update_many(self, data: Iterable[CookBookOut | dict]) -> list[CookBookOut]:  # type: ignore[override]
        return [self.update(entry.id if isinstance(entry, CookBookOut) else entry["id"], entry) for entry in data]

    def patch(self, match_value: str | int | UUID4, data: CookBookSave | dict) -> CookBookOut:  # type: ignore[override]
        cookbook = self.get_one(match_value)
        if not cookbook:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail=ErrorResponse.respond(message="Not found."),
            )
        cookbook_data = cookbook.model_dump()

        if not isinstance(data, dict):
            data = data.model_dump()
        return self.update(match_value, cookbook_data | data)
