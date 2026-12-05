<template>
  <v-card
    tag="article"
    class="sp-rcard"
    :class="{ 'sp-rcard--linked': !!recipeRoute }"
    :style="{ cursor }"
  >
    <div
      class="sp-rcard__media"
      :style="imageHeight ? { height: `${imageHeight}px`, aspectRatio: 'auto' } : undefined"
    >
      <RecipeCardImage
        small
        :icon-size="140"
        height="100%"
        min-height="0"
        :slug="slug"
        :recipe-id="recipeId"
        :image-version="image"
      />
      <RecipeFavoriteBadge
        v-if="isOwnGroup && showRecipeContent"
        class="sp-rcard__fav"
        :recipe-id="recipeId"
        frosted
        show-always
      />
    </div>

    <div class="sp-rcard__body">
      <h3 class="sp-rcard__title">
        <NuxtLink
          v-if="recipeRoute"
          :to="recipeRoute"
          class="sp-rcard__link"
          @click="$emit('click')"
        >
          {{ name }}
        </NuxtLink>
        <span v-else>{{ name }}</span>
      </h3>

      <p
        v-if="plainDescription"
        class="sp-rcard__desc"
      >
        {{ plainDescription }}
      </p>

      <RecipeChips
        v-if="tags.length"
        class="sp-rcard__tags"
        :truncate="false"
        :items="tags"
        :title="false"
        :limit="3"
        small
        nowrap
        url-prefix="tags"
        @item-selected="(item, urlPrefix) => $emit('itemSelected', item, urlPrefix)"
      />

      <slot name="actions">
        <!-- Time and stars on the left, the menu on the right, pinned to the bottom so every card in a row ends on the same line -->
        <v-card-actions class="sp-rcard__meta">
          <span
            v-if="timeText"
            class="sp-rcard__time"
          >
            <v-icon
              :icon="$globals.icons.clockOutline"
              size="16"
            />
            {{ timeText }}
          </span>
          <RecipeCardRating
            v-if="showRecipeContent && hasRating"
            class="sp-rcard__rating"
            :model-value="rating"
            :recipe-id="recipeId"
          />
          <!-- If we're not logged-in, no items display, so we hide this menu -->
          <RecipeContextMenu
            v-if="isOwnGroup && showRecipeContent"
            class="sp-rcard__menu"
            :slug="slug"
            :menu-icon="$globals.icons.dotsHorizontal"
            :name="name"
            :recipe-id="recipeId"
            :use-items="{
              delete: false,
              edit: false,
              download: true,
              downloadPdf: true,
              mealplanner: true,
              shoppingList: true,
              print: false,
              printPreferences: false,
              share: true,
            }"
            @deleted="$emit('delete', slug)"
          />
        </v-card-actions>
      </slot>
    </div>

    <slot />
  </v-card>
</template>

<script setup lang="ts">
import RecipeFavoriteBadge from "./RecipeFavoriteBadge.vue";
import RecipeChips, { type UrlPrefixParam } from "./RecipeChips.vue";
import RecipeContextMenu from "./RecipeContextMenu/RecipeContextMenu.vue";
import RecipeCardImage from "./RecipeCardImage.vue";
import RecipeCardRating from "./RecipeCardRating.vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useUserSelfRatings } from "~/composables/use-users";
import { compactDuration } from "~/lib/recipe/compact-duration";
import type { TagOut } from "~/lib/api/types/recipe";

interface Props {
  name: string;
  slug: string;
  description?: string | null;
  rating?: number;
  ratingColor?: string;
  image?: string;
  tags?: Array<any>;
  recipeId: string;
  /** Fixed photo height in px; by default the photo keeps a 4:3 shape */
  imageHeight?: number;
  totalTimeSeconds?: number | null;
  totalTime?: string | null;
}
const props = withDefaults(defineProps<Props>(), {
  description: null,
  rating: 0,
  ratingColor: "secondary",
  image: undefined,
  tags: () => [],
  imageHeight: undefined,
  totalTimeSeconds: null,
  totalTime: null,
});

defineEmits<{
  click: [];
  delete: [slug: string];
  itemSelected: [item: TagOut, urlPrefix: UrlPrefixParam];
}>();

