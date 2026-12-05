<template>
  <v-form
    ref="domUrlForm"
    @submit.prevent="createFromHtmlOrJson(newRecipeData, importKeywordsAsTags, importCategories, newRecipeUrl)"
  >
    <RecipeCreateForm
      :title="$t('recipe.import-from-html-or-json')"
      :lead="$t('recipe.create-html-lead')"
    >
      <template #notes>
        <p>
          {{ $t("recipe.json-import-format-description-colon") }}
          <a
            href="https://schema.org/Recipe"
            target="_blank"
            rel="noreferrer nofollow"
          >schema.org/Recipe</a>
        </p>
      </template>

      <RecipeJsonEditor
        v-if="state.isEditJSON"
        v-model="newRecipeData"
        height="250px"
        mode="code"
        :main-menu-bar="false"
      />
      <v-textarea
        v-else
        v-model="newRecipeData"
        :label="$t('new-recipe.recipe-html-or-json')"
        :prepend-inner-icon="$globals.icons.codeTags"
        validate-on="blur"
        autofocus
        clearable
        rows="6"
        auto-grow
        max-rows="14"
      />
      <v-text-field
        v-model="newRecipeUrl"
        :label="$t('new-recipe.recipe-url')"
        :prepend-inner-icon="$globals.icons.link"
        validate-on="blur"
        clearable
        inputmode="url"
        :rules="[validators.urlOptional]"
        :hint="$t('new-recipe.copy-and-paste-the-source-url-of-your-data-optional')"
        persistent-hint
      />

      <template #options>
        <RecipeCreateOption
          v-model="state.isEditJSON"
          :label="$t('recipe.json-editor')"
          :hint="$t('recipe.create-hint-json-editor')"
          @update:model-value="handleIsEditJson"
        />
        <RecipeCreateOption
          v-model="importKeywordsAsTags"
          :label="$t('recipe.import-original-keywords-as-tags')"
          :hint="$t('recipe.create-hint-keywords-as-tags')"
        />
        <RecipeCreateOption
          v-model="importCategories"
          :label="$t('recipe.import-original-categories')"
          :hint="$t('recipe.create-hint-original-categories')"
        />
        <RecipeCreateOption
          v-model="stayInEditMode"
          :label="$t('recipe.stay-in-edit-mode')"
          :hint="$t('recipe.create-hint-stay-in-edit-mode')"
        />
        <RecipeCreateOption
          v-model="parseRecipe"
          :label="$t('recipe.parse-recipe-ingredients-after-import')"
          :hint="$t('recipe.create-hint-parse-ingredients')"
        />
      </template>

      <template #actions>
        <BaseButton
          :disabled="!newRecipeData"
          type="submit"
          :loading="state.loading"
        >
          {{ $t('recipe.import-recipe') }}
        </BaseButton>
        <span
          v-if="createStatus"
          class="text-medium-emphasis"
          aria-live="polite"
        >{{ createStatus }}</span>
      </template>

      <template
        v-if="aiEnabled"
        #links
      >
        <router-link :to="aiImporterTarget">
          {{ $t('recipe.create-link-ai') }}
          <v-icon
            :icon="$globals.icons.chevronRight"
            size="18"
          />
        </router-link>
      </template>

      <template #after>
        <v-expand-transition>
          <v-alert
            v-if="state.error"
            type="error"
            variant="tonal"
            :icon="$globals.icons.robot"
            :title="$t('new-recipe.error-title')"
          >
            <p class="mb-2">
              {{ errorDetails || $t("new-recipe.html-or-json-error-details") }}
            </p>
            <div class="d-flex flex-wrap ga-4">
              <a
                href="https://developers.google.com/search/docs/data-types/recipe"
                target="_blank"
                rel="noreferrer nofollow"
              >
                {{ $t("new-recipe.google-ld-json-info") }}
              </a>
              <a
                href="https://github.com/roberte777/Spork/issues"
                target="_blank"
                rel="noreferrer nofollow"
              >
                {{ $t("new-recipe.github-issues") }}
              </a>
              <a
                href="https://schema.org/Recipe"
                target="_blank"
                rel="noreferrer nofollow"
              >
                {{ $t("new-recipe.recipe-markup-specification") }}
              </a>
            </div>
          </v-alert>
        </v-expand-transition>
      </template>
    </RecipeCreateForm>
  </v-form>
