from functools import cached_property

from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from spork.db.models.household.cookbook import CookBook
from spork.repos.all_repositories import get_repositories
from spork.repos.repository_generic import RepositoryGeneric
from spork.repos.repository_recipes import RepositoryRecipes
from spork.routes._base import BaseCrudController
from spork.routes._base.mixins import HttpRepo
from spork.schema.cookbook.cookbook import CookBookOut
from spork.schema.recipe import RecipeOut
from spork.schema.recipe.recipe import (
    RecipeCreate,
)
from spork.services.recipe.recipe_service import RecipeService


class JSONBytes(JSONResponse):
    """
    JSONBytes overrides the render method to return the bytes instead of a string.
    You can use this when you want to use orjson and bypass the jsonable_encoder
    """

    media_type = "application/json"

    def render(self, content: bytes) -> bytes:
        return content


class FormatResponse(BaseModel):
    jjson: list[str] = Field(..., alias="json")
    zip: list[str]


class BaseRecipeController(BaseCrudController):
    @cached_property
    def recipes(self) -> RepositoryRecipes:
        return self.repos.recipes

    @cached_property
    def group_recipes(self) -> RepositoryRecipes:
        return get_repositories(self.session, group_id=self.group_id, household_id=None).recipes

    @cached_property
    def group_cookbooks(self) -> RepositoryGeneric[CookBookOut, CookBook]:
        return get_repositories(self.session, group_id=self.group_id, household_id=None).cookbooks

    @cached_property
    def service(self) -> RecipeService:
        return RecipeService(self.repos, self.user, self.household, translator=self.translator)

    @cached_property
    def mixins(self):
        return HttpRepo[RecipeCreate, RecipeOut, RecipeOut](self.recipes, self.logger)
