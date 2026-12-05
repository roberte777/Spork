<template>
  <div class="sp-rsection">
    <div
      v-if="!disableToolbar"
      class="sp-rsection__bar"
    >
      <div class="sp-rsection__heading">
        <h2
          v-if="title"
          class="sp-rsection__title"
        >
          <span
            v-if="icon"
            class="sp-icon-tile sp-rsection__icon"
          >
            <v-icon
              size="20"
              :icon="displayTitleIcon"
            />
          </span>
          {{ title }}
        </h2>
        <p
          v-if="countText"
          class="sp-rsection__count"
          aria-live="polite"
        >
          {{ countText }}
        </p>
      </div>
      <div class="sp-rsection__tools">
        <v-btn
          class="sp-rsection__tool"
          variant="text"
          :icon="$vuetify.display.xs"
          :size="$vuetify.display.xs ? undefined : 'default'"
          :disabled="recipes.length === 0"
          :aria-label="$t('recipe.random-recipe')"
          @click="navigateRandom"
        >
          <v-icon
            :start="!$vuetify.display.xs"
            :icon="$globals.icons.diceMultiple"
          />
          <template v-if="!$vuetify.display.xs">
            {{ $t("general.random") }}
          </template>
        </v-btn>
        <v-menu
          v-if="!disableSort"
          location="bottom end"
        >
          <template #activator="{ props: activatorProps }">
            <v-btn
              class="sp-rsection__tool"
              variant="text"
              :icon="$vuetify.display.xs"
              v-bind="activatorProps"
              :loading="sortLoading"
              :aria-label="$t('general.sort')"
            >
              <v-icon
                :start="!$vuetify.display.xs"
                :icon="sortIcon"
              />
              <template v-if="!$vuetify.display.xs">
                {{ $t("general.sort") }}
              </template>
            </v-btn>
          </template>
          <v-list>
            <v-list-item
              :prepend-icon="$globals.icons.orderAlphabeticalAscending"
              :title="$t('general.sort-alphabetically')"
              @click="sortRecipes(EVENTS.az)"
            />
            <v-list-item
              :prepend-icon="$globals.icons.star"
              :title="$t('general.rating')"
              @click="sortRecipes(EVENTS.rating)"
            />
            <v-list-item
              :prepend-icon="$globals.icons.newBox"
              :title="$t('general.created')"
              @click="sortRecipes(EVENTS.created)"
            />
            <v-list-item
              :prepend-icon="$globals.icons.update"
              :title="$t('general.updated')"
              @click="sortRecipes(EVENTS.updated)"
            />
            <v-list-item
              v-if="isOwnGroup"
              :prepend-icon="$globals.icons.chefHat"
              :title="$t('general.last-made')"
              @click="sortRecipes(EVENTS.lastMade)"
            />
            <v-list-item
              :prepend-icon="$globals.icons.clockOutline"
              :title="$t('recipe.total-time')"
              @click="sortRecipes(EVENTS.totalTime)"
            />
            <v-list-item
              :prepend-icon="$globals.icons.diceMultiple"
              :title="$t('general.random')"
              @click="sortRecipes(EVENTS.shuffle)"
            />
          </v-list>
        </v-menu>
        <ContextMenu
          v-if="!$vuetify.display.smAndDown"
          :items="[
            {
              title: useMobileCards ? $t('recipe.show-as-grid') : $t('recipe.show-as-list'),
              icon: $globals.icons.eye,
              event: 'toggle-dense-view',
            },
          ]"
          @toggle-dense-view="toggleMobileCards()"
        />
      </div>
    </div>

    <!-- First load: placeholders in the shape of the cards -->
    <div
      v-if="!ready && !hasLoaded"
      class="sp-rsection__grid"
      :class="useMobileCards ? 'sp-rsection__grid--rows' : 'sp-rsection__grid--cards'"
      aria-hidden="true"
    >
      <div
        v-for="n in (useMobileCards ? 4 : 6)"
        :key="n"
        class="sp-skeleton"
        :class="useMobileCards ? 'sp-skeleton--row' : 'sp-skeleton--card'"
        :style="{ '--i': n - 1 }"
      >
        <div class="sp-skeleton__media" />
        <div class="sp-skeleton__lines">
          <span class="sp-skeleton__line sp-skeleton__line--title" />
          <span class="sp-skeleton__line sp-skeleton__line--short" />
          <span class="sp-skeleton__line sp-skeleton__line--chips" />
        </div>
      </div>
    </div>

    <div
      v-if="recipes && (ready || hasLoaded)"
      class="sp-rsection__results"
      :class="{ 'sp-rsection__results--refreshing': !ready }"
    >
      <div
        v-if="!useMobileCards && recipes.length"
        class="sp-rsection__grid sp-rsection__grid--cards"
      >
        <RecipeCard
          v-for="(recipe, i) in recipes"
          :key="recipe.id"
          v-reveal="revealIndex(i)"
          :name="recipe.name"
          :description="recipe.description!"
          :slug="recipe.slug"
          :rating="recipe.rating!"
          :image="recipe.image!"
          :tags="recipe.tags"
          :recipe-id="recipe.id"
          :total-time-seconds="recipe.totalTimeSeconds"
          :total-time="recipe.totalTime"
          @item-selected="(item, urlPrefix) => emit('itemSelected', item, urlPrefix)"
        />
      </div>
      <div
        v-else-if="recipes.length"
        class="sp-rsection__grid sp-rsection__grid--rows"
        :class="{ 'sp-rsection__grid--single': singleColumn }"
      >
        <RecipeCardMobile
          v-for="(recipe, i) in recipes"
          :key="recipe.id"
          v-reveal="revealIndex(i)"
          :name="recipe.name"
          :description="recipe.description!"
          :slug="recipe.slug"
          :rating="recipe.rating!"
          :image="recipe.image!"
          :tags="recipe.tags"
          :recipe-id="recipe.id"
          :total-time-seconds="recipe.totalTimeSeconds"
          :total-time="recipe.totalTime"
          @item-selected="(item, urlPrefix) => emit('itemSelected', item, urlPrefix)"
        />
      </div>
      <div
        v-else-if="ready && !loading"
        class="sp-rsection__empty"
      >
        <slot name="empty">
          <BaseEmptyState
            doodle="plate"
            :title="$t('recipe.no-recipes-here-yet')"
            :message="$t('recipe.no-recipes-here-yet-message')"
          />
        </slot>
      </div>
      <div
        v-intersect="infiniteScroll"
        class="sp-rsection__sentinel"
      />
    </div>
    <v-fade-transition>
      <AppLoader
        v-if="loading && (ready || hasLoaded)"
        small
        :loading="loading"
        :waiting-text="$t('general.loading-recipes')"
      />
    </v-fade-transition>
    <AppScrollToTop />
  </div>
