<template>
  <div
    class="recipe-selector d-flex flex-column"
    :style="{ height }"
  >
    <!-- v-input defaults to flex-grow, which stretches the field when the results are short -->
    <v-text-field
      v-model="search"
      class="flex-grow-0 recipe-selector__search"
      density="comfortable"
      autofocus
      hide-details
      clearable
      :label="$t('search.search-recipes')"
      :prepend-inner-icon="$globals.icons.search"
    />

    <div class="d-flex flex-wrap align-start ga-2 mt-3">
      <QueryFilterChips
        v-model:fields="filterFields"
        :field-defs="filterFieldDefs"
      />
      <slot name="filters" />
    </div>

    <div
      v-if="modelValue"
      class="d-flex align-center ga-2 mt-3"
    >
      <span class="recipe-selector__label">{{ $t("general.selected") }}</span>
      <v-chip
        class="sp-sticker recipe-selector__picked"
        closable
        close-label="general.remove"
        :prepend-icon="$globals.icons.silverwareForkKnife"
        @click:close="select(null)"
      >
        {{ modelValue.name }}
      </v-chip>
    </div>

    <div
      ref="resultsContainer"
      class="recipe-results mt-3"
    >
      <v-list
        v-if="recipes.length"
        class="py-1 recipe-selector__list"
      >
        <RecipeCardLineItem
          v-for="recipe in recipes"
          :key="recipe.id"
          :recipe="recipe"
          :active="recipe.id === modelValue?.id"
          disable-link
          @click="select(recipe)"
        />
      </v-list>

      <div
        v-else-if="!loading"
        class="py-2"
      >
        <slot name="no-results">
          <BaseEmptyState
            compact
            doodle="search"
            tint="lavender"
            :message="$t('search.no-results')"
          />
        </slot>
      </div>

      <div ref="sentinel" />

      <AppLoader
        v-if="loading"
        small
        :waiting-text="$t('general.loading-recipes')"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useIntersectionObserver, watchDebounced } from "@vueuse/core";
import RecipeCardLineItem from "./RecipeCardLineItem.vue";
import QueryFilterChips from "~/components/Domain/QueryFilterChips.vue";
import { useLazyRecipes } from "~/composables/recipes";
import { type Field, useQueryFilterBuilder } from "~/composables/use-query-filter-builder";
import { useRecipeFilterFields } from "~/composables/use-recipe-filter-fields";
import type { RecipeSummary } from "~/lib/api/types/recipe";
import type { RecipeSearchQuery } from "~/lib/api/user/recipes/recipe";

interface Props {
  queryFilter?: string | null;
  height?: string;
}
const props = withDefaults(defineProps<Props>(), {
  queryFilter: null,
  height: "100%",
});

const modelValue = defineModel<RecipeSummary | null>({ default: null });

const PER_PAGE = 20;

const { fetchMore } = useLazyRecipes();
const { buildAppliedQueryFilterString } = useQueryFilterBuilder();
const filterFieldDefs = useRecipeFilterFields();

const search = ref("");
const filterFields = ref<Field[]>([]);

const recipes = ref<RecipeSummary[]>([]);
const page = ref(1);
const hasMore = ref(true);
const loading = ref(false);

// discards the results of any request that was superseded while it was in flight
let latestRequest = 0;

const query = computed<RecipeSearchQuery>(() => ({ search: search.value || "" }));

/** The caller's filter (e.g. meal plan rules) and the user's chips must both match. */
const combinedQueryFilter = computed(() => {
  const filters = [props.queryFilter, buildAppliedQueryFilterString(filterFields.value)].filter(filter => !!filter);
  return filters.length > 1 ? filters.map(filter => `(${filter})`).join(" AND ") : filters[0] || null;
});

function select(recipe: RecipeSummary | null) {
  modelValue.value = recipe;
}

function reset() {
  search.value = "";
  filterFields.value = [];
}

defineExpose({ reset });

async function fetchPage(pageNumber: number, perPage: number) {
  return await fetchMore(pageNumber, perPage, "name", "asc", null, query.value, combinedQueryFilter.value);
}

async function reload() {
  const requestId = ++latestRequest;
  loading.value = true;

  // we double-up the first call so the results overflow their container,
  // otherwise there's nothing to scroll and no more recipes are ever loaded
  const newRecipes = await fetchPage(1, PER_PAGE * 2);
  if (requestId !== latestRequest) {
    return;
  }

  recipes.value = newRecipes;
  hasMore.value = newRecipes.length >= PER_PAGE * 2;
  page.value = 2;
  loading.value = false;
}

async function loadMore() {
  if (!hasMore.value || loading.value) {
    return;
  }

  const requestId = ++latestRequest;
  loading.value = true;
  page.value += 1;

  const newRecipes = await fetchPage(page.value, PER_PAGE);
  if (requestId !== latestRequest) {
    return;
  }

  recipes.value = [...recipes.value, ...newRecipes];
  hasMore.value = newRecipes.length >= PER_PAGE;
  loading.value = false;
}

const resultsContainer = ref<HTMLElement | null>(null);
const sentinel = ref<HTMLElement | null>(null);
useIntersectionObserver(
  sentinel,
  ([entry]) => {
    if (entry?.isIntersecting) {
      loadMore();
    }
  },
  { root: resultsContainer },
);

watchDebounced(
  [query, combinedQueryFilter],
  async () => {
    await reload();
  },
  { debounce: 300 },
);

onMounted(async () => {
  await reload();
});
</script>

<style scoped>
.recipe-selector__label {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.recipe-selector__picked.v-chip {
  max-width: 100%;
}

.recipe-selector__list.v-list {
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
}

.recipe-selector__list :deep(.v-list-item) {
  margin: 2px 6px;
  border-radius: var(--sp-radius-sm);
}

.recipe-selector__list :deep(.v-list-item--active) {
  background: var(--sp-primary-soft);
}

/* lets the results shrink when this is stretched by a flex parent */
.recipe-selector {
  min-height: 0;
}

.recipe-results {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
}
</style>
