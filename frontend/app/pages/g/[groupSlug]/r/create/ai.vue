<template>
  <v-form
    ref="domUrlForm"
    @submit.prevent="createRecipe"
  >
    <RecipeCreateForm
      :title="$t('recipe.import-with-ai')"
      :lead="aiEnabled ? $t('recipe.create-ai-lead') : undefined"
    >
      <template
        v-if="aiEnabled && videosEnabled"
        #notes
      >
        <p>{{ $t('recipe.import-with-ai-video-description') }}</p>
      </template>

      <v-alert
        v-if="!aiEnabled"
        type="info"
        variant="tonal"
      >
        {{ $t('recipe.import-with-ai-provider-required') }}
      </v-alert>

      <template v-else>
        <v-text-field
          v-model="recipeUrl"
          :label="$t('new-recipe.recipe-url')"
          :prepend-inner-icon="$globals.icons.link"
          validate-on="blur"
          clearable
          inputmode="url"
          :rules="[validators.urlOptional]"
          :hint="$t('recipe.import-with-ai-url-hint')"
          persistent-hint
          :disabled="state.loading"
        />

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
          :label="$t('recipe.import-with-ai-content')"
          :prepend-inner-icon="$globals.icons.textBox"
          validate-on="blur"
          clearable
          rows="4"
          auto-grow
          max-rows="12"
          :hint="$t('recipe.import-with-ai-content-hint')"
          persistent-hint
          :disabled="state.loading"
        />

        <RecipeImportImages
          v-model="uploadedImages"
          v-model:documents="documentFiles"
          :images-enabled="imagesEnabled"
          :disabled="state.loading"
        />
        <v-alert
          v-if="!imagesEnabled"
          type="info"
          variant="tonal"
        >
          {{ $t('recipe.import-with-ai-image-provider-required') }}
        </v-alert>
      </template>

      <template
        v-if="aiEnabled"
        #options
      >
        <RecipeCreateOption
          v-model="state.isEditJSON"
          :label="$t('recipe.json-editor')"
          :hint="$t('recipe.create-hint-json-editor')"
          :disabled="state.loading"
          @update:model-value="handleIsEditJson"
        />
        <RecipeCreateOption
          v-model="translateRecipe"
          :label="$t('recipe.should-translate-description')"
          :hint="$t('recipe.create-hint-translate')"
          :disabled="state.loading"
        />
        <RecipeCreateOption
          v-model="createNewOrganizers"
          :label="$t('recipe.create-new-organizers')"
          :hint="$t('recipe.create-hint-new-organizers')"
          :disabled="state.loading"
        />
        <RecipeCreateOption
          v-model="stayInEditMode"
          :label="$t('recipe.stay-in-edit-mode')"
          :hint="$t('recipe.create-hint-stay-in-edit-mode')"
          :disabled="state.loading"
        />
        <RecipeCreateOption
          v-model="parseRecipe"
          :label="$t('recipe.parse-recipe-ingredients-after-import')"
          :hint="$t('recipe.create-hint-parse-ingredients')"
          :disabled="state.loading"
        />
      </template>

      <template
        v-if="aiEnabled"
        #actions
      >
        <BaseButton
          :disabled="!hasSource"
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
        <router-link :to="urlImporterTarget">
          {{ $t('recipe.create-link-url') }}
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
            {{ state.errorMessage || $t("recipe.import-with-ai-error-details") }}
          </v-alert>
        </v-expand-transition>
      </template>
    </RecipeCreateForm>
  </v-form>
</template>

<script setup lang="ts">
import RecipeCreateForm from "~/components/Domain/Recipe/RecipeCreateForm.vue";
import RecipeCreateOption from "~/components/Domain/Recipe/RecipeCreateOption.vue";
import { useUserApi } from "~/composables/api";
import { useGroupSelf } from "~/composables/use-groups";
import { useTagStore } from "~/composables/store/use-tag-store";
import { useNewRecipeOptions } from "~/composables/use-new-recipe-options";
import { validators } from "~/composables/use-validators";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  key: route => route.path,
});

const state = reactive({
  error: false,
  errorMessage: "",
  loading: false,
  isEditJSON: false,
});

const i18n = useI18n();
const api = useUserApi();
const auth = useSporkAuth();
const route = useRoute();
const tags = useTagStore();
const { group } = useGroupSelf();

const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const urlImporterTarget = computed(() => `/g/${groupSlug.value}/r/create/url`);
const htmlOrJsonImporterTarget = computed(() => `/g/${groupSlug.value}/r/create/html`);
const aiEnabled = computed(() => !!group.value?.aiProviderSettings?.aiEnabled);
const imagesEnabled = computed(() => !!group.value?.aiProviderSettings?.imageProviderEnabled);
const videosEnabled = computed(() => !!group.value?.aiProviderSettings?.audioProviderEnabled);

const domUrlForm = ref<VForm | null>(null);
const recipeUrl = ref<string | null>(null);
const newRecipeData = ref<string | object | null>(null);
const uploadedImages = ref<(Blob | File)[]>([]);
const documentFiles = ref<File[]>([]);
const createStatus = ref<string | null>(null);

const {
  stayInEditMode,
  parseRecipe,
  translateRecipe,
  createNewOrganizers,
  navigateToRecipe,
} = useNewRecipeOptions({
  enableImportKeywords: false,
  enableImportCategories: false,
  enableTranslateRecipe: true,
  enableCreateNewOrganizers: true,
});

const contentAsString = computed(() => {
  const data = newRecipeData.value;
  if (!data) {
    return null;
  }

  return typeof data === "string" ? data : JSON.stringify(data);
});

const hasSource = computed(() => !!(recipeUrl.value || contentAsString.value || uploadedImages.value.length || documentFiles.value.length));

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

async function createRecipe() {
  if (!hasSource.value) {
    return;
  }

  const isValid = await domUrlForm.value?.validate();
  if (!isValid?.valid) {
    return;
  }

  state.error = false;
  state.errorMessage = "";
  state.loading = true;

  const { data, error } = await api.recipes.createOneWithAI(
    {
      content: contentAsString.value,
      url: recipeUrl.value,
      images: uploadedImages.value,
      documents: documentFiles.value,
      translateLanguage: translateRecipe.value ? i18n.locale.value : null,
      createNewOrganizers: createNewOrganizers.value,
    },
    (message: string) => createStatus.value = message,
  );

  createStatus.value = null;

  if (error || !data) {
    state.error = true;
    state.errorMessage = error?.message || "";
    state.loading = false;
    return;
  }

  if (createNewOrganizers.value) {
    tags.actions.refresh();
  }

  navigateToRecipe(data, groupSlug.value, `/g/${groupSlug.value}/r/create/ai`);
}
</script>