</template>

<script setup lang="ts">
import { useThrottleFn } from "@vueuse/core";
import RecipeCard from "./RecipeCard.vue";
import RecipeCardMobile from "./RecipeCardMobile.vue";
import type { UrlPrefixParam } from "./RecipeChips.vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useLazyRecipes } from "~/composables/recipes";
import type { RecipeSummary, TagOut } from "~/lib/api/types/recipe";
import { useUserSortPreferences } from "~/composables/use-users/preferences";
import type { RecipeSearchQuery } from "~/lib/api/user/recipes/recipe";

const REPLACE_RECIPES_EVENT = "replaceRecipes";
const APPEND_RECIPES_EVENT = "appendRecipes";

interface Props {
  disableToolbar?: boolean;
  disableSort?: boolean;
  icon?: string | null;
  title?: string | null;
  singleColumn?: boolean;
  recipes?: RecipeSummary[];
  query?: RecipeSearchQuery | null;
}
const props = withDefaults(defineProps<Props>(), {
  disableToolbar: false,
  disableSort: false,
  icon: null,
  title: null,
  singleColumn: false,
  recipes: () => [],
  query: null,
});

const emit = defineEmits<{
  replaceRecipes: [recipes: RecipeSummary[]];
  appendRecipes: [recipes: RecipeSummary[]];
  itemSelected: [item: TagOut, urlPrefix: UrlPrefixParam];
}>();

const display = useDisplay();
const preferences = useUserSortPreferences();

const EVENTS = {
  az: "az",
  rating: "rating",
  created: "created",
  updated: "updated",
  lastMade: "lastMade",
  totalTime: "totalTime",
  shuffle: "shuffle",
};

