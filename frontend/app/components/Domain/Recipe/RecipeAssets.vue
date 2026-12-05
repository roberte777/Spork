<template>
  <div
    v-if="model.length > 0 || edit"
    class="rp-assets"
    :class="{ 'sp-paper': !edit, 'rp-assets--edit': edit }"
  >
    <header class="rp-assets__head">
      <h2 class="rp-assets__title">
        {{ $t("asset.assets") }}
      </h2>
      <v-btn
        v-if="edit"
        color="secondary"
        variant="tonal"
        size="small"
        :prepend-icon="$globals.icons.create"
        @click="state.newAssetDialog = true"
      >
        {{ $t("asset.new-asset") }}
      </v-btn>
    </header>
    <ul
      v-if="model.length > 0"
      class="rp-assets__list"
    >
      <li
        v-for="(item, i) in model"
        :key="i"
        class="rp-asset"
      >
        <component
          :is="!edit && !isImage(item.fileName) ? 'a' : 'button'"
          class="rp-asset__main"
          :type="!edit && !isImage(item.fileName) ? undefined : 'button'"
          :href="!edit && !isImage(item.fileName) ? assetURL(item.fileName ?? '') : undefined"
          :target="!edit && !isImage(item.fileName) ? '_blank' : undefined"
          :disabled="edit && !isImage(item.fileName) ? true : undefined"
          @click="handleRowClick($event, item)"
        >
          <span
            v-if="isImage(item.fileName)"
            class="rp-asset__thumb"
          >
            <img
              :src="assetURL(item.fileName ?? '')"
              :alt="item.name"
              loading="lazy"
            >
          </span>
          <span
            v-else
            class="sp-icon-tile sp-icon-tile--lavender rp-asset__tile"
          >
            <v-icon
              :icon="getIconDefinition(item.icon).icon"
              size="20"
            />
          </span>
          <span class="rp-asset__name">{{ item.name }}</span>
        </component>
        <v-menu
          v-if="edit"
          location="bottom end"
        >
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              icon
              variant="text"
              :aria-label="$t('general.menu')"
            >
              <v-icon :icon="$globals.icons.dotsVertical" />
            </v-btn>
          </template>
          <v-list
            density="compact"
            min-width="220"
          >
            <v-list-item
              :href="!isImage(item.fileName) ? assetURL(item.fileName ?? '') : undefined"
              :target="!isImage(item.fileName) ? '_blank' : undefined"
              :prepend-icon="$globals.icons.eye"
              :title="$t('general.view')"
              @click="handleViewClick($event, item)"
            />
            <v-list-item
              :href="assetURL(item.fileName ?? '')"
              :prepend-icon="$globals.icons.download"
              :title="$t('general.download')"
              download
              @click.stop
            />
            <v-list-item
              :prepend-icon="$globals.icons.contentCopy"
              :title="$t('general.copy')"
              @click="copyText(assetEmbed(item.fileName ?? ''))"
            />
            <v-list-item
              :prepend-icon="$globals.icons.delete"
              :title="$t('general.delete')"
              @click="model.splice(i, 1)"
            />
          </v-list>
        </v-menu>
        <v-btn
          v-else
          icon
          variant="text"
          :href="assetURL(item.fileName ?? '')"
          download
          :aria-label="$t('recipe-page.download-asset', { name: item.name })"
          @click.stop
        >
          <v-icon :icon="$globals.icons.download" />
        </v-btn>
      </li>
    </ul>
    <RecipeImageLightbox
      v-if="lightbox.open"
      v-model="lightbox.open"
      v-model:index="lightbox.index"
      :items="lightboxItems"
    />
    <div>
      <BaseDialog
        v-model="state.newAssetDialog"
        :title="$t('asset.new-asset')"
        :icon="getIconDefinition(state.newAsset.icon).icon"
        can-submit
        @submit="addAsset"
      >
        <v-card-text class="pt-4">
          <v-text-field
            v-model="state.newAsset.name"
            :label="$t('general.name')"
          />
          <div class="d-flex justify-space-between">
            <v-select
              v-model="state.newAsset.icon"
              density="compact"
              :prepend-icon="getIconDefinition(state.newAsset.icon).icon"
              :items="iconOptions"
              item-title="title"
              item-value="name"
              class="mr-2"
            >
              <template #item="{ props: itemProps, item }">
                <v-list-item v-bind="itemProps">
                  <template #prepend>
                    <v-avatar>
                      <v-icon>
                        {{ item.icon }}
                      </v-icon>
                    </v-avatar>
                  </template>
                </v-list-item>
              </template>
            </v-select>
            <AppButtonUpload
              :post="false"
              file-name="file"
              :text-btn="false"
              @uploaded="setFileObject"
            />
          </div>
        </v-card-text>
      </BaseDialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useStaticRoutes, useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import type { RecipeAsset } from "~/lib/api/types/recipe";
import { useCopy } from "~/composables/use-copy";
import { isImage, useRecipeLightboxItems, findLightboxStartIndex } from "~/composables/recipe-page/use-recipe-lightbox-items";

