<template>
  <div class="sp-finder">
    <BasePageTitle
      align="start"
      class="mt-0"
      :eyebrow="$t('recipe-finder.whats-in-the-kitchen')"
      :title="$t('recipe-finder.recipe-finder')"
    >
      {{ $t("recipe-finder.recipe-finder-short-description") }}
    </BasePageTitle>

    <div
      v-if="state.ready"
      class="sp-finder__layout"
    >
      <!-- What you have: the pickers, your picks and the finer settings -->
      <aside class="sp-finder__panel">
        <BaseDoodle
          name="pot"
          :size="56"
          animation="bob"
          class="sp-finder__doodle"
        />
        <h2 class="sp-finder__panel-title">
          {{ $t("recipe-finder.in-your-kitchen") }}
        </h2>
        <p class="sp-finder__panel-hint">
          {{ $t("recipe-finder.in-your-kitchen-hint") }}
        </p>

        <div class="sp-finder__pickers">
          <SearchFilter
            v-if="foods"
            v-model="selectedFoods"
            :items="foods"
            primary
          >
            <v-icon start>
              {{ $globals.icons.foods }}
            </v-icon>
            {{ $t("recipe-finder.add-ingredients") }}
          </SearchFilter>
          <SearchFilter
            v-if="tools"
            v-model="selectedTools"
            :items="tools"
          >
            <v-icon start>
              {{ $globals.icons.potSteam }}
            </v-icon>
            {{ $t("tool.tools") }}
          </SearchFilter>
        </div>

        <section class="sp-finder__picked">
          <h3 class="sp-finder__label">
            {{ $t("recipe-finder.selected-ingredients") }}
          </h3>
          <p
            v-if="!selectedFoods.length"
            class="sp-finder__none"
          >
            {{ $t("recipe-finder.no-ingredients-selected") }}
          </p>
          <div
            v-else
            class="sp-finder__stickers"
          >
            <v-chip
              v-for="food in selectedFoods"
              :key="food.id"
              class="sp-sticker sp-sticker--matcha"
              closable
              close-label="recipe-finder.remove-item"
              @click:close="removeFood(food)"
            >
              <span class="text-hide-overflow">{{ food.pluralName || food.name }}</span>
            </v-chip>
          </div>
        </section>

        <section
          v-if="selectedTools.length"
          class="sp-finder__picked"
        >
          <h3 class="sp-finder__label">
            {{ $t("recipe-finder.selected-tools") }}
          </h3>
          <div class="sp-finder__stickers">
            <v-chip
              v-for="tool in selectedTools"
              :key="tool.id"
              class="sp-sticker sp-sticker--caramel"
              closable
              close-label="recipe-finder.remove-item"
              @click:close="removeTool(tool)"
            >
              <span class="text-hide-overflow">{{ tool.name }}</span>
            </v-chip>
          </div>
        </section>

        <hr class="sp-rule-dashed my-4">

        <div class="sp-finder__filters finder-filters">
          <QueryFilterChips
            v-model:fields="filterFields"
            :field-defs="filterFieldDefs"
          />
          <!-- Settings Menu -->
          <v-menu
            v-model="state.settingsMenu"
            location="bottom start"
            :close-on-content-click="false"
          >
            <template #activator="{ props }">
              <v-btn
                variant="outlined"
                class="sp-finder__quiet"
                :prepend-icon="$globals.icons.cog"
                v-bind="props"
              >
                {{ $t("general.settings") }}
              </v-btn>
            </template>
            <v-card max-width="calc(100vw - 32px)">
              <v-card-text>
                <div>
                  <v-number-input
                    v-model="maxMissingFoods"
                    :precision="null"
                    :min="0"
                    inset
                    hide-details
                    :label="$t('recipe-finder.max-missing-ingredients')"
                  />
                  <v-number-input
                    v-model="maxMissingTools"
                    :precision="null"
                    :min="0"
                    inset
                    hide-details
                    :label="$t('recipe-finder.max-missing-tools')"
                    class="mt-4"
                  />
                </div>
                <div class="mt-1">
                  <v-checkbox
                    v-if="isOwnGroup"
                    v-model="state.settings.includeFoodsOnHand"
                    density="compact"
                    hide-details
                    class="my-auto"
                    :label="$t('recipe-finder.include-ingredients-on-hand')"
                  />
                  <v-checkbox
                    v-if="isOwnGroup"
                    v-model="state.settings.includeToolsOnHand"
                    density="compact"
                    hide-details
                    class="my-auto"
                    :label="$t('recipe-finder.include-tools-on-hand')"
                  />
                  <v-checkbox
                    v-model="state.settings.includeSubstitutions"
                    density="compact"
                    hide-details
                    class="my-auto"
                    :label="$t('recipe-finder.include-substitutions')"
                  />
                </div>
              </v-card-text>
            </v-card>
          </v-menu>
        </div>
      </aside>

      <!-- What you can make with it -->
      <section
        class="sp-finder__results"
        :class="{ 'sp-finder__results--busy': state.loading }"
        aria-live="polite"
      >
        <template v-if="recipeSuggestions.readyToMake.length || recipeSuggestions.missingItems.length">
          <div
            v-if="recipeSuggestions.readyToMake.length"
            class="sp-finder__group"
          >
            <h2 class="sp-finder__group-title">
              {{ $t("recipe-finder.ready-to-make") }}
              <span class="sp-sticker sp-sticker--matcha">{{ recipeSuggestions.readyToMake.length }}</span>
            </h2>
            <RecipeSuggestion
              v-for="(item, idx) in recipeSuggestions.readyToMake"
              :key="`${idx}-ready`"
              class="sp-stagger-item"
              :style="{ '--i': idx }"
              :recipe="item.recipe"
              :missing-foods="item.missingFoods"
              :missing-tools="item.missingTools"
              :substituted-foods="item.substitutedFoods"
              :disable-checkbox="state.loading"
              @add-food="addFood"
              @remove-food="removeFood"
              @add-tool="addTool"
              @remove-tool="removeTool"
            />
          </div>
          <div
            v-if="recipeSuggestions.missingItems.length"
            class="sp-finder__group"
          >
            <h2 class="sp-finder__group-title">
              {{ $t("recipe-finder.almost-ready-to-make") }}
              <span class="sp-sticker sp-sticker--caramel">{{ recipeSuggestions.missingItems.length }}</span>
            </h2>
            <v-lazy
              v-for="(item, idx) in recipeSuggestions.missingItems"
              :key="`${idx}-missing`"
              min-height="132"
            >
              <RecipeSuggestion
                class="sp-stagger-item"
                :style="{ '--i': idx }"
                :recipe="item.recipe"
                :missing-foods="item.missingFoods"
                :missing-tools="item.missingTools"
                :substituted-foods="item.substitutedFoods"
                :disable-checkbox="state.loading"
                @add-food="addFood"
                @remove-food="removeFood"
                @add-tool="addTool"
                @remove-tool="removeTool"
              />
            </v-lazy>
          </div>
        </template>
        <AppLoader
          v-else-if="!state.recipesReady"
          :waiting-text="$t('general.loading-recipes')"
        />
        <BaseEmptyState
          v-else
          doodle="pot"
          tint="matcha"
          :title="hasPicks ? $t('recipe-finder.no-recipes-found') : $t('recipe-finder.start-with-what-you-have')"
          :message="hasPicks ? $t('recipe-finder.no-recipes-found-description') : $t('recipe-finder.start-with-ingredients')"
        />
      </section>
    </div>
    <AppLoader
      v-else
      :waiting-text="$t('general.loading-recipes')"
    />
  </div>
