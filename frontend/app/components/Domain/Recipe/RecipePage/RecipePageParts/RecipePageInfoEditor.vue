<template>
  <div class="rp-info-edit">
    <v-text-field
      v-model="recipe.name"
      class="rp-info-edit__name"
      :label="$t('recipe.recipe-name')"
      :rules="[validators.required]"
      hide-details="auto"
    />

    <div class="rp-info-edit__yield">
      <v-number-input
        :model-value="recipe.recipeServings"
        :min="0"
        :precision="null"
        :label="$t('recipe.servings')"
        control-variant="hidden"
        hide-details
        @update:model-value="recipe.recipeServings = $event"
      />
      <v-number-input
        :model-value="recipe.recipeYieldQuantity"
        :min="0"
        :precision="null"
        :label="$t('recipe.yield')"
        control-variant="hidden"
        hide-details
        @update:model-value="recipe.recipeYieldQuantity = $event"
      />
      <v-text-field
        v-model="recipe.recipeYield"
        class="rp-info-edit__yield-text"
        :label="$t('recipe.yield-text')"
        hide-details
      />
    </div>

    <div class="rp-info-edit__times">
      <RecipeTimeInput
        v-model:seconds="recipe.totalTimeSeconds"
        v-model:text="recipe.totalTime"
        :label="$t('recipe.total-time')"
        variant="filled"
      />
      <RecipeTimeInput
        v-model:seconds="recipe.prepTimeSeconds"
        v-model:text="recipe.prepTime"
        :label="$t('recipe.prep-time')"
        variant="filled"
      />
      <RecipeTimeInput
        v-model:seconds="recipe.performTimeSeconds"
        v-model:text="recipe.performTime"
        :label="$t('recipe.perform-time')"
        variant="filled"
      />
    </div>

    <v-textarea
      v-model="recipe.description"
      auto-grow
      rows="3"
      :label="$t('recipe.description')"
      hide-details
    />
  </div>
</template>

<script setup lang="ts">
import RecipeTimeInput from "~/components/Domain/Recipe/RecipeTimeInput.vue";
import { validators } from "~/composables/use-validators";
import type { RecipeOut } from "~/lib/api/types/recipe";

const recipe = defineModel<RecipeOut>({ required: true });
</script>

<style scoped>
.rp-info-edit {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.rp-info-edit__name :deep(input) {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.35rem;
}

.rp-info-edit__yield {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr)) minmax(0, 2fr);
  gap: 12px;
}

@media (max-width: 599.98px) {
  .rp-info-edit__yield {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .rp-info-edit__yield-text {
    grid-column: 1 / -1;
  }
}

.rp-info-edit__times {
  display: grid;
  gap: 4px;
  padding: 12px 14px 4px;
  border-radius: var(--sp-radius-md);
  border: 1px dashed var(--sp-line-strong);
}
</style>
