<template>
  <div>
    <v-form
      ref="domUrlForm"
      @submit.prevent="debugUrl(recipeUrl)"
    >
      <RecipeCreateForm
        :title="$t('recipe.debug-scraper')"
        :lead="$t('recipe.create-debug-lead')"
      >
        <v-text-field
          v-model="recipeUrl"
          :label="$t('new-recipe.recipe-url')"
          validate-on="blur"
          :prepend-inner-icon="$globals.icons.link"
          autofocus
          clearable
          inputmode="url"
          :rules="[validators.url]"
          :hint="$t('new-recipe.url-form-hint')"
          persistent-hint
        />

        <template
          v-if="group?.aiProviderSettings?.aiEnabled"
          #options
        >
          <RecipeCreateOption
            v-model="state.useOpenAI"
            :label="$t('recipe.use-ai')"
            :hint="$t('recipe.create-hint-use-ai')"
          />
        </template>

        <template #actions>
          <BaseButton
            :disabled="recipeUrl === null"
            type="submit"
            color="secondary"
            :loading="state.loading"
          >
            <template #icon>
              {{ $globals.icons.robot }}
            </template>
            {{ $t('recipe.debug') }}
          </BaseButton>
        </template>

        <template
          v-if="debugData"
          #after
        >
          <section class="d-flex flex-column ga-2">
            <RecipeCreateOption
              v-model="debugTreeView"
              :label="$t('recipe.tree-view')"
            />
            <RecipeJsonEditor
              v-model="debugData"
              height="700px"
              :mode="debugTreeView ? 'tree' : 'text'"
              :main-menu-bar="false"
              :read-only="true"
            />
          </section>
        </template>
      </RecipeCreateForm>
    </v-form>
  </div>
</template>

<script setup lang="ts">
import RecipeCreateForm from "~/components/Domain/Recipe/RecipeCreateForm.vue";
import RecipeCreateOption from "~/components/Domain/Recipe/RecipeCreateOption.vue";
import { useUserApi } from "~/composables/api";
import { useGroupSelf } from "~/composables/use-groups";
import { validators } from "~/composables/use-validators";
import type { RecipeDraft } from "~/lib/api/types/recipe";

const state = reactive({
  loading: false,
  useOpenAI: false,
});

const api = useUserApi();
const route = useRoute();
const router = useRouter();
const { group } = useGroupSelf();

const recipeUrl = computed({
  set(recipe_import_url: string | null) {
    if (recipe_import_url !== null) {
      recipe_import_url = recipe_import_url.trim();
      router.replace({ query: { ...route.query, recipe_import_url } });
    }
  },
  get() {
    return route.query.recipe_import_url as string | null;
  },
});

const debugTreeView = ref(false);

const debugData = ref<RecipeDraft | null>(null);

async function debugUrl(url: string | null) {
  if (url === null) {
    return;
  }

  state.loading = true;

  const { data } = await api.recipes.testCreateOneUrl(url, state.useOpenAI);

  state.loading = false;
  debugData.value = data;
}
</script>
