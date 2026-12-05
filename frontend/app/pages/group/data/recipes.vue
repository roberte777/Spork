<template>
  <div>
    <!-- Export Purge Confirmation Dialog -->
    <BaseDialog
      v-model="purgeExportsDialog"
      bottom-sheet
      :title="$t('data-pages.recipes.purge-exports')"
      color="error"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="purgeExports()"
    >
      <v-card-text> {{ $t('data-pages.recipes.are-you-sure-you-want-to-delete-all-export-data') }} </v-card-text>
    </BaseDialog>

    <!-- Base Dialog Object -->
    <BaseDialog
      ref="domDialog"
      v-model="dialog.state"
      bottom-sheet
      width="650px"
      :color="dialog.mode == MODES.delete ? 'error' : undefined"
      :icon="dialog.icon"
      :title="dialog.title"
      :submit-text="$t('general.submit')"
      :can-submit="dialog.mode != MODES.delete"
      :can-delete="dialog.mode == MODES.delete"
      @submit="dialog.callback"
      @delete="dialog.callback"
    >
      <v-card-text v-if="dialog.mode == MODES.tag">
        <RecipeOrganizerSelector
          v-model="toSetTags"
          selector-type="tags"
        />
      </v-card-text>
      <v-card-text v-else-if="dialog.mode == MODES.category">
        <RecipeOrganizerSelector
          v-model="toSetCategories"
          selector-type="categories"
        />
      </v-card-text>
      <v-card-text v-else-if="dialog.mode == MODES.delete">
        <p class="h4">
          {{ $t('data-pages.recipes.confirm-delete-recipes') }}
        </p>
        <v-card variant="outlined">
          <v-virtual-scroll
            height="400"
            item-height="25"
            :items="selected"
          >
            <template #default="{ item }">
              <v-list-item class="pb-2">
                <v-list-item-title>{{ item.name }}</v-list-item-title>
              </v-list-item>
            </template>
          </v-virtual-scroll>
        </v-card>
      </v-card-text>
      <v-card-text v-else-if="dialog.mode == MODES.export">
        <p class="h4">
          {{ $t('data-pages.recipes.the-following-recipes-selected-length-will-be-exported',
                [selected.length]) }}
        </p>
        <v-card variant="outlined">
          <v-virtual-scroll
            height="400"
            item-height="25"
            :items="selected"
          >
            <template #default="{ item }">
              <v-list-item class="pb-2">
                <v-list-item-title>{{ item.name }}</v-list-item-title>
              </v-list-item>
            </template>
          </v-virtual-scroll>
        </v-card>
      </v-card-text>
      <v-card-text
        v-else-if="dialog.mode == MODES.updateSettings"
        class="px-12"
      >
        <p>{{ $t('data-pages.recipes.settings-chosen-explanation') }}</p>
        <div class="mx-auto">
          <RecipeSettingsSwitches v-model="recipeSettings" />
        </div>
        <p class="text-center mb-0">
          <i>{{ $t('data-pages.recipes.selected-length-recipe-s-settings-will-be-updated', selected.length) }}</i>
        </p>
      </v-card-text>
      <v-card-text v-else-if="dialog.mode == MODES.changeOwner">
        <v-select
          v-model="selectedOwner"
          :items="allUsers"
          item-title="fullName"
          item-value="id"
          :label="$t('general.owner')"
          hide-details
        >
          <template #prepend>
            <UserAvatar
              :user-id="selectedOwner"
              :tooltip="false"
            />
          </template>
        </v-select>
        <v-card-text
          v-if="selectedOwnerHousehold"
          class="d-flex"
          style="align-items: flex-end;"
        >
          <v-icon>{{ $globals.icons.household }}</v-icon>
          <span class="pl-1">{{ selectedOwnerHousehold.name }}</span>
        </v-card-text>
      </v-card-text>
    </BaseDialog>
    <SettingsSection
      class="sp-recipes-data"
      :icon="$globals.icons.primary"
      :title="$t('data-pages.recipes.recipe-data')"
      :description="$t('data-pages.recipes.recipe-data-description')"
    >
      <div class="sp-recipes-data__bar">
        <v-text-field
          v-model="search"
          class="sp-recipes-data__search"
          :prepend-inner-icon="$globals.icons.search"
          :placeholder="$t('search.search')"
          :aria-label="$t('search.search')"
          variant="solo-filled"
          flat
          density="comfortable"
          hide-details
          clearable
          rounded
        />
        <div class="sp-recipes-data__tools">
          <v-menu
            :close-on-content-click="false"
            location="bottom end"
          >
            <template #activator="{ props }">
              <v-btn
                variant="outlined"
                :prepend-icon="$globals.icons.cog"
                v-bind="props"
              >
                {{ $t('data-pages.columns') }}
              </v-btn>
            </template>
            <v-card class="sp-recipes-data__columns">
              <p class="sp-recipes-data__columns-title">
                {{ $t('data-pages.recipes.recipe-columns') }}
              </p>
              <v-checkbox
                v-for="(_, key) in headers"
                :key="key"
                v-model="headers[key]"
                density="compact"
                :label="headerLabels[key]"
                hide-details
              />
            </v-card>
          </v-menu>
          <BaseOverflowButton
            :disabled="selected.length < 1"
            mode="event"
            color="primary"
            variant="flat"
            :btn-text="selected.length > 0 ? $t('data-pages.recipes.act-on-selected', { count: selected.length }, selected.length) : undefined"
            :items="actions"
            @export-selected="openDialog(MODES.export)"
            @tag-selected="openDialog(MODES.tag)"
            @categorize-selected="openDialog(MODES.category)"
            @delete-selected="openDialog(MODES.delete)"
            @update-settings="openDialog(MODES.updateSettings)"
            @change-owner="openDialog(MODES.changeOwner)"
          />
        </div>
      </div>
      <p
        v-if="selected.length < 1"
        class="sp-recipes-data__hint"
      >
        {{ $t('data-pages.recipes.select-to-act') }}
      </p>
      <div class="sp-recipes-data__table">
        <RecipeDataTable
          v-model="selected"
          :loading="loading"
          :recipes="allRecipes"
          :show-headers="headers"
          :search="search"
        />
      </div>
      <div class="sp-recipes-data__foot">
        <v-btn
          variant="text"
          :prepend-icon="$globals.icons.database"
          @click="
            selectAll();
            openDialog(MODES.export);
          "
        >
          {{ $t('general.export-all') }}
        </v-btn>
      </div>
    </SettingsSection>

    <SettingsSection
      class="mt-5"
      :icon="$globals.icons.database"
      tint="lavender"
      :title="$t('data-pages.recipes.data-exports')"
      :description="$t('data-pages.recipes.data-exports-description')"
    >
      <template #aside>
        <v-btn
          variant="outlined"
          color="error"
          :prepend-icon="$globals.icons.delete"
          @click="purgeExportsDialog = true"
        >
          {{ $t('data-pages.recipes.delete-all-exports') }}
        </v-btn>
      </template>
      <GroupExportData :exports="groupExports" />
    </SettingsSection>
  </div>
