<template>
  <div>
    <slot v-bind="{ open, close }" />
    <v-dialog
      v-model="dialog"
      max-width="988px"
      content-class="top-dialog"
      :scrollable="false"
    >
      <v-card
        :loading="loading"
        class="sp-search-dialog"
      >
        <div class="sp-search-dialog__head">
          <v-text-field
            id="arrow-search"
            v-model="search.query.value"
            autofocus
            variant="solo-filled"
            flat
            rounded
            autocomplete="off"
            class="arrow-search"
            hide-details
            single-line
            :placeholder="$t('search.search-recipes')"
            :prepend-inner-icon="$globals.icons.search"
          />

          <v-btn
            v-if="$vuetify.display.xs"
            icon
            variant="text"
            :aria-label="$t('general.close')"
            @click="dialog = false"
          >
            <v-icon>
              {{ $globals.icons.close }}
            </v-icon>
          </v-btn>
        </div>

        <div
          v-if="results.length"
          class="sp-search-dialog__label"
        >
          {{ $t("search.results") }}
        </div>

        <div
          class="scroll sp-search-dialog__results"
          style="max-height: 700px;"
        >
          <template
            v-for="(recipe, index) in results"
            :key="recipe.id || index"
          >
            <button
              v-if="isSelecting"
              type="button"
              class="sp-search-row arrow-nav"
              :class="{ 'keyboard-selected': index === selectedIndex }"
              :style="{ '--i': Math.min(index, 8) }"
              @click="handleSelect(recipe)"
            >
              <span class="sp-search-row__thumb">
                <RecipeCardImage
                  tiny
                  :icon-size="48"
                  :slug="recipe.slug"
                  :recipe-id="recipe.id"
                  :image-version="recipe.image"
                  height="100%"
                  min-height="0"
                />
              </span>
              <span class="sp-search-row__text">
                <span class="sp-search-row__name">{{ recipe.name }}</span>
                <span
                  v-if="rowMeta(recipe)"
                  class="sp-search-row__meta"
                >{{ rowMeta(recipe) }}</span>
              </span>
              <v-icon
                class="sp-search-row__go"
                :icon="$globals.icons.chevronRight"
              />
            </button>
            <NuxtLink
              v-else
              :to="`/g/${groupSlug}/r/${recipe.slug}`"
              class="sp-search-row arrow-nav"
              :class="{ 'keyboard-selected': index === selectedIndex }"
              :style="{ '--i': Math.min(index, 8) }"
            >
              <span class="sp-search-row__thumb">
                <RecipeCardImage
                  tiny
                  :icon-size="48"
                  :slug="recipe.slug"
                  :recipe-id="recipe.id"
                  :image-version="recipe.image"
                  height="100%"
                  min-height="0"
                />
              </span>
              <span class="sp-search-row__text">
                <span class="sp-search-row__name">{{ recipe.name }}</span>
                <span
                  v-if="rowMeta(recipe)"
                  class="sp-search-row__meta"
                >{{ rowMeta(recipe) }}</span>
              </span>
              <v-icon
                class="sp-search-row__go"
                :icon="$globals.icons.chevronRight"
              />
            </NuxtLink>
          </template>

          <BaseEmptyState
            v-if="!results.length && search.query.value && !searching"
            compact
            doodle="search"
            tint="lavender"
            :title="$t('recipe.no-recipes-match')"
            :message="$t('search.try-another-word')"
          />
          <p
            v-else-if="!results.length && !search.query.value"
            class="sp-search-dialog__hint"
          >
            {{ $t("search.start-typing-to-find-a-recipe") }}
          </p>
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup lang="ts">
import RecipeCardImage from "./RecipeCardImage.vue";
import { compactDuration } from "~/lib/recipe/compact-duration";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import type { RecipeSummary } from "~/lib/api/types/recipe";
import { useUserApi } from "~/composables/api";
import { useRecipeSearch } from "~/composables/recipes/use-recipe-search";
import { usePublicExploreApi } from "~/composables/api/api-client";

const SELECTED_EVENT = "selected";

// Define emits
const emit = defineEmits<{
  selected: [recipe: RecipeSummary];
}>();

const auth = useSporkAuth();
const loading = ref(false);
const selectedIndex = ref(-1);
const router = useRouter();
const attrs = useAttrs();

// ===========================================================================
// Dialog State Management
const dialog = ref(false);

// Reset or Grab Recipes on Change
watch(dialog, (val) => {
  if (!val) {
    search.query.value = "";
    selectedIndex.value = -1;
    search.data.value = [];
  }
});

// ===========================================================================
// Event Handlers

function scrollSelectedRecipeIntoView() {
  const recipeCards = document.getElementsByClassName("arrow-nav");

  if (!recipeCards.length || selectedIndex.value < 0 || selectedIndex.value >= recipeCards.length) {
    return;
  }

  recipeCards[selectedIndex.value]?.scrollIntoView({ block: "center" });
}