// recipes without a value can't be ranked by these, so they always go to the end regardless of direction
const NULLS_LAST_ORDER_BY = ["total_time_seconds"];

const auth = useSporkAuth();
const { $globals } = useNuxtApp();
const { isOwnGroup } = useLoggedInState();
const useMobileCards = computed(() => {
  return display.smAndDown.value || preferences.value.useMobileCards;
});

const displayTitleIcon = computed(() => {
  return props.icon || $globals.icons.tags;
});

const requestedOrderBy = computed(() => props.query?.orderBy || preferences.value.orderBy);
const effectiveOrderBy = computed(() => {
  return !isOwnGroup.value && requestedOrderBy.value === "last_made" ? "created_at" : requestedOrderBy.value;
});

const sortIcon = computed(() => {
  if (!isOwnGroup.value && requestedOrderBy.value === "last_made") {
    return preferences.value.orderDirection === "asc"
      ? $globals.icons.sortCalendarAscending
      : $globals.icons.sortCalendarDescending;
  }

  return preferences.value.sortIcon;
});

const sortLoading = ref(false);
const randomSeed = ref(Date.now().toString());

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const page = ref(1);
const perPage = 32;
const hasMore = ref(true);
const ready = ref(false);
const loading = ref(false);
// Once results have been shown, a new search keeps them on screen (dimmed) instead of flashing placeholders
const hasLoaded = ref(false);
const total = ref<number | null>(null);

const i18n = useI18n();
const countText = computed(() => {
  // An empty result explains itself below, so there is no "no recipes" line up here
  if (total.value === null || !hasLoaded.value || total.value === 0) {
    return "";
  }
  return i18n.t("recipe.recipe-count", { count: total.value }, total.value);
});

/** Stagger the first screenful; later pages rise in by their place in a row */
function revealIndex(index: number) {
  return index < 12 ? index : index % 4;
}

const { fetchMore, getRandom } = useLazyRecipes(isOwnGroup.value ? null : groupSlug.value);
let latestRequestId = 0;
const { savePosition, getSavedPage, restorePosition } = useScrollPosition();
const router = useRouter();

const queryFilter = computed(() => {
  return props.query?.queryFilter || null;

  // TODO: allow user to filter out null values when ordering by a value that may be null (such as lastMade)

  // const orderBy = props.query?.orderBy || preferences.value.orderBy;
  // const orderByFilter = preferences.value.filterNull && orderBy ? `${orderBy} IS NOT NULL` : null;

  // if (props.query.queryFilter && orderByFilter) {
  //   return `(${props.query.queryFilter}) AND ${orderByFilter}`;
  // } else if (props.query.queryFilter) {
  //   return props.query.queryFilter;
  // } else {
  //   return orderByFilter;
  // }
});

async function fetchRecipes(pageCount = 1, onTotal: ((value: number) => void) | null = null) {
  const orderDir = props.query?.orderDirection || preferences.value.orderDirection;
  const orderBy = effectiveOrderBy.value;
  const orderByNullPosition = props.query?.orderByNullPosition
    || (NULLS_LAST_ORDER_BY.includes(orderBy) || orderDir !== "asc" ? "last" : "first");
  const localQuery = { ...props.query };
  if (orderBy === "random") {
    localQuery._searchSeed = randomSeed.value;
  }
  return await fetchMore(
    page.value,
    perPage * pageCount,
    orderBy,
    orderDir,
    orderByNullPosition,
    localQuery,
    // we use a computed queryFilter to filter out recipes that have a null value for the property we're sorting by
    queryFilter.value,
    onTotal,
  );
}

onMounted(async () => {
  loading.value = true;
  const savedPage = getSavedPage(route.path);

  if (savedPage && savedPage > 2) {
    const requestId = ++latestRequestId;
    page.value = 1;
    hasMore.value = true;
    let newTotal: number | null = null;
    const newRecipes = await fetchRecipes(savedPage, (value) => {
      newTotal = value;
    });
    if (requestId !== latestRequestId) {
      loading.value = false;
      return;
    }
    if (newRecipes.length < perPage * savedPage) {
      hasMore.value = false;
    }
    page.value = savedPage;
    total.value = newTotal;
    emit(REPLACE_RECIPES_EVENT, newRecipes);
    ready.value = true;
    hasLoaded.value = true;
    restorePosition(route.path);
  }
  else {
    await initRecipes();
    if (savedPage) {
      restorePosition(route.path);
    }
  }
  loading.value = false;
});