</template>

<script setup lang="ts">
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import RecipeDataTable from "~/components/Domain/Recipe/RecipeDataTable.vue";
import RecipeOrganizerSelector from "~/components/Domain/Recipe/RecipeOrganizerSelector.vue";
import { useUserApi } from "~/composables/api";
import { useRecipes, allRecipes } from "~/composables/recipes";
import type { RecipeSettings, RecipeSummary } from "~/lib/api/types/recipe";
import GroupExportData from "~/components/Domain/Group/GroupExportData.vue";
import type { GroupDataExport } from "~/lib/api/types/group";
import type { MenuItem } from "~/components/global/BaseOverflowButton.vue";
import RecipeSettingsSwitches from "~/components/Domain/Recipe/RecipeSettingsSwitches.vue";
import { useUserStore } from "~/composables/store/use-user-store";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import { useHouseholdStore } from "~/composables/store/use-household-store";

enum MODES {
  tag = "tag",
  category = "category",
  export = "export",
  delete = "delete",
  updateSettings = "updateSettings",
  changeOwner = "changeOwner",
}

definePageMeta({
  scrollToTop: true,
});

const i18n = useI18n();
const auth = useSporkAuth();
const { $globals } = useNuxtApp();

useSeoMeta({
  title: i18n.t("data-pages.recipes.recipe-data"),
});

