<template>
  <v-card
    tag="article"
    class="sp-rrow"
    :class="{
      'sp-rrow--vertical': vertical,
      'sp-rrow--flat': isFlat,
      'sp-rrow--linked': !!linkTarget && !disableHighlight,
      'sp-rrow--selectable': isSelectable,
    }"
    :style="{ minHeight: vertical ? undefined : `${height}px`, cursor }"
    @click="onCardClick"
  >
    <div class="sp-rrow__media">
      <slot
        v-if="!vertical"
        name="avatar"
      >
        <RecipeCardImage
          tiny
          :icon-size="96"
          :slug="slug"
          :recipe-id="recipeId"
          :image-version="image"
          height="100%"
          min-height="0"
        />
      </slot>
      <RecipeCardImage
        v-else
        small
        :icon-size="120"
        :slug="slug"
        :recipe-id="recipeId"
        :image-version="image"
        height="100%"
        min-height="0"
      />
      <RecipeFavoriteBadge
        v-if="isOwnGroup && showRecipeContent"
        :recipe-id="recipeId"
        frosted
        show-always
        class="sp-rrow__fav"
      />
    </div>

    <div class="sp-rrow__body">
      <h3 class="sp-rrow__title">
        <NuxtLink
          v-if="linkTarget"
          :to="linkTarget"
          class="sp-rrow__link"
        >
          {{ name }}
        </NuxtLink>
        <span
          v-else
          class="sp-rrow__link"
        >{{ name }}</span>
      </h3>

      <div
        v-if="timeText || hasRating"
        class="sp-rrow__meta"
      >
        <span
          v-if="timeText"
          class="sp-rrow__time"
        >
          <v-icon
            :icon="$globals.icons.clockOutline"
            size="15"
          />
          {{ timeText }}
        </span>
        <RecipeCardRating
          v-if="showRecipeContent && hasRating"
          :model-value="rating"
          :recipe-id="recipeId"
        />
      </div>

      <p
        v-if="plainDescription"
        class="sp-rrow__desc"
      >
        {{ plainDescription }}
      </p>

      <slot name="actions">
        <v-card-actions class="sp-rrow__foot">
          <RecipeChips
            class="sp-rrow__tags"
            :truncate="false"
            :items="tags"
            :title="false"
            :limit="vertical ? 3 : 2"
            small
            nowrap
            url-prefix="tags"
            @item-selected="(item, urlPrefix) => $emit('itemSelected', item, urlPrefix)"
          />
          <div class="sp-rrow__buttons">
            <!-- If we're not logged-in, no items display, so we hide this menu -->
            <slot name="context-menu">
              <RecipeContextMenu
                v-if="isOwnGroup && showRecipeContent"
                class="sp-rrow__btn"
                :slug="slug"
                :menu-icon="$globals.icons.dotsHorizontal"
                :name="name"
                :recipe-id="recipeId"
                :recipe-scale="scale"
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
                :leading-items="contextMenuLeadingItems"
                :append-items="contextMenuAppendItems"
                @deleted="$emit('delete', slug)"
                @mealplan-remove="$emit('mealplanRemove')"
                @mealplan-edit="$emit('mealplanEdit')"
              />
            </slot>
          </div>
        </v-card-actions>
      </slot>
    </div>
    <slot />
  </v-card>
</template>

<script setup lang="ts">
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useUserSelfRatings } from "~/composables/use-users";
import RecipeCardImage from "./RecipeCardImage.vue";
import RecipeCardRating from "./RecipeCardRating.vue";
import RecipeChips, { type UrlPrefixParam } from "./RecipeChips.vue";
import RecipeContextMenu from "./RecipeContextMenu/RecipeContextMenu.vue";
import RecipeFavoriteBadge from "./RecipeFavoriteBadge.vue";
import type { ContextMenuItem } from "./RecipeContextMenu/RecipeContextMenu.vue";
import { compactDuration } from "~/lib/recipe/compact-duration";
import type { TagOut } from "~/lib/api/types/recipe";

interface Props {
  name: string;
  slug: string;
  description: string;
  rating?: number;
  image?: string;
  tags?: Array<any>;
  recipeId: string;
  vertical?: boolean;
  isFlat?: boolean;
  /** Minimum height of the card in px (it grows when the title needs two lines) */
  height?: number;
  disableHighlight?: boolean;
  contextMenuAppendItems?: ContextMenuItem[];
  contextMenuLeadingItems?: ContextMenuItem[];
  scale?: number;
  totalTimeSeconds?: number | null;
  totalTime?: string | null;
}
const props = withDefaults(defineProps<Props>(), {
  rating: 0,
  image: undefined,
  tags: () => [],
  vertical: false,
  isFlat: false,
  height: 132,
  disableHighlight: false,
  scale: 1,
  totalTimeSeconds: null,
  totalTime: null,
});

const emit = defineEmits<{
  mealplanRemove: [];
  mealplanEdit: [];
  selected: [];
  delete: [slug: string];
  itemSelected: [item: TagOut, urlPrefix: UrlPrefixParam];
}>();

