<template>
  <!-- Editing: the selectors, then nutrition and assets -->
  <div
    v-if="isEditForm"
    class="rp-org-edit"
  >
    <div class="rp-org-edit__selectors">
      <div class="rp-org-edit__field">
        <RecipeOrganizerSelector
          v-model="recipe.recipeCategory"
          :return-object="true"
          :show-add="true"
          selector-type="categories"
        />
      </div>
      <div class="rp-org-edit__field">
        <RecipeOrganizerSelector
          v-model="recipe.tags"
          :return-object="true"
          :show-add="true"
          selector-type="tags"
        />
      </div>
      <div class="rp-org-edit__field">
        <RecipeOrganizerSelector
          v-model="recipe.tools"
          selector-type="tools"
        />
      </div>
    </div>
    <div class="rp-org-edit__extras">
      <RecipeNutrition
        v-if="recipe.settings.showNutrition"
        v-model="recipe.nutrition"
        :edit="isEditForm"
      />
      <RecipeAssets
        v-if="recipe.settings.showAssets"
        v-model="recipe.assets"
        :edit="isEditForm"
        :slug="recipe.slug"
        :recipe-id="recipe.id"
        :hero-image-url="heroImageUrl"
        :hero-image-alt="recipe.name"
      />
    </div>
  </div>

  <!-- Reading: what it's filed under, the nutrition label and any attached files -->
  <section
    v-else-if="hasFiled || showNutrition || showAssets"
    class="rp-foot"
  >
    <div
      v-if="hasFiled"
      v-reveal="0"
      class="rp-filed sp-paper"
    >
      <span class="sp-eyebrow rp-filed__eyebrow">{{ $t("recipe-page.filed-under") }}</span>
      <div
        v-if="recipe.recipeCategory.length > 0"
        class="rp-filed__group"
      >
        <h3 class="rp-filed__label">
          {{ $t("recipe.categories") }}
        </h3>
        <RecipeChips
          :items="recipe.recipeCategory"
          v-bind="$attrs"
        />
      </div>
      <div
        v-if="recipe.tags.length > 0"
        class="rp-filed__group"
      >
        <h3 class="rp-filed__label">
          {{ $t("tag.tags") }}
        </h3>
        <RecipeChips
          :items="recipe.tags"
          url-prefix="tags"
          v-bind="$attrs"
        />
      </div>
    </div>
    <RecipeNutrition
      v-if="showNutrition"
      v-model="recipe.nutrition"
      v-reveal="1"
      :edit="false"
    />
    <RecipeAssets
      v-if="showAssets"
      v-model="recipe.assets"
      v-reveal="2"
      :edit="false"
      :slug="recipe.slug"
      :recipe-id="recipe.id"
      :hero-image-url="heroImageUrl"
      :hero-image-alt="recipe.name"
    />
  </section>
</template>

<script setup lang="ts">
import { usePageState } from "~/composables/recipe-page/shared-state";
import { useStaticRoutes } from "~/composables/api";
import type { RecipeOut } from "~/lib/api/types/recipe";
import RecipeOrganizerSelector from "@/components/Domain/Recipe/RecipeOrganizerSelector.vue";
import RecipeNutrition from "~/components/Domain/Recipe/RecipeNutrition.vue";
import RecipeChips from "@/components/Domain/Recipe/RecipeChips.vue";
import RecipeAssets from "@/components/Domain/Recipe/RecipeAssets.vue";

// listeners (item-selected) go to the chips, not to the wrapper
defineOptions({ inheritAttrs: false });

const recipe = defineModel<RecipeOut>({ required: true });
const { isEditForm, imageKey } = usePageState(recipe.value.slug);
const { recipeImage } = useStaticRoutes();

const heroImageUrl = computed(() => recipe.value.image ? recipeImage(recipe.value.id, recipe.value.image, imageKey.value) : undefined);

const hasFiled = computed(() => recipe.value.recipeCategory.length > 0 || recipe.value.tags.length > 0);
const showNutrition = computed(() =>
  !!recipe.value.settings?.showNutrition
  && Object.values(recipe.value.nutrition ?? {}).some(value => value !== null && value !== undefined && `${value}`.trim() !== ""),
);
const showAssets = computed(() => !!recipe.value.settings?.showAssets && (recipe.value.assets?.length ?? 0) > 0);
</script>

<style scoped>
/* ---- Reading ---- */
.rp-foot {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
  gap: 20px;
  align-items: start;
  margin-top: 44px;
}

.rp-filed {
  padding: 18px 22px 22px;
}

.rp-filed__eyebrow {
  font-size: 1.3rem;
}

.rp-filed__group {
  margin-top: 12px;
}

.rp-filed__label {
  margin: 0 0 6px;
  font-family: var(--sp-font-body);
  font-weight: 800;
  font-size: 0.875rem;
  letter-spacing: 0.01em;
  color: var(--sp-ink-muted);
}

/* ---- Editing ---- */
.rp-org-edit__selectors {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
  gap: 16px 20px;
}

.rp-org-edit__extras {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr));
  gap: 20px;
  align-items: start;
  margin-top: 20px;
}

.rp-org-edit__extras:empty {
  display: none;
}
</style>