</template>

<script setup lang="ts">
import RecipeCreateForm from "~/components/Domain/Recipe/RecipeCreateForm.vue";
import RecipeCreateOption from "~/components/Domain/Recipe/RecipeCreateOption.vue";
import type { AxiosResponse } from "axios";
import { useTagStore } from "~/composables/store/use-tag-store";
import { useUserApi } from "~/composables/api";
import { useGroupSelf } from "~/composables/use-groups";
import { useNewRecipeOptions } from "~/composables/use-new-recipe-options";
import { validators } from "~/composables/use-validators";
import type { VForm } from "~/types/auto-forms";

const state = reactive({
  error: false,
  errorMessage: "",
  loading: false,
  isEditJSON: false,
});
// Messages the paste page cannot explain better than its generic advice: the scraper's bare
// error codes, and the stream client's own fallback when no error message arrived.
const genericErrors = ["BAD_RECIPE_DATA", "NO_RECIPE_DATA", "CONNECTION_ERROR", "Recipe creation failed"];
const errorDetails = computed(() =>
  state.errorMessage && !genericErrors.includes(state.errorMessage) ? state.errorMessage : null,
);
const auth = useSporkAuth();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const domUrlForm = ref<VForm | null>(null);

const { group } = useGroupSelf();
const aiImporterTarget = computed(() => `/g/${groupSlug.value}/r/create/ai`);
const aiEnabled = computed(() => !!group.value?.aiProviderSettings?.aiEnabled);

const api = useUserApi();
const tags = useTagStore();

const {
  importKeywordsAsTags,
  importCategories,
  stayInEditMode,
  parseRecipe,
  navigateToRecipe,
} = useNewRecipeOptions();

function handleResponse(response: AxiosResponse<string> | null, refreshTags = false) {
  if (response?.status !== 201) {
    state.error = true;
    state.loading = false;
    return;
  }
  if (refreshTags) {
    tags.actions.refresh();
  }

  navigateToRecipe(response.data, groupSlug.value, `/g/${groupSlug.value}/r/create/html`);
}

const newRecipeData = ref<string | object | null>(null);
const newRecipeUrl = ref<string | null>(null);

function handleIsEditJson() {
  if (state.isEditJSON) {
    if (newRecipeData.value) {
      try {
        newRecipeData.value = JSON.parse(newRecipeData.value as string);
      }
      catch {
        newRecipeData.value = { data: newRecipeData.value };
      }
    }
    else {
      newRecipeData.value = {};
    }
  }
  else if (newRecipeData.value && Object.keys(newRecipeData.value).length > 0) {
    newRecipeData.value = JSON.stringify(newRecipeData.value);
  }
  else {
    newRecipeData.value = null;
  }
}
handleIsEditJson();

const createStatus = ref<string | null>(null);
async function createFromHtmlOrJson(htmlOrJsonData: string | object | null, importKeywordsAsTags: boolean, importCategories: boolean, url: string | null = null) {
  if (!htmlOrJsonData) {
    return;
  }

  const isValid = await domUrlForm.value?.validate();
  if (!isValid?.valid) {
    return;
  }

  let dataString;
  if (typeof htmlOrJsonData === "string") {
    dataString = htmlOrJsonData;
  }
  else {
    dataString = JSON.stringify(htmlOrJsonData);
  }

  state.error = false;
  state.errorMessage = "";
  state.loading = true;
  const { response, error } = await api.recipes.createOneByHtmlOrJson(
    dataString,
    importKeywordsAsTags,
    importCategories,
    url,
    (message: string) => createStatus.value = message,
  );
  createStatus.value = null;
  state.errorMessage = error?.message || "";
  handleResponse(response, importKeywordsAsTags);
}
</script>