</template>

<script setup lang="ts">
import { watchDebounced } from "@vueuse/core";
import { useUserApi } from "~/composables/api";
import { usePublicExploreApi } from "~/composables/api/api-client";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useFoodStore, useOrganizerStores, usePublicFoodStore, useToolStore, usePublicToolStore } from "~/composables/store";
import type { IngredientFoodOut, RecipeSuggestionQuery, RecipeSuggestionResponseItem, ToolOut } from "~/lib/api/types/recipe";
import QueryFilterChips from "~/components/Domain/QueryFilterChips.vue";
import { type Field, useQueryFilterBuilder } from "~/composables/use-query-filter-builder";
import { useRecipeFilterFields } from "~/composables/use-recipe-filter-fields";
import RecipeSuggestion from "~/components/Domain/Recipe/RecipeSuggestion.vue";
import SearchFilter from "~/components/Domain/SearchFilter.vue";
import { useRecipeFinderPreferences } from "~/composables/use-users/preferences";
import { hasSearchCriteria, normalizeMissingItemLimit } from "~/lib/recipe/recipe-finder";

interface RecipeSuggestions {
  readyToMake: RecipeSuggestionResponseItem[];
  missingItems: RecipeSuggestionResponseItem[];
}

const i18n = useI18n();
const auth = useSporkAuth();
const route = useRoute();

