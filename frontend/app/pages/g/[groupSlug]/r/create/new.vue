<template>
  <v-form
    ref="domCreateByName"
    @submit.prevent="createByName(newRecipeName)"
  >
    <RecipeCreateForm
      :title="$t('recipe.create-recipe')"
      :lead="$t('recipe.create-new-lead')"
    >
      <v-text-field
        v-model="newRecipeName"
        :label="$t('recipe.recipe-name')"
        :prepend-inner-icon="$globals.icons.primary"
        validate-on="blur"
        autofocus
        clearable
        :rules="[validators.required]"
        :hint="$t('recipe.new-recipe-names-must-be-unique')"
        persistent-hint
      />

      <template #actions>
        <BaseButton
          :disabled="newRecipeName.trim() === ''"
          type="submit"
          :loading="state.loading"
        />
      </template>
    </RecipeCreateForm>
  </v-form>
</template>

<script setup lang="ts">
import RecipeCreateForm from "~/components/Domain/Recipe/RecipeCreateForm.vue";
import type { AxiosResponse } from "axios";
import { useUserApi } from "~/composables/api";
import { validators } from "~/composables/use-validators";
import type { VForm } from "~/types/auto-forms";

const state = reactive({
  error: false,
  loading: false,
});
const auth = useSporkAuth();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const api = useUserApi();
const router = useRouter();

function handleResponse(response: AxiosResponse<string> | null, edit = false) {
  if (response?.status !== 201) {
    state.error = true;
    state.loading = false;
    return;
  }
  router.push(`/g/${groupSlug.value}/r/${response.data}?edit=${edit.toString()}`);
}

const newRecipeName = ref("");
const domCreateByName = ref<VForm | null>(null);

async function createByName(name: string) {
  if (!domCreateByName.value?.validate() || name === "") {
    return;
  }
  const { response } = await api.recipes.createOne({ name });
  handleResponse(response as any, true);
}
</script>
