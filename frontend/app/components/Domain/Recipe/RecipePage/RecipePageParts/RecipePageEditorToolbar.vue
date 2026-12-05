<template>
  <div class="rp-photo-edit">
    <div class="rp-photo-edit__thumb">
      <img
        v-if="recipe.image && !thumbFailed"
        :key="thumbUrl"
        :src="thumbUrl"
        :alt="$t('recipe-page.photo-of', { name: recipe.name })"
        @error="thumbFailed = true"
      >
      <BaseDoodle
        v-else
        name="plate"
        :size="64"
        tint="blush"
      />
    </div>
    <div class="rp-photo-edit__controls">
      <div class="rp-photo-edit__buttons">
        <RecipeImageUploadBtn
          :slug="recipe.slug"
          @upload="uploadImage"
          @clipboard="previewPastedImage"
          @refresh="refreshImage"
          @delete="deleteImage"
        />
        <RecipeSettingsMenu
          v-model="recipe.settings"
          :is-owner="recipe.userId == user.id"
          @upload="uploadImage"
        />
      </div>
      <v-select
        v-model="recipe.userId"
        class="rp-photo-edit__owner"
        :items="allUsers"
        :item-props="itemsProps"
        :label="$t('general.owner')"
        :disabled="!canEditOwner"
        hide-details
      >
        <template #prepend-inner>
          <UserAvatar
            :user-id="recipe.userId"
            :tooltip="false"
            size="28"
            class="mr-1"
          />
        </template>
      </v-select>
    </div>
    <BaseDialog
      v-model="pasteDialog"
      :title="$t('recipe.paste-image-title')"
      :icon="$globals.icons.fileImage"
      can-confirm
      @confirm="confirmPastedImage"
      @close="clearPastedImage"
    >
      <v-card-text>
        <p>{{ $t("recipe.paste-image-description") }}</p>
        <v-img
          v-if="pastedImageUrl"
          :src="pastedImageUrl"
          max-height="300"
          class="mt-4"
        />
      </v-card-text>
    </BaseDialog>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { usePageState, usePageUser } from "~/composables/recipe-page/shared-state";
import type { RecipeOut } from "~/lib/api/types/recipe";
import { useUserApi } from "~/composables/api";
import { useStaticRoutes } from "~/composables/api/static-routes";
import RecipeImageUploadBtn from "~/components/Domain/Recipe/RecipeImageUploadBtn.vue";
import RecipeSettingsMenu from "~/components/Domain/Recipe/RecipeSettingsMenu.vue";
import { useUserStore } from "~/composables/store/use-user-store";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import { useHouseholdStore } from "~/composables/store";
import { usePasteImage } from "~/composables/use-paste-image";

const recipe = defineModel<RecipeOut>({ required: true });

const { user } = usePageUser();
const api = useUserApi();
const { imageKey } = usePageState(recipe.value.slug);
const { recipeImage } = useStaticRoutes();

const thumbFailed = ref(false);
const thumbUrl = computed(() => recipeImage(recipe.value.id, recipe.value.image, imageKey.value));
watch(thumbUrl, () => {
  thumbFailed.value = false;
});

const canEditOwner = computed(() => {
  return user.id === recipe.value.userId || user.admin;
});

const { store: allUsers } = useUserStore();
const { store: households } = useHouseholdStore();

function itemsProps(item: any) {
  const owner = allUsers.value.find(u => u.id === item.id);
  return {
    value: item.id,
    title: item.fullName,
    subtitle: owner ? households.value.find(h => h.id === owner.householdId)?.name || "" : "",
  };
}

async function uploadImage(fileObject: File) {
  if (!recipe.value || !recipe.value.slug) {
    return;
  }
  const { data, error } = await api.recipes.updateImage(recipe.value.slug, fileObject);
  if (error) {
    return;
  }

  if (data?.image) {
    recipe.value.image = data.image;
  }
  imageKey.value++;
}

// The toolbar only exists while editing, so pasting an image only works in edit mode.
const pasteDialog = ref(false);
const pastedImage = ref<File | null>(null);
const pastedImageUrl = ref("");

function clearPastedImage() {
  URL.revokeObjectURL(pastedImageUrl.value);
  pastedImage.value = null;
  pastedImageUrl.value = "";
}

// The dialog closes on confirm, so without this a second paste could race the first upload
const uploadingPastedImage = ref(false);

function previewPastedImage(file: File) {
  if (uploadingPastedImage.value) {
    return;
  }

  clearPastedImage();
  pastedImage.value = file;
  pastedImageUrl.value = URL.createObjectURL(file);
  pasteDialog.value = true;
}

usePasteImage({
  onImage: previewPastedImage,
  enabled: () => !uploadingPastedImage.value,
});

async function confirmPastedImage() {
  if (!pastedImage.value) {
    return;
  }

  uploadingPastedImage.value = true;
  try {
    await uploadImage(pastedImage.value);
  }
  finally {
    uploadingPastedImage.value = false;
  }
}

onBeforeUnmount(clearPastedImage);

function refreshImage(image: string) {
  if (image) {
    recipe.value.image = image;
  }
  imageKey.value++;
}

async function deleteImage() {
  // The image is already deleted on the backend, just need to update the UI
  recipe.value.image = "";
  imageKey.value++;
}
</script>

<style scoped>
.rp-photo-edit {
  display: flex;
  align-items: center;
  gap: 20px;
}

.rp-photo-edit__thumb {
  display: grid;
  place-items: center;
  flex: none;
  width: 128px;
  height: 128px;
  overflow: hidden;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-foam);
  box-shadow: var(--sp-shadow-sm);
  transform: rotate(-2deg);
}

.rp-photo-edit__thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.rp-photo-edit__controls {
  display: flex;
  flex-direction: column;
  gap: 14px;
  flex: 1;
  min-width: 0;
}

.rp-photo-edit__buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.rp-photo-edit__owner {
  max-width: 360px;
}

@media (max-width: 599.98px) {
  .rp-photo-edit {
    flex-direction: column;
    align-items: stretch;
  }

  .rp-photo-edit__thumb {
    width: 100%;
    height: 180px;
    transform: none;
  }

  .rp-photo-edit__owner {
    max-width: none;
  }
}
</style>