useSeoMeta({
  title: i18n.t("recipe-finder.recipe-finder"),
});

const hasPicks = computed(() => selectedFoods.value.length > 0 || selectedTools.value.length > 0);

const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const { isOwnGroup } = useLoggedInState();
const api = isOwnGroup.value ? useUserApi() : usePublicExploreApi(groupSlug.value).explore;

const preferences = useRecipeFinderPreferences();
const state = reactive({
  ready: false,
  loading: false,
  recipesReady: false,
  settingsMenu: false,
  queryFilterJSON: preferences.value.queryFilterJSON,
  settings: {
    maxMissingFoods: normalizeMissingItemLimit(preferences.value.maxMissingFoods),
    maxMissingTools: normalizeMissingItemLimit(preferences.value.maxMissingTools),
    includeFoodsOnHand: preferences.value.includeFoodsOnHand,
    includeToolsOnHand: preferences.value.includeToolsOnHand,
    includeSubstitutions: preferences.value.includeSubstitutions,
    queryFilter: preferences.value.queryFilter,
    limit: 20,
  },
});

const maxMissingFoods = computed({
  get: () => state.settings.maxMissingFoods,
  set: (value) => {
    state.settings.maxMissingFoods = normalizeMissingItemLimit(value);
  },
});

const maxMissingTools = computed({
  get: () => state.settings.maxMissingTools,
  set: (value) => {
    state.settings.maxMissingTools = normalizeMissingItemLimit(value);
  },
});

onMounted(() => {
  if (!isOwnGroup.value) {
    state.settings.includeFoodsOnHand = false;
    state.settings.includeToolsOnHand = false;
  }
});

watch(
  () => state,
  (newState) => {
    preferences.value.queryFilter = newState.settings.queryFilter;
    preferences.value.queryFilterJSON = newState.queryFilterJSON;
    preferences.value.maxMissingFoods = newState.settings.maxMissingFoods;
    preferences.value.maxMissingTools = newState.settings.maxMissingTools;
    preferences.value.includeFoodsOnHand = newState.settings.includeFoodsOnHand;
    preferences.value.includeToolsOnHand = newState.settings.includeToolsOnHand;
    preferences.value.includeSubstitutions = newState.settings.includeSubstitutions;
  },
  {
    deep: true,
  },
);

const foodStore = isOwnGroup.value ? useFoodStore() : usePublicFoodStore(groupSlug.value);
const foods = foodStore.store;
const selectedFoods = ref<IngredientFoodOut[]>([]);
function addFood(food: IngredientFoodOut) {
  selectedFoods.value = [...selectedFoods.value, food];
  handleFoodUpdates();
}
function removeFood(food: IngredientFoodOut) {
  selectedFoods.value = selectedFoods.value.filter(f => f.id !== food.id);
  handleFoodUpdates();
}
function handleFoodUpdates() {
  selectedFoods.value.sort((a, b) => (a.pluralName || a.name).localeCompare(b.pluralName || b.name));
  preferences.value.foodIds = selectedFoods.value.map(food => food.id);
}
watch(
  () => selectedFoods.value,
  () => {
    handleFoodUpdates();
  },
);

