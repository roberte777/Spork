<template>
  <div>
    <BaseDialog
      v-model="dialogDeleteImage"
      bottom-sheet
      :title="$t('recipe.delete-image')"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-delete
      @delete="deleteImage"
    >
      <v-card-text>
        {{ $t("recipe.delete-image-confirmation") }}
      </v-card-text>
    </BaseDialog>
    <v-menu
      v-model="menu"
      location="bottom start"
      offset="8"
      :close-on-content-click="false"
    >
      <template #activator="{ props: activatorProps }">
        <v-btn
          color="primary"
          variant="tonal"
          v-bind="activatorProps"
        >
          <v-icon start>
            {{ $globals.icons.fileImage }}
          </v-icon>
          {{ $t("general.image") }}
        </v-btn>
      </template>
      <v-card
        width="400"
        max-width="calc(100vw - 24px)"
        class="rp-imgbtn"
      >
        <v-card-title class="rp-imgbtn__title">
          {{ $t("recipe.recipe-image") }}
        </v-card-title>
        <v-card-text class="rp-imgbtn__body">
          <div class="rp-imgbtn__row">
            <AppButtonUpload
              url="none"
              file-name="image"
              :text-btn="false"
              :post="false"
              @uploaded="uploadImage"
            />
            <v-btn
              variant="tonal"
              :loading="reading"
              @click="pasteFromClipboard"
            >
              <v-icon start>
                {{ $globals.icons.contentPaste }}
              </v-icon>
              {{ $t("general.paste") }}
            </v-btn>
          </div>
          <div class="rp-imgbtn__url">
            <v-text-field
              v-model="url"
              :label="$t('general.url')"
              clearable
              hide-details="auto"
              :messages="messages"
            />
            <v-btn
              color="primary"
              variant="flat"
              :loading="loading"
              :disabled="!slug"
              @click="getImageFromURL"
            >
              {{ $t("general.get") }}
            </v-btn>
          </div>
          <hr class="sp-rule-dashed my-4">
          <BaseButton
            delete
            small
            @click="dialogDeleteImage = true"
          />
        </v-card-text>
      </v-card>
    </v-menu>
  </div>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import { useClipboardImage } from "~/composables/use-paste-image";

const UPLOAD_EVENT = "upload";
const CLIPBOARD_EVENT = "clipboard";
const DELETE_EVENT = "delete";
const REFRESH_EVENT = "refresh";

const props = defineProps<{ slug: string }>();

const emit = defineEmits<{
  refresh: [image: string];
  upload: [fileObject: File];
  clipboard: [fileObject: File];
  delete: [];
}>();

const i18n = useI18n();
const api = useUserApi();
const { readImage } = useClipboardImage();

const reading = ref(false);

const url = ref("");
const loading = ref(false);
const menu = ref(false);
const dialogDeleteImage = ref(false);

function uploadImage(fileObject: File) {
  emit(UPLOAD_EVENT, fileObject);
  menu.value = false;
}

async function pasteFromClipboard() {
  reading.value = true;
  const image = await readImage();
  reading.value = false;

  if (image) {
    emit(CLIPBOARD_EVENT, image);
    menu.value = false;
  }
}

async function deleteImage() {
  loading.value = true;
  const { error } = await api.recipes.deleteImage(props.slug);
  loading.value = false;

  if (error) {
    return;
  }

  emit(DELETE_EVENT);
  menu.value = false;
}

async function getImageFromURL() {
  loading.value = true;
  const { data, error } = await api.recipes.updateImagebyURL(props.slug, url.value);
  loading.value = false;

  if (error) {
    return;
  }

  if (data?.image) {
    emit(REFRESH_EVENT, data.image);
  }
  menu.value = false;
}

const messages = computed(() =>
  props.slug ? [] : [i18n.t("recipe.save-recipe-before-use")],
);
</script>

<style scoped>
.rp-imgbtn__title {
  padding-bottom: 4px;
}

.rp-imgbtn__row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.rp-imgbtn__url {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 16px;
}

.rp-imgbtn__url .v-text-field {
  flex: 1;
  min-width: 0;
}

.rp-imgbtn__url .v-btn {
  height: 56px;
}
</style>