const auth = useSporkAuth();
const i18n = useI18n();
const { isOwnGroup } = useLoggedInState();
const { userRatings } = useUserSelfRatings();

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");
const showRecipeContent = computed(() => props.recipeId && props.slug);
const recipeRoute = computed<string>(() => {
  return showRecipeContent.value ? `/g/${groupSlug.value}/r/${props.slug}` : "";
});
const cursor = computed(() => showRecipeContent.value ? "pointer" : "auto");

// One quiet line of description: the markdown markers would only get in the way here
const plainDescription = computed(() => (props.description || "")
  .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
  .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
  .replace(/[*_`#>~]+/g, "")
  .replace(/\s+/g, " ")
  .trim());

const timeText = computed(() => compactDuration(props.totalTimeSeconds, i18n.locale.value) || props.totalTime?.trim() || "");

// Stars only show once someone has rated the recipe; five empty outlines on every card is noise
const hasRating = computed(() => !!props.rating || !!userRatings.value.find(r => r.recipeId === props.recipeId)?.rating);
</script>

<style scoped>
.sp-rcard.v-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 8px;
  overflow: visible;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
  transition:
    transform var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sp-rcard--linked:hover {
    transform: translateY(calc(var(--sp-lift) * 1.3)) rotate(var(--sp-tilt));
    box-shadow: var(--sp-shadow-lg);
  }
}

/* Press anywhere on the card (but not on its buttons) and it squishes */
.sp-rcard--linked:active:not(:has(.v-btn:active, .v-chip:active)) {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
  transition-timing-function: var(--sp-ease-pop);
  transition-duration: var(--sp-dur-fast);
}

/* The whole card follows the title link, so it gets the link's focus ring */
.sp-rcard:has(.sp-rcard__link:focus-visible) {
  outline: 2.5px solid var(--sp-primary);
  outline-offset: 3px;
}

.sp-rcard__media {
  position: relative;
  aspect-ratio: 4 / 3;
  border-radius: calc(var(--sp-radius-lg) - 6px);
  overflow: hidden;
  background: var(--sp-foam);
}

.sp-rcard__media :deep(.sp-recipe-image) {
  height: 100%;
}

.sp-rcard__media :deep(.v-img__img) {
  transition: transform var(--sp-dur-slow) var(--sp-ease-out);
}

@media (hover: hover) {
  .sp-rcard--linked:hover .sp-rcard__media :deep(.v-img__img) {
    transform: scale(1.05);
  }

  .sp-rcard--linked:hover .sp-rcard__media :deep(.sp-recipe-image__doodle) {
    animation: sp-wiggle 620ms var(--sp-ease-out);
  }
}

/* The heart's root is its tooltip, so reach the button through the photo */
.sp-rcard__media :deep(.sp-rcard__fav) {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 2;
}

.sp-rcard__body {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  gap: 6px;
  padding: 12px 2px 0 8px;
}

.sp-rcard__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.2rem;
  line-height: 1.22;
  letter-spacing: -0.012em;
  color: var(--sp-ink);
  text-wrap: pretty;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
  overflow-wrap: anywhere;
}

.sp-rcard__desc {
  margin: -2px 6px 0 0;
  color: var(--sp-ink-muted);
  font-size: 0.875rem;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-rcard__link {
  color: inherit;
  text-decoration: none;
  outline: none;
}

/* Stretch the title link over the whole card; buttons and stickers sit above it */
.sp-rcard__link::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: 1;
  border-radius: inherit;
}

.sp-rcard__meta.v-card-actions {
  margin-top: auto;
  display: flex;
  align-items: center;
  flex-wrap: nowrap;
  gap: 4px 12px;
  min-height: 44px;
  padding: 0;
  color: var(--sp-ink-muted);
  font-size: 0.875rem;
  font-weight: 700;
}

.sp-rcard__time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}

.sp-rcard__menu {
  flex: none;
  margin-left: auto;
  position: relative;
  z-index: 2;
}

.sp-rcard__menu :deep(.v-btn) {
  width: 44px;
  height: 44px;
}

.sp-rcard__tags {
  position: relative;
  z-index: 2;
  margin: 0 6px 0 -2px;
}
</style>