const toolStore = isOwnGroup.value ? useToolStore() : usePublicToolStore(groupSlug.value);
const tools = toolStore.store;
const selectedTools = ref<ToolOut[]>([]);
function addTool(tool: ToolOut) {
  selectedTools.value = [...selectedTools.value, tool];
  handleToolUpdates();
}
function removeTool(tool: ToolOut) {
  selectedTools.value = selectedTools.value.filter(t => t.id !== tool.id);
  handleToolUpdates();
}
function handleToolUpdates() {
  selectedTools.value.sort((a, b) => a.name.localeCompare(b.name));
  preferences.value.toolIds = selectedTools.value.map(tool => tool.id);
}
watch(
  () => selectedTools.value,
  () => {
    handleToolUpdates();
  },
);

async function hydrateFoods() {
  if (!preferences.value.foodIds.length) {
    return;
  }
  if (!foodStore.store.value.length) {
    await foodStore.actions.refresh();
  }

  const foods = preferences.value.foodIds
    .map(foodId => foodStore.store.value.find(food => food.id === foodId))
    .filter(food => !!food);

  selectedFoods.value = foods;
}

async function hydrateTools() {
  if (!preferences.value.toolIds.length) {
    return;
  }
  if (!toolStore.store.value.length) {
    await toolStore.actions.refresh();
  }

  const tools = preferences.value.toolIds
    .map(toolId => toolStore.store.value.find(tool => tool.id === toolId))
    .filter(tool => !!tool);

  selectedTools.value = tools;
}

onMounted(async () => {
  await Promise.all([hydrateFoods(), hydrateTools(), hydrateFilters()]);
  state.ready = true;
  if (!selectedFoods.value.length && !selectedTools.value.length) {
    // The watcher does not start a search, because no value changes.
    // Start the search here. The search can use the On Hand foods.
    await searchSuggestions();
  }
});

const recipeResponseItems = ref<RecipeSuggestionResponseItem[]>([]);
const recipeSuggestions = computed<RecipeSuggestions>(() => {
  const readyToMake: RecipeSuggestionResponseItem[] = [];
  const missingItems: RecipeSuggestionResponseItem[] = [];
  recipeResponseItems.value.forEach((responseItem) => {
    if (responseItem.missingFoods.length === 0 && responseItem.missingTools.length === 0) {
      readyToMake.push(responseItem);
    }
    else {
      missingItems.push(responseItem);
    };
  });

  return {
    readyToMake,
    missingItems,
  };
});

let latestRequestId = 0;

async function searchSuggestions() {
  const requestId = ++latestRequestId;
  const hasCriteria = hasSearchCriteria({
    foodCount: selectedFoods.value.length,
    toolCount: selectedTools.value.length,
    queryFilter: state.settings.queryFilter,
    includeFoodsOnHand: state.settings.includeFoodsOnHand,
  });
  if (!hasCriteria) {
    recipeResponseItems.value = [];
    state.loading = false;
    state.recipesReady = true;
    return;
  }

  state.loading = true;
  const { data } = await api.recipes.getSuggestions(
    {
      limit: state.settings.limit,
      queryFilter: state.settings.queryFilter,
      maxMissingFoods: state.settings.maxMissingFoods,
      maxMissingTools: state.settings.maxMissingTools,
      includeFoodsOnHand: state.settings.includeFoodsOnHand,
      includeToolsOnHand: state.settings.includeToolsOnHand,
      includeSubstitutions: state.settings.includeSubstitutions,
    } as RecipeSuggestionQuery,
    selectedFoods.value.map(food => food.id),
    selectedTools.value.map(tool => tool.id),
  );
  // A newer search can finish first
  if (requestId !== latestRequestId) {
    return;
  }

  state.loading = false;
  if (!data) {
    return;
  }
  recipeResponseItems.value = data.items;
  state.recipesReady = true;
}