const { refreshRecipes } = useRecipes(true, true, false, `householdId=${auth.user.value?.householdId || ""}`);
const selected = ref<RecipeSummary[]>([]);
const search = ref("");

function resetAll() {
  selected.value = [];
  toSetTags.value = [];
  toSetCategories.value = [];
  loading.value = false;
}

const headers = reactive({
  id: false,
  owner: false,
  tags: true,
  tools: true,
  categories: true,
  recipeServings: false,
  recipeYieldQuantity: false,
  recipeYield: false,
  dateAdded: false,
});

const headerLabels = {
  id: i18n.t("general.id"),
  owner: i18n.t("general.owner"),
  tags: i18n.t("tag.tags"),
  categories: i18n.t("recipe.categories"),
  tools: i18n.t("tool.tools"),
  recipeServings: i18n.t("recipe.recipe-servings"),
  recipeYieldQuantity: i18n.t("recipe.recipe-yield"),
  recipeYield: i18n.t("recipe.recipe-yield-text"),
  dateAdded: i18n.t("general.date-added"),
};

const actions: MenuItem[] = [
  {
    icon: $globals.icons.database,
    text: i18n.t("export.export"),
    event: "export-selected",
  },
  {
    icon: $globals.icons.tags,
    text: i18n.t("data-pages.recipes.tag"),
    event: "tag-selected",
  },
  {
    icon: $globals.icons.categories,
    text: i18n.t("data-pages.recipes.categorize"),
    event: "categorize-selected",
  },
  {
    icon: $globals.icons.cog,
    text: i18n.t("data-pages.recipes.update-settings"),
    event: "update-settings",
  },
  {
    icon: $globals.icons.user,
    text: i18n.t("general.change-owner"),
    event: "change-owner",
  },
  {
    icon: $globals.icons.delete,
    text: i18n.t("general.delete"),
    event: "delete-selected",
  },
];

const api = useUserApi();
const loading = ref(false);

// ===============================================================
// Group Exports

const purgeExportsDialog = ref(false);

async function purgeExports() {
  await api.bulk.purgeExports();
  refreshExports();
}

const groupExports = ref<GroupDataExport[]>([]);

async function refreshExports() {
  const { data } = await api.bulk.fetchExports();

  if (data) {
    groupExports.value = data;
  }
}

onMounted(async () => {
  await refreshExports();
});
// ===============================================================
// All Recipes

function selectAll() {
  selected.value = allRecipes.value;
}

async function exportSelected() {
  loading.value = true;
  const { data } = await api.bulk.bulkExport({
    recipes: selected.value.map(x => x.slug),
    exportType: "json",
  });

  if (data) {
    console.log(data);
  }

  resetAll();
  refreshExports();
}

const toSetTags = ref([]);

async function tagSelected() {
  loading.value = true;

  const recipes = selected.value.map(x => x.slug);
  await api.bulk.bulkTag({ recipes, tags: toSetTags.value });
  await refreshRecipes();
  resetAll();
}

const toSetCategories = ref([]);

async function categorizeSelected() {
  loading.value = true;

  const recipes = selected.value.map(x => x.slug);
  await api.bulk.bulkCategorize({ recipes, categories: toSetCategories.value });
  await refreshRecipes();
  resetAll();
}

async function deleteSelected() {
  loading.value = true;

  const recipes = selected.value.map(x => x.slug);

  await api.bulk.bulkDelete({ recipes });

  await refreshRecipes();
  resetAll();
}

const recipeSettings = reactive<RecipeSettings>({
  public: false,
  showNutrition: false,
  showAssets: false,
  landscapeView: false,
  disableComments: false,
  locked: false,
});

async function updateSettings() {
  loading.value = true;

  const recipes = selected.value.map(x => x.slug);

  await api.bulk.bulkSetSettings({ recipes, settings: recipeSettings });

  await refreshRecipes();
  resetAll();
}

