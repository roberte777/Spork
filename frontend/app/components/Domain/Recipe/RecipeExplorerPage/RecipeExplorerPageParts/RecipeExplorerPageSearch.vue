<template>
  <form
    class="sp-explorer-search"
    role="search"
    @submit.prevent="search"
  >
    <div
      class="sp-explorer-search__field"
      data-page-search
    >
      <v-text-field
        ref="input"
        v-model="state.search"
        variant="solo"
        rounded
        hide-details
        clearable
        single-line
        :placeholder="$t('search.search-recipes')"
        :aria-label="$t('search.search-recipes')"
        :prepend-inner-icon="$globals.icons.search"
        @keyup.enter="hideKeyboard"
      />
    </div>
    <div class="sp-explorer-search__row">
      <QueryFilterChips
        v-model:fields="filterFields"
        :field-defs="fieldDefs"
      />
      <div class="sp-explorer-search__end">
        <!-- Sort Options -->
        <v-menu location="bottom end">
          <template #activator="{ props }">
            <v-btn
              class="sp-quiet-pill"
              variant="outlined"
              v-bind="props"
              :aria-label="`${$t('general.sort')}: ${sortText}`"
            >
              <v-icon start>
                {{ state.orderDirection === "asc" ? $globals.icons.sortDescending : $globals.icons.sortAscending }}
              </v-icon>
              {{ sortText }}
            </v-btn>
          </template>
          <v-list>
            <v-list-item
              :prepend-icon="state.orderDirection === 'asc' ? $globals.icons.sortAscending : $globals.icons.sortDescending"
              :title="state.orderDirection === 'asc' ? $t('general.sort-descending') : $t('general.sort-ascending')"
              @click="toggleOrderDirection"
            />
            <v-divider class="my-1" />
            <v-list-item
              v-for="v in sortable"
              :key="v.name"
              :active="state.orderBy === v.value"
              color="primary"
              @click.stop="v.value === 'random' ? setRandomOrderByWrapper() : setOrderBy(v.value)"
            >
              <template #prepend>
                <v-icon>{{ v.icon }}</v-icon>
              </template>

              <template #title>
                <span>{{ v.name }}</span>
                <v-icon
                  v-if="v.value === 'random' && showRandomLoading"
                  size="small"
                  class="ml-3"
                >
                  {{ $globals.icons.refreshCircle }}
                </v-icon>
              </template>
              <template
                v-if="state.orderBy === v.value"
                #append
              >
                <v-icon
                  size="small"
                  :icon="$globals.icons.check"
                />
              </template>
            </v-list-item>
          </v-list>
        </v-menu>

        <v-btn
          class="sp-quiet-pill sp-quiet-pill--text"
          variant="text"
          :prepend-icon="$globals.icons.refresh"
          @click="reset"
        >
          {{ $t("general.reset") }}
        </v-btn>
      </div>
    </div>
  </form>
</template>

<script setup lang="ts">
import QueryFilterChips from "~/components/Domain/QueryFilterChips.vue";
import { useRecipeExplorerSearch, clearRecipeExplorerSearchState } from "~/composables/use-recipe-explorer-search";

const emit = defineEmits<{
  ready: [];
}>();

const auth = useSporkAuth();
const { isOwnGroup } = useLoggedInState();
const route = useRoute();
const { $globals } = useNuxtApp();
const i18n = useI18n();
const showRandomLoading = ref(false);

const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const {
  state,
  fieldDefs,
  filterFields,
  passedQueryWithSeed,
  search,
  reset,
  toggleOrderDirection,
  setOrderBy,
  setRandomOrderBy,
  filterItems,
  initialize,
} = useRecipeExplorerSearch(groupSlug);

defineExpose({
  passedQueryWithSeed,
  filterItems,
  reset,
});

onMounted(async () => {
  await initialize();
  emit("ready");
});

onUnmounted(() => {
  // Clear the cache when component unmounts to ensure fresh state on remount
  clearRecipeExplorerSearchState(groupSlug.value);
});

const sortText = computed(() => {
  const orderBy = !isOwnGroup.value && state.value.orderBy === "last_made" ? "created_at" : state.value.orderBy;
  const sort = sortable.value.find(s => s.value === orderBy);
  if (!sort) return "";
  return `${sort.name}`;
});

const sortable = computed(() => [
  {
    icon: $globals.icons.orderAlphabeticalAscending,
    name: i18n.t("general.sort-alphabetically"),
    value: "name",
  },
  {
    icon: $globals.icons.newBox,
    name: i18n.t("general.created"),
    value: "created_at",
  },
  {
    icon: $globals.icons.chefHat,
    name: i18n.t("general.last-made"),
    value: "last_made",
  },
  {
    icon: $globals.icons.star,
    name: i18n.t("general.rating"),
    value: "rating",
  },
  {
    icon: $globals.icons.clockOutline,
    name: i18n.t("recipe.total-time"),
    value: "total_time_seconds",
  },
  {
    icon: $globals.icons.update,
    name: i18n.t("general.updated"),
    value: "updated_at",
  },
  {
    icon: $globals.icons.diceMultiple,
    name: i18n.t("general.random"),
    value: "random",
  },
].filter(item => isOwnGroup.value || item.value !== "last_made"));

// Methods
const input: Ref<any> = ref(null);

function hideKeyboard() {
  input.value?.blur();
}

// function to show refresh icon
async function setRandomOrderByWrapper() {
  if (!showRandomLoading.value) {
    showRandomLoading.value = true;
  }
  await setRandomOrderBy();
}
</script>

<style scoped>
.sp-explorer-search {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* The page's one search: a big pill */
.sp-explorer-search__field :deep(.v-field) {
  min-height: 60px;
  padding-inline: 10px 8px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-md);
  font-size: 1.0625rem;
  transition: box-shadow var(--sp-dur) var(--sp-ease-out);
}

.sp-explorer-search__field :deep(.v-field--focused) {
  box-shadow:
    0 0 0 2px var(--sp-primary),
    var(--sp-shadow-md);
}

.sp-explorer-search__field :deep(.v-field__input) {
  min-height: 58px;
  padding-top: 0;
  padding-bottom: 0;
}

.sp-explorer-search__field :deep(.v-field__prepend-inner > .v-icon) {
  opacity: 1;
  color: var(--sp-primary);
  margin-inline: 6px 4px;
}

.sp-explorer-search__field :deep(input::placeholder) {
  color: var(--sp-ink-muted);
  opacity: 1;
}

.sp-explorer-search__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.sp-explorer-search__end {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
}

/* Quiet controls: ink on the page, never the rose of the main action */
.sp-quiet-pill.v-btn {
  height: 42px;
  padding-inline: 16px;
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
  box-shadow: var(--sp-shadow-xs);
}

.sp-quiet-pill.v-btn :deep(.v-icon) {
  color: var(--sp-ink-muted);
}

.sp-quiet-pill--text.v-btn {
  background: transparent;
  border-color: transparent;
  box-shadow: none;
  color: var(--sp-ink-muted);
  padding-inline: 12px;
}

@media (hover: hover) {
  .sp-quiet-pill.v-btn:hover {
    border-color: color-mix(in srgb, var(--sp-ink) 30%, transparent);
  }

  .sp-quiet-pill--text.v-btn:hover {
    color: var(--sp-ink);
  }
}

@media (max-width: 599.98px) {
  .sp-explorer-search__field :deep(.v-field) {
    min-height: 54px;
  }

  .sp-explorer-search__field :deep(.v-field__input) {
    min-height: 52px;
  }

  .sp-quiet-pill.v-btn {
    height: 44px;
    padding-inline: 14px;
  }
}
</style>
