<template>
  <div class="sp-explorer">
    <header class="sp-explorer__hero">
      <div class="sp-explorer__heading">
        <BasePageTitle
          align="start"
          class="mt-0"
          :eyebrow="eyebrow"
          :title="isFavorites ? $t('general.favorites') : $t('general.recipes')"
          :squiggle-width="96"
        />
        <BaseDoodle
          :name="isFavorites ? 'heart' : 'whisk'"
          :size="$vuetify.display.xs ? 52 : 72"
          animation="bob"
          class="sp-explorer__doodle"
        />
      </div>
      <RecipeExplorerPageSearch
        ref="searchComponent"
        @ready="onSearchReady"
      />
    </header>

    <hr class="sp-rule-dashed sp-explorer__rule">

    <RecipeCardSection
      v-if="ready"
      :recipes="recipes"
      :query="searchQuery"
      disable-sort
      @item-selected="onItemSelected"
      @replace-recipes="replaceRecipes"
      @append-recipes="appendRecipes"
    >
      <template #empty>
        <BaseEmptyState
          v-if="isFavorites"
          doodle="heart"
          :title="$t('recipe.no-favorites-yet')"
          :message="$t('recipe.no-favorites-yet-message')"
        />
        <BaseEmptyState
          v-else-if="isSearching"
          doodle="search"
          tint="lavender"
          :title="$t('recipe.no-recipes-match')"
          :message="$t('recipe.no-recipes-match-message')"
        >
          <template #actions>
            <v-btn
              variant="outlined"
              class="sp-explorer__reset"
              :prepend-icon="$globals.icons.refresh"
              @click="resetSearch"
            >
              {{ $t("search.clear-search") }}
            </v-btn>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          doodle="plate"
          :title="$t('recipe.no-recipes-yet')"
          :message="$t('recipe.no-recipes-yet-message')"
        >
          <template
            v-if="isOwnGroup"
            #actions
          >
            <BaseButton
              create
              :to="`/g/${groupSlug}/r/create/url`"
            >
              {{ $t("recipe.add-a-recipe") }}
            </BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </RecipeCardSection>
  </div>
</template>

<script setup lang="ts">
import RecipeExplorerPageSearch from "./RecipeExplorerPageParts/RecipeExplorerPageSearch.vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import RecipeCardSection from "~/components/Domain/Recipe/RecipeCardSection.vue";
import { useLazyRecipes } from "~/composables/recipes";
import { getFavoritesRoute } from "~/composables/use-recipe-explorer-search";
import type { RecipeSearchQuery } from "~/lib/api/user/recipes/recipe";

const auth = useSporkAuth();
const route = useRoute();
const i18n = useI18n();

const { isOwnGroup } = useLoggedInState();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const { recipes, appendRecipes, replaceRecipes } = useLazyRecipes(isOwnGroup.value ? null : groupSlug.value);

const ready = ref(false);
const searchComponent = ref<InstanceType<typeof RecipeExplorerPageSearch>>();

const searchQuery = computed(() => {
  return searchComponent.value?.passedQueryWithSeed || {};
});

const isSearching = computed(() => {
  const query = searchQuery.value as RecipeSearchQuery;
  return !!(query.search || query.queryFilter);
});

// The favourites link opens the explorer with a "favorited by me" filter; greet it as its own page
const isFavorites = computed(() => {
  const userId = auth.user.value?.id;
  if (!userId) {
    return false;
  }
  return route.query.queryFilter === getFavoritesRoute(groupSlug.value, userId).query.queryFilter;
});

const eyebrow = computed(() => {
  if (isFavorites.value) {
    return i18n.t("recipe.saved-for-later");
  }
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) return i18n.t("recipe.greeting-morning");
  if (hour >= 12 && hour < 17) return i18n.t("recipe.greeting-afternoon");
  if (hour >= 17 && hour < 22) return i18n.t("recipe.greeting-evening");
  return i18n.t("recipe.greeting-late");
});

function onSearchReady() {
  ready.value = true;
}

function onItemSelected(item: any, urlPrefix: string) {
  searchComponent.value?.filterItems(item, urlPrefix);
}

function resetSearch() {
  searchComponent.value?.reset();
}
</script>

<style scoped>
.sp-explorer {
  /* Wider than other pages: on a big screen the grid simply gets more columns */
  max-width: 1640px;
  margin: 0 auto;
  padding: 12px var(--sp-gutter) 48px;
}

@media (min-width: 960px) {
  .sp-explorer {
    padding: 16px 32px 64px;
  }
}

.sp-explorer__hero {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.sp-explorer__heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
}

.sp-explorer__doodle {
  color: var(--sp-ink);
  margin: 0 12px 4px 0;
  flex: none;
}

.sp-explorer__rule {
  margin: 24px 0 18px;
}

.sp-explorer__reset.v-btn {
  color: var(--sp-ink);
  border-color: var(--sp-line-strong);
}
</style>
