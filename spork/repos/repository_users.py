import random
import shutil

from pydantic import UUID4, BaseModel
from sqlalchemy import select, update

from spork.assets import users as users_assets
from spork.db.models.recipe.recipe import RecipeModel
from spork.db.models.users.user_to_recipe import UserToRecipe
from spork.schema.user.user import PrivateUser, UserRatingOut

from ..db.models.users import User
from .repository_gatherings import release_user_from_gatherings, unassign_items_outside_audience
from .repository_generic import GroupRepositoryGeneric


class RepositoryUsers(GroupRepositoryGeneric[PrivateUser, User]):
    def update_password(self, id, password: str):
        entry = self._query_one(match_value=id)
        entry.update_password(password)
        self.session.commit()

        return self.schema.model_validate(entry)

    def create(self, user: PrivateUser | dict):  # type: ignore
        new_user = super().create(user)

        # Select Random Image
        all_images = [
            users_assets.img_random_1,
            users_assets.img_random_2,
            users_assets.img_random_3,
        ]
        random_image = random.choice(all_images)
        shutil.copyfile(random_image, new_user.directory() / "profile.webp")

        return new_user

    def update(self, match_value: str | int | UUID4, new_data: dict | BaseModel) -> PrivateUser:
        before = self._query_one(match_value)
        old_scope = (before.group_id, before.household_id)

        updated = super().update(match_value, new_data)

        if (updated.group_id, updated.household_id) != old_scope:
            # A user who moves can no longer bring items to gatherings they've left the audience of
            unassign_items_outside_audience(self.session, user_id=updated.id)
            self.session.commit()

        return updated

    def delete(self, value: str | UUID4, match_key: str | None = None) -> PrivateUser:
        user = self._query_one(value, match_key)
        self._reassign_recipes(user)
        release_user_from_gatherings(self.session, user.id)
        entry = super().delete(value, match_key)
        # Delete the user's directory
        shutil.rmtree(PrivateUser.get_directory(value))
        return entry

    def _reassign_recipes(self, user: User) -> None:
        """
        Gives the recipes of the user to another user of the group that holds each recipe.
        A recipe gets its household from its owner, so the query prefers a user of the same household.
        """
        stmt = select(RecipeModel.group_id).filter(RecipeModel.user_id == user.id).distinct()
        for group_id in self.session.execute(stmt).scalars().all():
            owner_stmt = (
                select(User)
                .filter(User.group_id == group_id, User.id != user.id)
                .order_by(
                    (User.household_id == user.household_id).desc().nulls_last(),
                    User.admin.desc().nulls_last(),
                    User.can_manage_household.desc().nulls_last(),
                    User.created_at.asc().nulls_last(),
                )
                .limit(1)
            )
            new_owner = self.session.execute(owner_stmt).scalars().one_or_none()
            if new_owner is None:
                continue

            self.session.execute(
                update(RecipeModel)
                .where(RecipeModel.user_id == user.id, RecipeModel.group_id == group_id)
                .values(user_id=new_owner.id)
            )

    def get_by_username(self, username: str) -> PrivateUser | None:
        stmt = select(User).filter(User.username == username)
        dbuser = self.session.execute(stmt).scalars().one_or_none()
        return None if dbuser is None else self.schema.model_validate(dbuser)

    def get_locked_users(self) -> list[PrivateUser]:
        stmt = select(User).filter(User.locked_at != None)  # noqa E711
        results = self.session.execute(stmt).scalars().all()
        return [self.schema.model_validate(x) for x in results]


class RepositoryUserRatings(GroupRepositoryGeneric[UserRatingOut, UserToRecipe]):
    # Since users can post events on recipes that belong to other households,
    # this is a group repository, rather than a household repository.

    def get_by_user(self, user_id: UUID4, favorites_only=False) -> list[UserRatingOut]:
        stmt = select(UserToRecipe).filter(UserToRecipe.user_id == user_id)
        if favorites_only:
            stmt = stmt.filter(UserToRecipe.is_favorite)

        results = self.session.execute(stmt).scalars().all()
        return [self.schema.model_validate(x) for x in results]

    def get_by_recipe(self, recipe_id: UUID4, favorites_only=False) -> list[UserRatingOut]:
        stmt = select(UserToRecipe).filter(UserToRecipe.recipe_id == recipe_id)
        if favorites_only:
            stmt = stmt.filter(UserToRecipe.is_favorite)

        results = self.session.execute(stmt).scalars().all()
        return [self.schema.model_validate(x) for x in results]

    def get_by_user_and_recipe(self, user_id: UUID4, recipe_id: UUID4) -> UserRatingOut | None:
        stmt = select(UserToRecipe).filter(UserToRecipe.user_id == user_id, UserToRecipe.recipe_id == recipe_id)
        result = self.session.execute(stmt).scalars().one_or_none()
        return None if result is None else self.schema.model_validate(result)
