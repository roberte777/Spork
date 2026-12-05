from spork.routes._base import BaseUserController, controller
from spork.routes._base.routers import UserAPIRouter
from spork.schema.recipe.recipe_comments import RecipeCommentOut

router = UserAPIRouter()


@controller(router)
class RecipeCommentsController(BaseUserController):
    @router.get("/{slug}/comments", response_model=list[RecipeCommentOut])
    def get_recipe_comments(self, slug: str):
        """Get all comments for a recipe"""
        recipe = self.repos.recipes.get_one(slug)
        return self.repos.comments.multi_query({"recipe_id": recipe.id})
