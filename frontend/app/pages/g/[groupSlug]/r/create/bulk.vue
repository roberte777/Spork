<template>
  <RecipeCreateForm
    :title="$t('recipe.bulk-url-import')"
    :lead="$t('recipe.create-bulk-lead')"
  >
    <ol
      v-if="bulkUrls.length"
      class="sp-bulk"
    >
      <li
        v-for="(_, idx) in bulkUrls"
        :key="'bulk-url' + idx"
        class="sp-bulk__row"
      >
        <span
          class="sp-bulk__num"
          aria-hidden="true"
        >{{ idx + 1 }}</span>
        <div class="sp-bulk__fields">
          <v-text-field
            v-model="bulkUrls[idx].url"
            :label="$t('new-recipe.recipe-url')"
            density="comfortable"
            validate-on="blur"
            autofocus
            hide-details
            clearable
            inputmode="url"
            :prepend-inner-icon="$globals.icons.link"
          />
          <div
            v-if="state.showCatTags"
            class="sp-bulk__organizers"
          >
            <RecipeOrganizerSelector
              v-model="bulkUrls[idx].categories"
              selector-type="categories"
              :input-attrs="{
                density: 'comfortable',
                hideDetails: true,
                clearable: true,
              }"
            />
            <RecipeOrganizerSelector
              v-model="bulkUrls[idx].tags"
              selector-type="tags"
              :input-attrs="{
                density: 'comfortable',
                hideDetails: true,
                clearable: true,
              }"
            />
          </div>
        </div>
        <v-btn
          icon
          variant="text"
          class="sp-bulk__remove"
          :aria-label="$t('recipe.create-remove-link', { number: idx + 1 })"
          @click="bulkUrls.splice(idx, 1)"
        >
          <v-icon :icon="$globals.icons.delete" />
        </v-btn>
      </li>
    </ol>
    <p
      v-else
      class="sp-bulk__empty"
    >
      {{ $t('recipe.create-bulk-empty') }}
    </p>

    <div class="sp-bulk__tools">
      <v-btn
        variant="outlined"
        class="sp-bulk__quiet"
        :prepend-icon="$globals.icons.createAlt"
        @click="bulkUrls.push({ url: '', categories: [], tags: [] })"
      >
        {{ $t('recipe.create-add-link') }}
      </v-btn>
      <RecipeDialogBulkAdd
        v-model="state.bulkDialog"
        @bulk-data="assignUrls"
      />
      <v-btn
        v-if="bulkUrls.length"
        variant="text"
        class="sp-bulk__clear"
        :prepend-icon="$globals.icons.close"
        @click="
          bulkUrls = [];
          lockBulkImport = false;
        "
      >
        {{ $t('general.clear') }}
      </v-btn>
    </div>

    <template #options>
      <RecipeCreateOption
        v-model="state.showCatTags"
        :label="$t('recipe.set-categories-and-tags')"
        :hint="$t('recipe.create-hint-set-categories-and-tags')"
      />
    </template>

    <template #actions>
      <BaseButton
        :disabled="bulkUrls.length === 0 || lockBulkImport"
        @click="bulkCreate"
      >
        <template #icon>
          {{ $globals.icons.check }}
        </template>
        {{ $t('recipe.create-import-all', { count: bulkUrls.length }, bulkUrls.length) }}
      </BaseButton>
    </template>

    <template #after>
      <section class="mt-4">
        <BaseCardSectionTitle :title="$t('recipe.bulk-imports')" />
        <ReportTable
          :items="reports"
          @delete="deleteReport"
        />
      </section>
    </template>
  </RecipeCreateForm>
</template>

<script setup lang="ts">
import RecipeCreateForm from "~/components/Domain/Recipe/RecipeCreateForm.vue";
import RecipeCreateOption from "~/components/Domain/Recipe/RecipeCreateOption.vue";
import { whenever } from "@vueuse/shared";
import { useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import RecipeOrganizerSelector from "~/components/Domain/Recipe/RecipeOrganizerSelector.vue";
import type { ReportSummary } from "~/lib/api/types/reports";
import RecipeDialogBulkAdd from "~/components/Domain/Recipe/RecipeDialogBulkAdd.vue";

const state = reactive({
  showCatTags: false,
  bulkDialog: false,
});

whenever(
  () => !state.showCatTags,
  () => {
    console.log("showCatTags changed");
  },
);

const api = useUserApi();
const i18n = useI18n();

const bulkUrls = ref([{ url: "", categories: [], tags: [] }]);
const lockBulkImport = ref(false);

async function bulkCreate() {
  if (bulkUrls.value.length === 0) {
    return;
  }

  const { response } = await api.recipes.createManyByUrl({ imports: bulkUrls.value });

  if (response?.status === 202) {
    alert.success(i18n.t("recipe.bulk-import-process-has-started"));
    lockBulkImport.value = true;
  }
  else {
    alert.error(i18n.t("recipe.bulk-import-process-has-failed"));
  }

  fetchReports();
}

// =========================================================
// Reports

const reports = ref<ReportSummary[]>([]);

async function fetchReports() {
  const { data } = await api.groupReports.getAll("bulk_import");
  reports.value = data ?? [];
}

async function deleteReport(id: string) {
  console.log(id);
  const { response } = await api.groupReports.deleteOne(id);

  if (response?.status === 200) {
    fetchReports();
  }
  else {
    alert.error(i18n.t("recipe.report-deletion-failed"));
  }
}

fetchReports();

function assignUrls(urls: string[]) {
  if (urls.length === 0) {
    return;
  }

  bulkUrls.value = urls.map(url => ({ url, categories: [], tags: [] }));
}
</script>

<style scoped>
.sp-bulk {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.sp-bulk__row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.sp-bulk__num {
  display: grid;
  place-items: center;
  flex: none;
  width: 28px;
  height: 28px;
  margin-top: 14px;
  border-radius: 50%;
  background: var(--sp-foam);
  color: var(--sp-ink-muted);
  font-size: 0.8125rem;
  font-weight: 800;
}

.sp-bulk__fields {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1 1 auto;
  min-width: 0;
}

.sp-bulk__organizers {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
}

@media (min-width: 760px) {
  .sp-bulk__organizers {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.sp-bulk__remove.v-btn {
  flex: none;
  margin-top: 4px;
  color: var(--sp-ink-muted);
}

.sp-bulk__empty {
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.4rem;
  color: var(--sp-ink-muted);
  transform: rotate(-1deg);
}

.sp-bulk__tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.sp-bulk__quiet.v-btn {
  height: 42px;
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
}

.sp-bulk__clear.v-btn {
  color: var(--sp-ink-muted);
}
</style>