async function changeOwner() {
  if (!selected.value.length || !selectedOwner.value) {
    return;
  }

  selected.value.forEach((r) => {
    r.userId = selectedOwner.value;
  });

  loading.value = true;
  await api.recipes.patchMany(selected.value);

  await refreshRecipes();
  resetAll();
}

// ============================================================
// Dialog Management

const dialog = reactive({
  state: false,
  title: i18n.t("data-pages.recipes.tag-recipes"),
  mode: MODES.tag,
  tag: "",
  callback: () => {
    // Stub function to be overwritten
    return Promise.resolve();
  },
  icon: $globals.icons.tags,
});

function openDialog(mode: MODES) {
  const titles: Record<MODES, string> = {
    [MODES.tag]: i18n.t("data-pages.recipes.tag-recipes"),
    [MODES.category]: i18n.t("data-pages.recipes.categorize-recipes"),
    [MODES.export]: i18n.t("data-pages.recipes.export-recipes"),
    [MODES.delete]: i18n.t("data-pages.recipes.delete-recipes"),
    [MODES.updateSettings]: i18n.t("data-pages.recipes.update-settings"),
    [MODES.changeOwner]: i18n.t("general.change-owner"),
  };

  const callbacks: Record<MODES, () => Promise<void>> = {
    [MODES.tag]: tagSelected,
    [MODES.category]: categorizeSelected,
    [MODES.export]: exportSelected,
    [MODES.delete]: deleteSelected,
    [MODES.updateSettings]: updateSettings,
    [MODES.changeOwner]: changeOwner,
  };

  const icons: Record<MODES, string> = {
    [MODES.tag]: $globals.icons.tags,
    [MODES.category]: $globals.icons.categories,
    [MODES.export]: $globals.icons.database,
    [MODES.delete]: $globals.icons.delete,
    [MODES.updateSettings]: $globals.icons.cog,
    [MODES.changeOwner]: $globals.icons.user,
  };

  dialog.mode = mode;
  dialog.title = titles[mode];
  dialog.callback = callbacks[mode];
  dialog.icon = icons[mode];
  dialog.state = true;
}

const { store: allUsers } = useUserStore();
const { store: households } = useHouseholdStore();
const selectedOwner = ref("");
const selectedOwnerHousehold = computed(() => {
  if (!selectedOwner.value) {
    return null;
  }

  const owner = allUsers.value.find(u => u.id === selectedOwner.value);
  if (!owner) {
    return null;
  };

  return households.value.find(h => h.id === owner.householdId);
});
</script>

<style scoped>
.sp-recipes-data__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
}

.sp-recipes-data__search {
  flex: 1 1 260px;
  max-width: 380px;
}

.sp-recipes-data__tools {
  flex: 1 1 auto;
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.sp-recipes-data__hint {
  margin-top: 10px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-recipes-data__table {
  margin-top: 14px;
}

.sp-recipes-data__table :deep(.v-table) {
  border: 0;
  background: transparent;
}

.sp-recipes-data__columns {
  padding: 10px 14px 12px;
  min-width: 220px;
}

.sp-recipes-data__columns-title {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-bottom: 4px;
}

.sp-recipes-data__foot {
  display: flex;
  justify-content: flex-end;
  padding-top: 12px;
  margin-top: 4px;
  border-top: 2px dashed var(--sp-line);
}

/* Phones: the table scrolls sideways inside the card, with the tick box and name pinned */
@media (max-width: 959.98px) {
  .sp-recipes-data__table {
    margin-inline: -16px;
    border-block: 1px solid var(--sp-line);
  }

  .sp-recipes-data__table :deep(:is(td, th):nth-child(1)) {
    position: sticky;
    left: 0;
    z-index: 2;
    background: var(--sp-surface);
  }

  .sp-recipes-data__table :deep(:is(td, th):nth-child(2)) {
    position: sticky;
    left: 56px;
    z-index: 2;
    min-width: 170px;
    white-space: normal;
    background: var(--sp-surface);
    box-shadow: 1px 0 0 var(--sp-line-strong);
  }
}

@media (max-width: 599.98px) {
  .sp-recipes-data__search {
    max-width: none;
    flex-basis: 100%;
  }

  .sp-recipes-data__tools {
    justify-content: flex-start;
  }
}
</style>