const props = defineProps({
  slug: {
    type: String,
    required: true,
  },
  recipeId: {
    type: String,
    required: true,
  },
  edit: {
    type: Boolean,
    default: true,
  },
  // Optional so the lightbox can open a gallery that includes the recipe's hero image
  // ahead of the asset list; omit when the caller has no hero to show (or doesn't care).
  heroImageUrl: {
    type: String,
    default: undefined,
  },
  heroImageAlt: {
    type: String,
    default: undefined,
  },
});

const model = defineModel<RecipeAsset[]>({ required: true });

const api = useUserApi();

const state = reactive({
  newAssetDialog: false,
  fileObject: {} as File,
  newAsset: {
    name: "",
    icon: "mdi-file",
  },
});

const i18n = useI18n();
const { $globals } = useNuxtApp();
const { copyText } = useCopy();

const iconOptions = [
  {
    name: "mdi-file",
    title: i18n.t("asset.file"),
    icon: $globals.icons.file,
  },
  {
    name: "mdi-file-pdf-box",
    title: i18n.t("asset.pdf"),
    icon: $globals.icons.filePDF,
  },
  {
    name: "mdi-file-image",
    title: i18n.t("asset.image"),
    icon: $globals.icons.fileImage,
  },
  {
    name: "mdi-code-json",
    title: i18n.t("asset.code"),
    icon: $globals.icons.codeJson,
  },
  {
    name: "mdi-silverware-fork-knife",
    title: i18n.t("asset.recipe"),
    icon: $globals.icons.primary,
  },
];

const serverBase = useRequestURL().origin;

function getIconDefinition(icon: string) {
  return iconOptions.find(item => item.name === icon) || iconOptions[0];
}

const { buildItems } = useRecipeLightboxItems();
const lightboxItems = computed(() => buildItems(props.recipeId, {
  heroUrl: props.heroImageUrl,
  heroAlt: props.heroImageAlt,
  assets: model.value,
}));

const lightbox = reactive({
  open: false,
  index: 0,
});

function openLightbox(item: RecipeAsset) {
  lightbox.index = findLightboxStartIndex(lightboxItems.value, assetURL(item.fileName ?? ""));
  lightbox.open = true;
}

function handleViewClick(event: Event, item: RecipeAsset) {
  if (!isImage(item.fileName)) {
    return;
  }

  event.preventDefault();
  openLightbox(item);
}

// The row itself only opens the lightbox outside edit mode; the menu's view action
// (which exists only while editing) goes straight to handleViewClick.
function handleRowClick(event: Event, item: RecipeAsset) {
  if (props.edit) {
    return;
  }

  handleViewClick(event, item);
}

const { recipeAssetPath } = useStaticRoutes();
function assetURL(assetName: string) {
  return recipeAssetPath(props.recipeId, assetName);
}

function assetEmbed(name: string) {
  return `<img src="${serverBase}${assetURL(name)}" height="100%" width="100%" />`;
}

function setFileObject(fileObject: File) {
  state.fileObject = fileObject;
  // If the user didn't provide a name, default to the file base name
  if (!state.newAsset.name?.trim()) {
    state.newAsset.name = fileObject.name.substring(0, fileObject.name.lastIndexOf("."));
  }
}

function validFields() {
  // Only require a file; name will fall back to the file name if empty
  return Boolean(state.fileObject?.name);
}

async function addAsset() {
  if (!validFields()) {
    alert.error(i18n.t("asset.error-submitting-form") as string);
    return;
  }

  const nameToUse = state.newAsset.name?.trim() || state.fileObject.name;

  const { data } = await api.recipes.createAsset(props.slug, {
    name: nameToUse,
    icon: state.newAsset.icon,
    file: state.fileObject,
    extension: state.fileObject.name.split(".").pop() || "",
  });
  if (data) {
    model.value = [...model.value, data];
  }
  state.newAsset = { name: "", icon: "mdi-file" };
  state.fileObject = {} as File;
}
</script>

<style scoped>
.rp-assets:not(.rp-assets--edit) {
  padding: 18px 16px 12px 22px;
}

.rp-assets--edit {
  padding: 14px 14px 10px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  border: 1px solid var(--sp-line);
}

.rp-assets__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 6px;
}

.rp-assets__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 650;
  font-size: 1.45rem;
  line-height: 1.15;
}

.rp-assets__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.rp-asset {
  display: flex;
  align-items: center;
  gap: 4px;
  border-bottom: 1px dashed var(--sp-line);
}

.rp-asset:last-child {
  border-bottom: 0;
}

.rp-asset__main {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
  min-width: 0;
  min-height: 56px;
  padding: 8px 6px 8px 0;
  border: 0;
  background: none;
  color: var(--sp-ink);
  font: inherit;
  text-align: start;
  text-decoration: none;
  cursor: pointer;
}

.rp-asset__main:disabled {
  cursor: default;
}

.rp-asset__thumb {
  flex: none;
  width: 44px;
  height: 44px;
  overflow: hidden;
  border-radius: 12px;
  box-shadow: var(--sp-shadow-xs);
  transform: rotate(-3deg);
}

.rp-asset__thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.rp-asset__name {
  min-width: 0;
  overflow-wrap: anywhere;
  font-weight: 700;
}

@media (hover: hover) {
  .rp-asset__main:not(:disabled):hover .rp-asset__name {
    color: var(--sp-primary);
  }
}
</style>
