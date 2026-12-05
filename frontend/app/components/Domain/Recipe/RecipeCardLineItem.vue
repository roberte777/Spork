<template>
  <v-list-item
    :active="active"
    :to="recipeRoute"
    :class="{ 'cursor-pointer': !recipeRoute }"
  >
    <template #prepend>
      <v-avatar
        class="recipe-thumbnail"
        width="48"
        height="48"
      >
        <RecipeCardImage
          tiny
          :recipe-id="recipe.id"
          :slug="recipe.slug"
          :image-version="recipe.image"
          height="48"
          min-height="0"
          :icon-size="40"
        />
      </v-avatar>
    </template>

    <v-list-item-title class="text-truncate recipe-line-title">
      {{ recipe.name }}
    </v-list-item-title>
    <v-list-item-subtitle v-if="$slots.subtitle">
      <slot name="subtitle" />
    </v-list-item-subtitle>

    <template
      v-if="$slots.append"
      #append
    >
      <slot name="append" />
    </template>
  </v-list-item>
</template>

<script setup lang="ts">
import RecipeCardImage from "./RecipeCardImage.vue";
import type { RecipeSummary } from "~/lib/api/types/recipe";

interface Props {
  recipe: RecipeSummary;
  active?: boolean;
  disableLink?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  active: false,
  disableLink: false,
});

const auth = useSporkAuth();
const route = useRoute();

const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const recipeRoute = computed(() => {
  if (props.disableLink || !props.recipe.slug) {
    return undefined;
  }

  return `/g/${groupSlug.value}/r/${props.recipe.slug}`;
});
</script>

<style scoped>
/* the image sizes itself from its own aspect ratio, so stretch it to cover the thumbnail */
.recipe-thumbnail {
  border-radius: 12px;
}

.recipe-thumbnail :deep(.v-img),
.recipe-thumbnail :deep(.sp-recipe-image) {
  width: 100%;
  height: 100%;
}

.recipe-line-title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1rem;
}
</style>
