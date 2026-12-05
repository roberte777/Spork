<template>
  <v-form @submit.prevent="createByZip">
    <RecipeCreateForm
      :title="$t('recipe.import-from-zip')"
      :lead="$t('recipe.import-from-zip-description')"
    >
      <v-file-input
        v-model="newRecipeZip"
        accept=".zip"
        :label="$t('recipe.create-zip-file')"
        clearable
        truncate-length="100"
        :hint="$t('recipe.zip-files-must-have-been-exported-from-spork')"
        persistent-hint
        prepend-icon=""
        :prepend-inner-icon="$globals.icons.zip"
      />

      <template #actions>
        <BaseButton
          :disabled="newRecipeZip === null"
          type="submit"
          :loading="state.loading"
        >
          {{ $t('recipe.import-recipe') }}
        </BaseButton>
      </template>
    </RecipeCreateForm>
  </v-form>
</template>

<script setup lang="ts">
import RecipeCreateForm from "~/components/Domain/Recipe/RecipeCreateForm.vue";
import { useUserApi } from "~/composables/api";
import { useGlobalI18n } from "~/composables/use-global-i18n";
import { alert } from "~/composables/use-toast";

const state = reactive({
  loading: false,
});
const auth = useSporkAuth();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const api = useUserApi();
const router = useRouter();

const newRecipeZip = ref<File | null>(null);
const newRecipeZipFileName = "archive";

async function createByZip() {
  if (!newRecipeZip.value) {
    return;
  }
  const formData = new FormData();
  formData.append(newRecipeZipFileName, newRecipeZip.value);

  try {
    const response = await api.upload.file("/api/recipes/create/zip", formData);
    if (response?.status !== 201) {
      throw new Error("Failed to upload zip");
    }
    router.push(`/g/${groupSlug.value}/r/${response.data}`);
  }
  catch (error) {
    console.error(error);
    const i18n = useGlobalI18n();
    alert.error(i18n.t("events.something-went-wrong"));
  }
  finally {
    state.loading = false;
  }
}
</script>
