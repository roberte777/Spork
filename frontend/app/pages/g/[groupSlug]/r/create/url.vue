<template>
  <v-form
    ref="domUrlForm"
    @submit.prevent="createByUrl(recipeUrl, importKeywordsAsTags, importCategories)"
  >
    <RecipeCreateForm
      :title="$t('recipe.import-with-url')"
      :lead="$t('recipe.create-url-lead')"
    >
      <template
        v-if="group?.aiProviderSettings?.audioProviderEnabled"
        #notes
      >
        <p>{{ $t('recipe.scrape-recipe-description-transcription') }}</p>
      </template>

      <v-text-field
        v-model="recipeUrl"
        :label="$t('new-recipe.recipe-url')"
        :prepend-inner-icon="$globals.icons.link"
        validate-on="blur"
        autofocus
        clearable
        inputmode="url"
        :rules="[validators.url]"
        :hint="$t('new-recipe.url-form-hint')"
        persistent-hint
      />

      <template #options>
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
          :disabled="recipeUrl === null"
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

      <template #links>
        <router-link :to="bulkImporterTarget">
          {{ $t('recipe.create-link-bulk') }}
          <v-icon
            :icon="$globals.icons.chevronRight"
            size="18"
          />
        </router-link>
        <router-link :to="htmlOrJsonImporterTarget">
          {{ $t('recipe.create-link-html') }}
          <v-icon
            :icon="$globals.icons.chevronRight"
            size="18"
          />
        </router-link>
        <router-link
          v-if="aiEnabled"
          :to="aiImporterTarget"
        >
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
              {{ $t("recipe.scrape-recipe-website-being-blocked") }}
              <router-link :to="htmlOrJsonImporterTarget">
                {{ $t("recipe.scrape-recipe-try-importing-raw-html-instead") }}
              </router-link>
            </p>
            <p
              v-if="aiEnabled"
              class="mb-2"
            >
              {{ $t("recipe.scrape-recipe-have-ai-read-the-page") }}
              <router-link :to="aiImporterTarget">
                {{ $t("recipe.import-with-ai") }}
              </router-link>.
            </p>
            <p class="mb-2">
              {{ $t("new-recipe.error-details") }}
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
import { useUserApi } from "~/composables/api";
import { useGroupSelf } from "~/composables/use-groups";
import { useTagStore } from "~/composables/store/use-tag-store";
import { useNewRecipeOptions } from "~/composables/use-new-recipe-options";
import { findHttpUrl } from "~/composables/use-utils";
import { validators } from "~/composables/use-validators";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  key: route => route.path,
});
const state = reactive({
  error: false,
  loading: false,
});

const auth = useSporkAuth();
const api = useUserApi();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const { group } = useGroupSelf();

const router = useRouter();
const tags = useTagStore();

const {
  importKeywordsAsTags,
  importCategories,
  stayInEditMode,
  parseRecipe,
  navigateToRecipe,
} = useNewRecipeOptions();

const bulkImporterTarget = computed(() => `/g/${groupSlug.value}/r/create/bulk`);
const htmlOrJsonImporterTarget = computed(() => `/g/${groupSlug.value}/r/create/html`);
const aiImporterTarget = computed(() => `/g/${groupSlug.value}/r/create/ai`);
const aiEnabled = computed(() => !!group.value?.aiProviderSettings?.aiEnabled);

function handleResponse(response: AxiosResponse<string> | null, refreshTags = false) {
  if (response?.status !== 201) {
    state.error = true;
    state.loading = false;
    return;
  }
  if (refreshTags) {
    tags.actions.refresh();
  }

  navigateToRecipe(response.data, groupSlug.value, `/g/${groupSlug.value}/r/create/url`);
}

const recipeUrl = computed({
  set(recipe_import_url: string | null) {
    if (recipe_import_url !== null) {
      recipe_import_url = recipe_import_url.trim();
      router.replace({ query: { ...route.query, recipe_import_url } });
    }
  },
  get() {
    // Prefer the 'url' share field (recipe_import_url, populated by Chrome when
    // sharing a page URL). Fall back to the 'text' share field (recipe_import_text)
    // for apps that share URLs as plain text. The text can also hold a title,
    // so use the first http/https URL in it.
    const urlFromField = route.query.recipe_import_url as string | null;
    if (urlFromField) {
      return urlFromField;
    }
    const textFromField = route.query.recipe_import_text as string | null;
    if (textFromField) {
      return findHttpUrl(textFromField);
    }
    return null;
  },
});

onMounted(() => {
  if (recipeUrl.value) {
    // Apply legacy query params for older automations such as the Bookmarklet.
    // These are no longer used by the app itself but are easy to keep supporting.
    const importKeywordsAsTagsParam = route.query.use_keywords;
    if (importKeywordsAsTagsParam === "1") {
      importKeywordsAsTags.value = true;
    }
    else if (importKeywordsAsTagsParam === "0") {
      importKeywordsAsTags.value = false;
    }

    const stayInEditModeParam = route.query.edit;
    if (stayInEditModeParam === "1") {
      stayInEditMode.value = true;
    }
    else if (stayInEditModeParam === "0") {
      stayInEditMode.value = false;
    }

    // The URL is pre-filled via the recipeUrl computed property.
    // Do not auto-submit: the user should review the import options and
    // confirm by clicking the submit button.
  }
});

const domUrlForm = ref<VForm | null>(null);

// Remove import URL from query params when leaving the page
const isLeaving = ref(false);
onBeforeRouteLeave((to) => {
  if (isLeaving.value) {
    return;
  }
  isLeaving.value = true;
  router.replace({ query: undefined }).then(() => router.push(to));
});

const createStatus = ref<string | null>(null);
async function createByUrl(url: string | null, importKeywordsAsTags: boolean, importCategories: boolean) {
  if (url === null) {
    return;
  }

  if (!domUrlForm.value?.validate() || url === "") {
    console.log("Invalid URL", url);
    return;
  }
  state.loading = true;
  const { response } = await api.recipes.createOneByUrl(
    url,
    importKeywordsAsTags,
    importCategories,
    (message: string) => createStatus.value = message,
  );
  createStatus.value = null;
  handleResponse(response, importKeywordsAsTags);
}
</script>