let lastQuery: string | undefined = JSON.stringify(props.query);
watch(
  () => props.query,
  async (newValue: RecipeSearchQuery | undefined | null) => {
    const newValueString = JSON.stringify(newValue);
    if (lastQuery !== newValueString) {
      lastQuery = newValueString;
      ready.value = false;
      await initRecipes();
    }
  },
);

async function initRecipes() {
  const requestId = ++latestRequestId;
  if (effectiveOrderBy.value === "random") {
    randomSeed.value = Date.now().toString();
  }
  page.value = 1;
  hasMore.value = true;

  // we double-up the first call to avoid a bug with large screens that render
  // the entire first page without scrolling, preventing additional loading
  let newTotal: number | null = null;
  const newRecipes = await fetchRecipes(page.value + 1, (value) => {
    newTotal = value;
  });
  // A newer load can finish first
  if (requestId !== latestRequestId) {
    return;
  }
  total.value = newTotal;
  if (newRecipes.length < perPage) {
    hasMore.value = false;
  }

  // since we doubled the first call, we also need to advance the page
  page.value = page.value + 1;

  emit(REPLACE_RECIPES_EVENT, newRecipes);
  ready.value = true;
  hasLoaded.value = true;
}

const infiniteScroll = useThrottleFn(async () => {
  // While a new search loads, the old results (and this sentinel) stay on screen; paging now
  // would append the new query's next page before its first one arrives
  if (!ready.value || !hasMore.value || loading.value) {
    return;
  }

  loading.value = true;
  const requestId = latestRequestId;
  page.value = page.value + 1;

  const newRecipes = await fetchRecipes();
  if (requestId !== latestRequestId) {
    loading.value = false;
    return;
  }
  if (newRecipes.length < perPage) {
    hasMore.value = false;
  }
  if (newRecipes.length) {
    emit(APPEND_RECIPES_EVENT, newRecipes);
  }

  savePosition(route.path, page.value);

  loading.value = false;
}, 500);

async function sortRecipes(sortType: string) {
  if (sortLoading.value || loading.value) {
    return;
  }

  if (!isOwnGroup.value && sortType === EVENTS.lastMade) {
    return;
  }

  function setter(
    orderBy: string,
    ascIcon: string,
    descIcon: string,
    defaultOrderDirection = "asc",
    filterNull = false,
  ) {
    if (preferences.value.orderBy !== orderBy) {
      preferences.value.orderBy = orderBy;
      preferences.value.orderDirection = defaultOrderDirection;
      preferences.value.filterNull = filterNull;
    }
    else {
      preferences.value.orderDirection = preferences.value.orderDirection === "asc" ? "desc" : "asc";
    }
    preferences.value.sortIcon = preferences.value.orderDirection === "asc" ? ascIcon : descIcon;
  }

  switch (sortType) {
    case EVENTS.az:
      setter(
        "name",
        $globals.icons.sortAlphabeticalAscending,
        $globals.icons.sortAlphabeticalDescending,
        "asc",
        false,
      );
      break;
    case EVENTS.rating:
      setter("rating", $globals.icons.sortAscending, $globals.icons.sortDescending, "desc", true);
      break;
    case EVENTS.created:
      setter(
        "created_at",
        $globals.icons.sortCalendarAscending,
        $globals.icons.sortCalendarDescending,
        "desc",
        false,
      );
      break;
    case EVENTS.updated:
      setter("updated_at", $globals.icons.sortClockAscending, $globals.icons.sortClockDescending, "desc", false);
      break;
    case EVENTS.lastMade:
      setter(
        "last_made",
        $globals.icons.sortCalendarAscending,
        $globals.icons.sortCalendarDescending,
        "desc",
        true,
      );
      break;
    case EVENTS.totalTime:
      setter(
        "total_time_seconds",
        $globals.icons.sortAscending,
        $globals.icons.sortDescending,
        "asc",
        true,
      );
      break;
    case EVENTS.shuffle:
      setter(
        "random",
        $globals.icons.diceMultiple,
        $globals.icons.diceMultiple, // icon in asc and desc is the same for random
      );
      // We update the seed value to have a different order
      randomSeed.value = Date.now().toString();
      break;
    default:
      console.log("Unknown Event", sortType);
      return;
  }

  // reset pagination
  page.value = 1;
  hasMore.value = true;

  sortLoading.value = true;
  loading.value = true;
  const requestId = ++latestRequestId;

  // fetch new recipes
  const newRecipes = await fetchRecipes();
  if (requestId !== latestRequestId) {
    sortLoading.value = false;
    loading.value = false;
    return;
  }
  emit(REPLACE_RECIPES_EVENT, newRecipes);

  sortLoading.value = false;
  loading.value = false;
}

