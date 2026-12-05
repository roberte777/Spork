<template>
  <header class="rp-header">
    <RecipePageInfoCard
      v-if="!isEditMode"
      :recipe="recipe"
      :recipe-scale="recipeScale"
      :landscape="landscape"
    >
      <template #actions>
        <RecipeActionMenu
          :recipe="recipe"
          :slug="recipe.slug"
          :recipe-scale="recipeScale"
          :can-edit="canEditRecipe"
          :name="recipe.name"
          :logged-in="isOwnGroup"
          :open="false"
          :recipe-id="recipe.id"
          @edit="setMode(PageMode.EDIT)"
          @print="printRecipe"
        />
      </template>
    </RecipePageInfoCard>

    <template v-else>
      <div class="rp-header__edit">
        <span class="sp-eyebrow">{{ $t("recipe-page.editing") }}</span>
        <h1 class="rp-header__title">
          {{ recipe.name || $t("recipe.recipe-name") }}
        </h1>
        <BaseSquiggle
          class="rp-header__squiggle"
          :width="104"
        />
      </div>
      <RecipeActionMenu
        :recipe="recipe"
        :slug="recipe.slug"
        :recipe-scale="recipeScale"
        :can-edit="canEditRecipe"
        :name="recipe.name"
        :logged-in="isOwnGroup"
        open
        :recipe-id="recipe.id"
        @close="$emit('close')"
        @json="toggleEditMode()"
        @save="$emit('save')"
        @delete="$emit('delete')"
      />
    </template>
  </header>
</template>

<script setup lang="ts">
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useRecipePermissions } from "~/composables/recipes";
import RecipePageInfoCard from "~/components/Domain/Recipe/RecipePage/RecipePageParts/RecipePageInfoCard.vue";
import RecipeActionMenu from "~/components/Domain/Recipe/RecipeActionMenu.vue";
import { useUserApi } from "~/composables/api";
import type { HouseholdSummary } from "~/lib/api/types/household";
import type { RecipeOut } from "~/lib/api/types/recipe";
import { usePageState, usePageUser, PageMode } from "~/composables/recipe-page/shared-state";

interface Props {
  recipe: RecipeOut;
  recipeScale?: number;
  landscape?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  recipeScale: 1,
  landscape: false,
});

defineEmits(["save", "delete", "print", "close"]);

const { setMode, toggleEditMode, isEditMode } = usePageState(props.recipe.slug);
const { user } = usePageUser();
const { isOwnGroup } = useLoggedInState();

const recipeHousehold = ref<HouseholdSummary>();
if (user) {
  const userApi = useUserApi();
  userApi.households.getOne(props.recipe.householdId).then(({ data }) => {
    recipeHousehold.value = data || undefined;
  });
}
const { canEditRecipe } = useRecipePermissions(props.recipe, recipeHousehold, user);

function printRecipe() {
  window.print();
}
</script>

<style scoped>
.rp-header__edit {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding-top: 12px;
}

.rp-header__title {
  margin: 2px 0 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.9rem, 1.3rem + 1.8vw, 2.6rem);
  line-height: 1.08;
  letter-spacing: -0.025em;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.rp-header__squiggle {
  margin-top: 4px;
  color: var(--sp-primary);
}
</style>