watchDebounced(
  [selectedFoods, selectedTools, state.settings],
  searchSuggestions,
  {
    debounce: 500,
  },
);

// Tools are left out on purpose: the finder has its own tool picker with "max missing tools",
// and a second tool filter would contradict it.
const filterFieldDefs = useRecipeFilterFields({ exclude: ["tools.id"] });

const { buildAppliedQueryFilterString, fieldsFromJSON, fieldsToJSON, getAppliedFields, isOrganizerType } = useQueryFilterBuilder();
const filterStores = useOrganizerStores(filterFieldDefs.map(fieldDef => fieldDef.type).filter(isOrganizerType));
const filterFields = ref<Field[]>([]);

function syncQueryFilter() {
  state.settings.queryFilter = buildAppliedQueryFilterString(filterFields.value);
  state.queryFilterJSON = fieldsToJSON(getAppliedFields(filterFields.value));
}

watch(filterFields, syncQueryFilter);

async function hydrateFilters() {
  if (preferences.value.queryFilterJSON?.parts?.length) {
    try {
      filterFields.value = await fieldsFromJSON(preferences.value.queryFilterJSON, filterFieldDefs, filterStores);
    }
    catch (error) {
      console.error(error);
    }
  }

  // A saved filter that no longer loads would otherwise keep applying without a chip to show it
  syncQueryFilter();
}
</script>

<style scoped>
.sp-finder {
  max-width: var(--sp-content-max);
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 56px;
}

@media (min-width: 960px) {
  .sp-finder {
    padding: 16px 32px 64px;
  }
}

.sp-finder__layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 24px;
  margin-top: 24px;
}

@media (min-width: 960px) {
  .sp-finder__layout {
    grid-template-columns: 330px minmax(0, 1fr);
    align-items: start;
    gap: 32px;
  }
}

/* The paper card: what's in your kitchen */
.sp-finder__panel {
  position: relative;
  padding: 22px 20px 20px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-md);
}

@media (min-width: 960px) {
  .sp-finder__panel {
    position: sticky;
    top: calc(var(--sp-topbar-height) + 24px);
  }
}

.sp-finder__doodle {
  position: absolute;
  top: -18px;
  right: 14px;
  color: var(--sp-ink);
}

.sp-finder__panel-title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.35rem;
  line-height: 1.2;
}

.sp-finder__panel-hint {
  margin-top: 4px;
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
  line-height: 1.45;
}

.sp-finder__pickers {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
}

.sp-finder__picked {
  margin-top: 18px;
}

.sp-finder__label {
  margin: 0 0 8px;
  font-family: var(--sp-font-body);
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-finder__none {
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.35rem;
  line-height: 1.15;
  color: var(--sp-ink-muted);
  transform: rotate(-1deg);
}

.sp-finder__stickers {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 6px;
  max-height: 40vh;
  overflow-y: auto;
  padding: 3px 2px;
}

.sp-finder__stickers .v-chip {
  max-width: 100%;
}

.sp-finder__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.sp-finder__quiet.v-btn {
  height: 42px;
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
  box-shadow: var(--sp-shadow-xs);
}

.sp-finder__quiet.v-btn :deep(.v-btn__prepend .v-icon) {
  color: var(--sp-ink-muted);
}

/* The panel is narrow, so the chips always get their own line below the buttons */
.finder-filters :deep(.filter-chips) {
  flex-basis: 100%;
  order: 1;
}

.sp-finder__results {
  display: flex;
  flex-direction: column;
  gap: 28px;
  min-width: 0;
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.sp-finder__results--busy {
  opacity: 0.6;
}

.sp-finder__group {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sp-finder__group-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.35rem;
  line-height: 1.2;
}
</style>
