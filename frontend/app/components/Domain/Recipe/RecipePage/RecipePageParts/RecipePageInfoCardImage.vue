<template>
  <button
    type="button"
    class="rp-photo sp-zoom-media d-print-none"
    :aria-label="$t('recipe-page.view-photo')"
    v-bind="$attrs"
    @click="openLightbox"
  >
    <img
      :key="imageKey"
      :src="recipeImageUrl"
      :alt="$t('recipe-page.photo-of', { name: recipe.name })"
      class="rp-photo__img"
      decoding="async"
      @error="onError"
    >
  </button>
  <RecipeImageLightbox
    v-if="lightboxOpen"
    v-model="lightboxOpen"
    v-model:index="lightboxIndex"
    :items="lightboxItems"
  />
</template>

<script setup lang="ts">
import { useStaticRoutes } from "~/composables/api";
import { usePageState } from "~/composables/recipe-page/shared-state";
import { useRecipeLightboxItems } from "~/composables/recipe-page/use-recipe-lightbox-items";
import type { RecipeOut } from "~/lib/api/types/recipe";

defineOptions({ inheritAttrs: false });

interface Props {
  recipe: RecipeOut;
}
const props = defineProps<Props>();
const emit = defineEmits<{ error: [] }>();

const display = useDisplay();
const { recipeImage, recipeSmallImage } = useStaticRoutes();
const { imageKey } = usePageState(props.recipe.slug);

const lightboxOpen = ref(false);
const lightboxIndex = ref(0);

const { buildItems } = useRecipeLightboxItems();
const lightboxItems = computed(() => buildItems(props.recipe.id, {
  heroUrl: recipeFullImageUrl.value,
  heroAlt: props.recipe.name,
  assets: props.recipe.assets,
}));

function openLightbox() {
  lightboxIndex.value = 0;
  lightboxOpen.value = true;
}

function onError() {
  emit("error");
}

const recipeFullImageUrl = computed(() => {
  return recipeImage(props.recipe.id, props.recipe.image, imageKey.value);
});

const recipeImageUrl = computed(() => {
  return display.xs.value
    ? recipeSmallImage(props.recipe.id, props.recipe.image, imageKey.value)
    : recipeFullImageUrl.value;
});
</script>

<style scoped>
.rp-photo {
  display: block;
  width: 100%;
  padding: 0;
  border: 0;
  overflow: hidden;
  background: var(--sp-foam);
  cursor: zoom-in;
  transition: transform var(--sp-dur-fast) var(--sp-ease-pop);
}

.rp-photo:active {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
}

.rp-photo__img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>