async function navigateRandom() {
  const recipe = await getRandom(props.query, queryFilter.value);
  if (!recipe?.slug) {
    return;
  }

  router.push(`/g/${groupSlug.value}/r/${recipe.slug}`);
}

function toggleMobileCards() {
  preferences.value.useMobileCards = !preferences.value.useMobileCards;
}
</script>

<style scoped>
.sp-rsection__bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-bottom: 14px;
}

.sp-rsection__heading {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 14px;
  min-width: 0;
  flex: 1 1 auto;
}

.sp-rsection__title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.45rem;
  letter-spacing: -0.01em;
  line-height: 1.2;
}

.sp-rsection__icon {
  width: 34px;
  height: 34px;
  border-radius: 12px;
}

/* "12 recipes", in the barista's hand */
.sp-rsection__count {
  margin: 0;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.6rem;
  line-height: 1;
  color: var(--sp-ink-muted);
  transform: rotate(-1.5deg);
  transform-origin: left center;
  animation: sp-fade-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-rsection__tools {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
}

.sp-rsection__tool.v-btn {
  color: var(--sp-ink-muted);
}

@media (hover: hover) {
  .sp-rsection__tool.v-btn:hover {
    color: var(--sp-ink);
  }
}

.sp-rsection__tools :deep(.v-btn--icon) {
  width: 44px;
  height: 44px;
}

.sp-rsection__results {
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.sp-rsection__results--refreshing {
  opacity: 0.55;
}

.sp-rsection__grid {
  display: grid;
  gap: 20px;
}

/* About 240px a card: four across at 1400px with the sidebar open, more on wider screens */
.sp-rsection__grid--cards {
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 236px), 1fr));
}

.sp-rsection__grid--rows {
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 360px), 1fr));
  gap: 14px;
}

.sp-rsection__grid--single {
  grid-template-columns: 1fr;
}

.sp-rsection__sentinel {
  height: 1px;
}

/* Placeholders while the first page loads */
.sp-skeleton {
  display: flex;
  gap: 14px;
  padding: 8px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-xs);
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
  animation-delay: calc(var(--i, 0) * 45ms);
}

.sp-skeleton--card {
  flex-direction: column;
}

.sp-skeleton__media,
.sp-skeleton__line {
  position: relative;
  overflow: hidden;
  background: var(--sp-foam);
}

.sp-skeleton__media::after,
.sp-skeleton__line::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--sp-surface) 70%, transparent), transparent);
  animation: sp-shimmer 1.4s var(--sp-ease-in-out) infinite;
}

.sp-skeleton--card .sp-skeleton__media {
  aspect-ratio: 4 / 3;
  border-radius: calc(var(--sp-radius-lg) - 6px);
}

.sp-skeleton--row .sp-skeleton__media {
  flex: none;
  width: 112px;
  height: 112px;
  border-radius: var(--sp-radius-md);
}

.sp-skeleton__lines {
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1 1 auto;
  padding: 10px 8px 8px;
}

.sp-skeleton__line {
  display: block;
  height: 12px;
  border-radius: var(--sp-radius-pill);
}

.sp-skeleton__line--title {
  height: 18px;
  width: 78%;
}

.sp-skeleton__line--short {
  width: 42%;
}

.sp-skeleton__line--chips {
  width: 58%;
  height: 24px;
  margin-top: 6px;
}
</style>
