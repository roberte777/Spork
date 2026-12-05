<template>
  <div class="sp-import-files">
    <div class="sp-import-files__drop">
      <span class="sp-icon-tile sp-icon-tile--lavender sp-import-files__tile">
        <v-icon
          :icon="$globals.icons.fileImage"
          size="22"
        />
      </span>
      <div class="sp-import-files__intro">
        <p class="sp-import-files__hint">
          {{ $t('recipe.import-with-ai-upload-files-hint') }}
        </p>
        <div class="sp-import-files__buttons">
          <AppButtonUpload
            url="none"
            file-name="files"
            :accept="uploadAccept"
            :text="$t('recipe.import-with-ai-upload-files')"
            :text-btn="false"
            :post="false"
            :multiple="true"
            :disabled="disabled"
            @uploaded="handleFilesUploaded"
          >
            <template #default="{ isSelecting, onButtonClick }">
              <v-btn
                variant="outlined"
                class="sp-import-files__quiet"
                :loading="isSelecting"
                :disabled="disabled"
                :prepend-icon="$globals.icons.upload"
                @click="onButtonClick"
              >
                {{ $t('recipe.import-with-ai-upload-files') }}
              </v-btn>
            </template>
          </AppButtonUpload>
          <v-btn
            v-if="imagesEnabled"
            variant="outlined"
            class="sp-import-files__quiet"
            :loading="reading"
            :disabled="disabled"
            :prepend-icon="$globals.icons.contentPaste"
            @click="pasteFromClipboard"
          >
            {{ $t("general.paste") }}
          </v-btn>
        </div>
      </div>
    </div>

    <ul
      v-if="documents.length"
      class="sp-import-files__docs"
    >
      <li
        v-for="(file, index) in documents"
        :key="index"
        class="sp-sticker sp-sticker--foam sp-import-files__doc"
      >
        <v-icon
          :icon="$globals.icons.file"
          size="16"
        />
        <span class="sp-import-files__doc-name">{{ file.name }}</span>
        <v-btn
          icon
          size="small"
          variant="text"
          :disabled="disabled"
          :aria-label="$t('recipe.remove-named', { name: file.name })"
          @click="removeDocument(index)"
        >
          <v-icon size="small">
            {{ $globals.icons.close }}
          </v-icon>
        </v-btn>
      </li>
    </ul>

    <div
      v-if="images.length"
      class="sp-import-files__images"
    >
      <p class="sp-import-files__crop-hint">
        {{ $t("recipe.crop-and-rotate-the-image") }}
      </p>
      <div class="sp-import-files__grid">
        <div
          v-for="(imageUrl, index) in previewUrls"
          :key="index"
          class="sp-import-files__image"
        >
          <ImageCropper
            :img="imageUrl"
            cropper-width="100%"
            :submitted="disabled"
            class="mb-2"
            @save="(croppedImage: Blob) => updateImage(index, croppedImage)"
            @delete="clearImage(index)"
          />

          <v-btn
            v-if="images.length > 1"
            :disabled="disabled || index === 0"
            :variant="index === 0 ? 'tonal' : 'outlined'"
            :color="index === 0 ? 'secondary' : undefined"
            class="sp-import-files__cover"
            @click="() => setCoverImage(index)"
          >
            <v-icon start>
              {{ index === 0 ? $globals.icons.check : $globals.icons.fileImage }}
            </v-icon>

            {{ index === 0 ? $t("recipe.cover-image") : $t("recipe.set-as-cover-image") }}
          </v-btn>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { alert } from "~/composables/use-toast";
import { useClipboardImage, usePasteImage } from "~/composables/use-paste-image";

// keep in sync with the extensions handled by spork/services/recipe/document_text_extraction.py
const DOCUMENT_EXTENSIONS = [".pdf", ".docx", ".odt", ".md", ".txt", ".rtf", ".html"];
const IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".avif", ".heic", ".heif", ".tif", ".tiff"];

const props = withDefaults(defineProps<{
  disabled?: boolean;
  imagesEnabled?: boolean;
}>(), {
  disabled: false,
  imagesEnabled: true,
});

const images = defineModel<(Blob | File)[]>({ default: () => [] });
const documents = defineModel<File[]>("documents", { default: () => [] });