function activateRecipe(recipe: RecipeSummary | undefined) {
  if (!recipe) {
    return;
  }

  if (attrs.selected) {
    handleSelect(recipe);
    return;
  }

  if (!recipe.slug) {
    return;
  }

  close();
  router.push(`/g/${groupSlug.value}/r/${recipe.slug}`);
}

async function selectRecipe(positionChange: number) {
  selectedIndex.value += positionChange;
  selectedIndex.value = Math.max(selectedIndex.value, -1);
  selectedIndex.value = Math.min(selectedIndex.value, search.data.value.length - 1);
  await nextTick();
  scrollSelectedRecipeIntoView();
}

function onSearchKeydown(e: KeyboardEvent) {
  if (e.isComposing) {
    return;
  }

  if (e.key === "Enter") {
    e.preventDefault();
    const index = Math.max(selectedIndex.value, 0);
    activateRecipe(search.data.value[index]);
  }
  else if (e.key === "ArrowUp") {
    e.preventDefault();
    void selectRecipe(-1);
  }
  else if (e.key === "ArrowDown") {
    e.preventDefault();
    void selectRecipe(1);
  }
  else {
    return;
  }
}

watch(dialog, (val) => {
  if (!val) {
    document.removeEventListener("keydown", onSearchKeydown);
  }
  else {
    document.addEventListener("keydown", onSearchKeydown);
  }
});

onBeforeUnmount(() => {
  document.removeEventListener("keydown", onSearchKeydown);
});

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
watch(route, close);

function open() {
  dialog.value = true;
}
function close() {
  dialog.value = false;
}

// ===========================================================================
// Basic Search
const { isOwnGroup } = useLoggedInState();
const api = isOwnGroup.value ? useUserApi() : usePublicExploreApi(groupSlug.value).explore;
const search = useRecipeSearch(api);

watch(() => search.data.value, () => {
  selectedIndex.value = -1;
});

const i18n = useI18n();
const results = computed(() => search.data.value || []);
const searching = computed(() => !!search.loading?.value);
const isSelecting = computed(() => !!attrs.selected);

/** "25 min · Breakfast · Cozy": the little line under each result */
function rowMeta(recipe: RecipeSummary) {
  const parts = [
    compactDuration(recipe.totalTimeSeconds, i18n.locale.value),
    ...(recipe.tags || []).slice(0, 2).map(tag => tag.name),
  ];
  return parts.filter(Boolean).join(" · ");
}

// Select Handler
function handleSelect(recipe: RecipeSummary) {
  close();
  emit(SELECTED_EVENT, recipe);
}

// Expose functions to parent components
defineExpose({
  open,
  close,
});
</script>

<style scoped>
.scroll {
  overflow-y: auto;
}

.sp-search-dialog__head {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 14px 14px 6px;
}

.sp-search-dialog__head :deep(.v-field) {
  font-size: 1.0625rem;
}

.sp-search-dialog__label {
  padding: 8px 22px 4px;
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-search-dialog__results {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 4px 8px 12px;
}

.sp-search-dialog__hint {
  padding: 18px 16px 22px;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.45rem;
  line-height: 1.15;
  color: var(--sp-ink-muted);
  transform: rotate(-1deg);
}

/* A compact row: thumbnail, name, a quiet line of details */
.sp-search-row {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  min-height: 68px;
  padding: 8px 10px 8px 8px;
  border: 0;
  border-radius: var(--sp-radius-md);
  background: transparent;
  color: var(--sp-ink);
  font: inherit;
  text-align: start;
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color var(--sp-dur-fast) var(--sp-ease-out),
    transform var(--sp-dur-fast) var(--sp-ease-pop);
  animation: sp-rise-in var(--sp-dur-slow) var(--sp-ease-out) backwards;
  animation-delay: calc(var(--i, 0) * 30ms);
}

@media (hover: hover) {
  .sp-search-row:hover {
    background: var(--sp-foam);
  }

  .sp-search-row:hover .sp-search-row__go {
    opacity: 1;
    transform: translateX(2px);
  }
}

.sp-search-row:active {
  transform: scale(var(--sp-press-scale));
}

.sp-search-row:focus-visible {
  outline-offset: -2.5px;
}

.keyboard-selected {
  background: var(--sp-primary-soft);
  box-shadow: inset 0 0 0 2px color-mix(in srgb, var(--sp-primary) 55%, transparent);
}

.keyboard-selected .sp-search-row__go {
  opacity: 1;
  color: var(--sp-primary-ink);
}

.sp-search-row__thumb {
  position: relative;
  flex: none;
  width: 52px;
  height: 52px;
  border-radius: 14px;
  overflow: hidden;
  background: var(--sp-foam);
}

.sp-search-row__thumb :deep(.sp-recipe-image) {
  position: absolute;
  inset: 0;
  height: 100% !important;
}

.sp-search-row__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1 1 auto;
}

.sp-search-row__name {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.0625rem;
  line-height: 1.25;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-search-row__meta {
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--sp-ink-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-search-row__go {
  flex: none;
  opacity: 0.45;
  color: var(--sp-ink-muted);
  transition:
    opacity var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-out);
}
</style>
