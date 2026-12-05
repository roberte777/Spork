<template>
  <v-img
    v-if="showImage"
    :height="height"
    cover
    :min-height="minHeight"
    max-height="fill-height"
    :src="getImage(recipeId)"
    class="sp-recipe-image"
    @click="$emit('click')"
    @load="fallBackImage = false"
    @error="fallBackImage = true"
  >
    <slot />
  </v-img>
  <div
    v-else
    class="sp-recipe-image sp-recipe-image--empty icon-slot"
    :style="placeholderStyle"
    @click="$emit('click')"
  >
    <BaseDoodle
      :name="art.doodle"
      :size="doodleSize"
      tint="none"
      class="sp-recipe-image__doodle"
    />
    <slot />
  </div>
</template>

<script setup lang="ts">
import { useStaticRoutes } from "~/composables/api";
import { placeholderArt, tintSoftColor } from "~/lib/recipe/sticker-tint";

interface Props {
  tiny?: boolean | null;
  small?: boolean | null;
  large?: boolean | null;
  iconSize?: number | string;
  slug?: string | null;
  recipeId: string;
  // Recipe.image is typed unknown in the generated API types, so callers
  // passing it directly cannot narrow to string here.
  imageVersion?: unknown;
  height?: number | string;
  minHeight?: number | string;
}
const props = withDefaults(defineProps<Props>(), {
  tiny: null,
  small: null,
  large: null,
  iconSize: 100,
  slug: null,
  imageVersion: null,
  height: "100%",
  minHeight: 125,
});

defineEmits<{
  click: [];
}>();

const { recipeImage, recipeSmallImage, recipeTinyImage } = useStaticRoutes();

const fallBackImage = ref(false);

// Recipes without an image have no image version, so there is nothing to fetch.
// Rendering the image anyway would only produce a 404 before falling back.
const showImage = computed(() => !!props.imageVersion && !fallBackImage.value);

// A recipe without a photo gets a soft tinted panel with a doodle, chosen from its id so it stays put
const art = computed(() => placeholderArt(props.recipeId || props.slug));

const doodleSize = computed(() => {
  const size = Number(props.iconSize) || 100;
  return Math.round(Math.min(96, Math.max(22, size * 0.62)));
});

const placeholderStyle = computed(() => {
  const toCss = (value: number | string) => (typeof value === "number" || /^\d+$/.test(value) ? `${value}px` : value);
  return {
    "--sp-placeholder-bg": tintSoftColor(art.value.tint),
    "height": toCss(props.height),
    "minHeight": toCss(props.minHeight),
  };
});

const imageSize = computed(() => {
  if (props.tiny) return "tiny";
  if (props.small) return "small";
  if (props.large) return "large";
  return "large";
});

watch(
  [() => props.recipeId, () => props.imageVersion],
  () => {
    fallBackImage.value = false;
  },
);

function getImage(recipeId: string) {
  switch (imageSize.value) {
    case "tiny":
      return recipeTinyImage(recipeId, props.imageVersion);
    case "small":
      return recipeSmallImage(recipeId, props.imageVersion);
    case "large":
      return recipeImage(recipeId, props.imageVersion);
  }
}
</script>

<style scoped>
.sp-recipe-image--empty {
  position: relative;
  display: grid;
  place-items: center;
  width: 100%;
  overflow: hidden;
  background:
    radial-gradient(circle at 78% 18%, color-mix(in srgb, var(--sp-surface) 55%, transparent) 0 18%, transparent 19%),
    radial-gradient(circle at 12% 88%, color-mix(in srgb, var(--sp-surface) 40%, transparent) 0 14%, transparent 15%),
    var(--sp-placeholder-bg);
  color: color-mix(in srgb, var(--sp-ink) 72%, transparent);
}

.sp-recipe-image__doodle {
  transform: rotate(-6deg);
}

/* Overlays passed in the slot still sit on top of the panel */
.icon-slot > :slotted(div) {
  top: 0;
  position: absolute;
  z-index: 1;
}
</style>