const attrs = useAttrs();
const auth = useSporkAuth();
const i18n = useI18n();
const { isOwnGroup } = useLoggedInState();
const { userRatings } = useUserSelfRatings();

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");
const showRecipeContent = computed(() => props.recipeId && props.slug);
const recipeRoute = computed<string>(() => {
  if (!showRecipeContent.value) {
    return "";
  }

  const recipePath = `/g/${groupSlug.value}/r/${props.slug}`;
  // open the recipe at the same scale it's shown with here (e.g. the scale of a meal plan entry)
  return props.scale === 1 ? recipePath : `${recipePath}?scale=${props.scale}`;
});

// A parent that passes `selected` picks the recipe instead of opening it
const isSelectable = computed(() => !!attrs.selected);
const linkTarget = computed(() => (isSelectable.value ? "" : recipeRoute.value));
const cursor = computed(() => (showRecipeContent.value || isSelectable.value ? "pointer" : "auto"));

function onCardClick() {
  emit("selected");
}

const timeText = computed(() => compactDuration(props.totalTimeSeconds, i18n.locale.value) || props.totalTime?.trim() || "");
const hasRating = computed(() => !!props.rating || !!userRatings.value.find(r => r.recipeId === props.recipeId)?.rating);

// One quiet line of description: the markdown markers would only get in the way here
const plainDescription = computed(() => (props.description || "")
  .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
  .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
  .replace(/[*_`#>~]+/g, "")
  .replace(/\s+/g, " ")
  .trim());
</script>

<style scoped>
.sp-rrow.v-card {
  position: relative;
  display: flex;
  align-items: stretch;
  gap: 14px;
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

.sp-rrow--flat.v-card {
  background: transparent;
  border-color: transparent;
  box-shadow: none;
  padding: 0;
}

@media (hover: hover) {
  .sp-rrow--linked:not(.sp-rrow--flat):hover {
    transform: translateY(var(--sp-lift)) rotate(calc(var(--sp-tilt) * 0.6));
    box-shadow: var(--sp-shadow-md);
  }

  .sp-rrow--linked:hover .sp-rrow__media :deep(.v-img__img) {
    transform: scale(1.05);
  }
}

.sp-rrow--linked:active:not(:has(.v-btn:active, .v-chip:active)) {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
  transition-timing-function: var(--sp-ease-pop);
  transition-duration: var(--sp-dur-fast);
}

.sp-rrow:has(.sp-rrow__link:focus-visible) {
  outline: 2.5px solid var(--sp-primary);
  outline-offset: 3px;
}

.sp-rrow__media {
  position: relative;
  flex: none;
  width: 112px;
  align-self: stretch;
  min-height: 108px;
  border-radius: var(--sp-radius-md);
  overflow: hidden;
  background: var(--sp-foam);
}

@media (min-width: 600px) {
  .sp-rrow__media {
    width: 128px;
  }
}

.sp-rrow__media :deep(.sp-recipe-image) {
  position: absolute;
  inset: 0;
  height: 100% !important;
}

/* The heart's root is its tooltip, so reach the button through the photo */
.sp-rrow__media :deep(.sp-rrow__fav) {
  position: absolute;
  top: 6px;
  right: 6px;
  z-index: 2;
  width: 40px;
  height: 40px;
}

.sp-rrow__media :deep(.v-img__img) {
  transition: transform var(--sp-dur-slow) var(--sp-ease-out);
}

.sp-rrow__body {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-width: 0;
  padding: 4px 0 0;
  gap: 3px;
}

.sp-rrow__title {
  margin: 0;
  padding-right: 4px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.075rem;
  line-height: 1.25;
  letter-spacing: -0.01em;
  color: var(--sp-ink);
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
  overflow-wrap: anywhere;
}

.sp-rrow__link {
  color: inherit;
  text-decoration: none;
  outline: none;
}

/* The whole card follows the title link; stickers and buttons sit above it */
a.sp-rrow__link::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: 1;
  border-radius: inherit;
}

.sp-rrow__meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 2px 10px;
  color: var(--sp-ink-muted);
  font-size: 0.8125rem;
  font-weight: 700;
}

.sp-rrow__time {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.sp-rrow__desc {
  margin: 0;
  color: var(--sp-ink-muted);
  font-size: 0.875rem;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-rrow__foot.v-card-actions {
  margin-top: auto;
  min-height: 44px;
  padding: 0;
  gap: 2px;
  align-items: center;
}

.sp-rrow__tags {
  flex: 1 1 auto;
  min-width: 0;
  position: relative;
  z-index: 2;
}

.sp-rrow__buttons {
  display: flex;
  align-items: center;
  flex: none;
  margin-left: auto;
  margin-right: -4px;
  position: relative;
  z-index: 2;
}

.sp-rrow__buttons :deep(.v-btn--icon) {
  width: 44px;
  height: 44px;
}

/* Photo on top: used in narrow spots such as the timeline on phones */
.sp-rrow--vertical.v-card {
  flex-direction: column;
  gap: 10px;
}

.sp-rrow--vertical .sp-rrow__media {
  width: 100%;
  aspect-ratio: 16 / 9;
  min-height: 0;
}

.sp-rrow--vertical .sp-rrow__body {
  padding: 0 4px;
}
</style>
