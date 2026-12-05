<template>
  <div class="rp-switches">
    <div
      v-for="(_, key) in model"
      :key="key"
      class="rp-switches__item"
    >
      <v-switch
        v-model="model[key]"
        color="primary"
        density="compact"
        inset
        :disabled="key == 'locked' && !isOwner"
        :label="labels[key]"
        :messages="key === 'public' ? $t('recipe.public-recipe-visibility-note') : undefined"
        :hide-details="key === 'public' ? 'auto' : true"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import type { RecipeSettings } from "~/lib/api/types/recipe";
import { useI18n } from "#imports";

defineProps<{ isOwner?: boolean }>();

const model = defineModel<RecipeSettings>({ required: true });

const i18n = useI18n();
const labels: Record<keyof RecipeSettings, string> = {
  public: i18n.t("recipe.public-recipe"),
  showNutrition: i18n.t("recipe.show-nutrition-values"),
  showAssets: i18n.t("asset.show-assets"),
  landscapeView: i18n.t("recipe.landscape-view-coming-soon"),
  disableComments: i18n.t("recipe.disable-comments"),
  locked: i18n.t("recipe.locked"),
};
</script>

<style scoped>
.rp-switches__item + .rp-switches__item {
  margin-top: 2px;
}

.rp-switches__item :deep(.v-messages) {
  max-width: 36ch;
  padding-inline-start: 4px;
}
</style>