const i18n = useI18n();

const previewUrls = ref<string[]>([]);

const uploadAccept = computed(() => {
  const accept = [...DOCUMENT_EXTENSIONS];
  if (props.imagesEnabled) {
    accept.push("image/*");
  }
  return accept.join(",");
});

function isDocumentFile(file: File): boolean {
  const name = file.name.toLowerCase();
  return DOCUMENT_EXTENSIONS.some(extension => name.endsWith(extension));
}

function isImageFile(file: File): boolean {
  const name = file.name.toLowerCase();
  return file.type.startsWith("image/") || IMAGE_EXTENSIONS.some(extension => name.endsWith(extension));
}

function handleFilesUploaded(files: File[]) {
  const newDocumentFiles: File[] = [];
  const newImageFiles: File[] = [];

  for (const file of files) {
    if (isDocumentFile(file)) {
      newDocumentFiles.push(file);
    }
    else if (isImageFile(file) && props.imagesEnabled) {
      newImageFiles.push(file);
    }
    else if (!isImageFile(file)) {
      const key = file.name.toLowerCase().endsWith(".doc")
        ? "recipe.import-with-ai-unsupported-file"
        : "recipe.import-with-ai-unsupported-file-generic";
      alert.error(i18n.t(key, { name: file.name }));
    }
  }

  if (newDocumentFiles.length) {
    documents.value = [...documents.value, ...newDocumentFiles];
  }
  if (newImageFiles.length) {
    uploadImages(newImageFiles);
  }
}

function removeDocument(index: number) {
  documents.value.splice(index, 1);
}

function uploadImages(files: File[]) {
  images.value = [...images.value, ...files];
  previewUrls.value = [...previewUrls.value, ...files.map(file => URL.createObjectURL(file))];
}

// Several pastes in a row keep adding to the list, like picking more files does
usePasteImage({
  onImage: file => uploadImages([file]),
  enabled: () => !props.disabled && props.imagesEnabled,
});

const { readImage } = useClipboardImage();
const reading = ref(false);

async function pasteFromClipboard() {
  reading.value = true;
  const image = await readImage();
  reading.value = false;

  if (image) {
    uploadImages([image]);
  }
}

function clearImage(index: number) {
  // Revoke _before_ splicing
  URL.revokeObjectURL(previewUrls.value[index]);

  images.value.splice(index, 1);
  previewUrls.value.splice(index, 1);
}

function updateImage(index: number, croppedImage: Blob) {
  images.value[index] = croppedImage;
  previewUrls.value[index] = URL.createObjectURL(croppedImage);
}

function swapItem(array: any[], i: number, j: number) {
  if (i < 0 || j < 0 || i >= array.length || j >= array.length) {
    return;
  }

  const temp = array[i];
  array[i] = array[j];
  array[j] = temp;
}

// Put the intended cover image at the start of the array.
// The backend uses the first image as the cover image.
function setCoverImage(index: number) {
  if (index < 0 || index >= images.value.length || index === 0) {
    return;
  }

  swapItem(images.value, 0, index);
  swapItem(previewUrls.value, 0, index);
}

onBeforeUnmount(() => {
  previewUrls.value.forEach(url => URL.revokeObjectURL(url));
});
</script>

<style scoped>
.sp-import-files {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* Where files go: a dashed panel, like a spot on the counter to put things down */
.sp-import-files__drop {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 14px 16px;
  border-radius: var(--sp-radius-md);
  border: 2px dashed var(--sp-line-strong);
}

.sp-import-files__intro {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.sp-import-files__hint {
  font-size: 0.9375rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}

.sp-import-files__buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.sp-import-files__quiet.v-btn {
  color: var(--sp-ink);
  border-color: var(--sp-line-strong);
}

.sp-import-files__docs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.sp-import-files__doc {
  max-width: 100%;
  padding-right: 2px;
}

.sp-import-files__doc-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-import-files__crop-hint {
  margin-bottom: 8px;
  color: var(--sp-ink-muted);
}

.sp-import-files__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 260px), 1fr));
  gap: 18px;
}

.sp-import-files__image {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

@media (max-width: 599.98px) {
  .sp-import-files__tile {
    display: none;
  }
}
</style>
