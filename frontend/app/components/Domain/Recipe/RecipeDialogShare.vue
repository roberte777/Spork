<template>
  <div>
    <BaseDialog
      v-model="dialog"
      bottom-sheet
      :title="$t('recipe-share.share-recipe')"
      :icon="$globals.icons.link"
    >
      <v-card-text
        v-if="qrCodeToken"
        class="d-flex flex-column align-center"
      >
        <img class="qr-code" :src="qrCodeDataUrl" :alt="$t('recipe-share.scan-qr-code')">
        <p class="text-center text-medium-emphasis mt-3">
          {{ $t("recipe-share.scan-qr-code") }}
        </p>
        <div class="d-flex mt-4" style="gap: 8px;">
          <v-btn
            variant="text"
            :prepend-icon="$globals.icons.back"
            @click="qrCodeToken = null"
          >
            {{ $t("general.back") }}
          </v-btn>
          <v-btn
            variant="text"
            color="secondary"
            :prepend-icon="$globals.icons.download"
            @click="downloadQrCode"
          >
            {{ $t("general.download") }}
          </v-btn>
        </div>
      </v-card-text>
      <template v-else>
        <v-card-text class="rp-share">
          <p class="rp-share__intro">
            {{ $t("recipe-page.share-intro") }}
          </p>
          <div class="rp-share__new">
            <v-menu
              v-model="datePickerMenu"
              :close-on-content-click="false"
              transition="scale-transition"
              max-width="290px"
              min-width="auto"
            >
              <template #activator="{ props: activatorProps }">
                <v-text-field
                  :model-value="$d(expirationDate)"
                  :label="$t('recipe-share.expiration-date')"
                  :hint="$t('recipe-share.default-30-days')"
                  persistent-hint
                  :prepend-inner-icon="$globals.icons.calendar"
                  v-bind="activatorProps"
                  readonly
                  class="rp-share__date"
                />
              </template>
              <v-date-picker
                v-model="expirationDate"
                hide-header
                :first-day-of-week="firstDayOfWeek"
                :local="$i18n.locale"
                @update:model-value="datePickerMenu = false"
              />
            </v-menu>
            <v-btn
              color="primary"
              variant="flat"
              class="rp-share__create"
              :prepend-icon="$globals.icons.link"
              @click="createNewToken"
            >
              {{ $t("recipe-page.create-link") }}
            </v-btn>
          </div>

          <h3
            v-if="tokens.length"
            class="rp-share__heading"
          >
            {{ $t("recipe-page.active-links") }}
          </h3>
          <ul
            v-if="tokens.length"
            class="rp-share__list"
          >
            <li
              v-for="token in tokens"
              :key="token.id"
              class="rp-share__token"
            >
              <button
                type="button"
                class="rp-share__main"
                @click="shareRecipe(token.id)"
              >
                <span class="sp-icon-tile sp-icon-tile--lavender rp-share__tile">
                  <v-icon
                    :icon="$globals.icons.shareVariant"
                    size="18"
                  />
                </span>
                <span class="rp-share__text">
                  <span class="rp-share__label">{{ $t("general.share") }}</span>
                  <span class="rp-share__expires">{{ $t("recipe-share.expires-at") + ' ' + $d(new Date(token.expiresAt!)) }}</span>
                </span>
              </button>
              <v-btn
                icon
                variant="text"
                :aria-label="$t('general.copy')"
                @click.stop="copyTokenLink(token.id)"
              >
                <v-icon :icon="$globals.icons.contentCopy" />
              </v-btn>
              <v-btn
                icon
                variant="text"
                :aria-label="$t('recipe-share.show-qr-code')"
                @click.stop="qrCodeToken = token.id"
              >
                <v-icon :icon="$globals.icons.qrCode" />
              </v-btn>
              <v-btn
                icon
                variant="text"
                class="rp-share__delete"
                :aria-label="$t('general.delete')"
                @click.stop="deleteToken(token.id)"
              >
                <v-icon :icon="$globals.icons.delete" />
              </v-btn>
            </li>
          </ul>
        </v-card-text>
      </template>
    </BaseDialog>
  </div>
</template>

<script setup lang="ts">
import { useClipboard, useShare, whenever } from "@vueuse/core";
import { renderSVG } from "uqr";
import type { RecipeShareTokenOut } from "~/lib/api/types/recipe";
import { useUserApi } from "~/composables/api";
import { useHouseholdSelf } from "~/composables/use-households";
import { alert } from "~/composables/use-toast";

interface Props {
  recipeId: string;
  name: string;
}
const props = defineProps<Props>();

const dialog = defineModel<boolean>({ default: false });

const datePickerMenu = ref(false);
const expirationDate = ref(new Date(Date.now() - new Date().getTimezoneOffset() * 60000));
const tokens = ref<RecipeShareTokenOut[]>([]);
const qrCodeToken = ref<string | null>(null);

whenever(
  () => dialog.value,
  () => {
    // Set expiration date to today + 30 Days
    const today = new Date();
    expirationDate.value = new Date(today.getTime() + 30 * 24 * 60 * 60 * 1000);
    qrCodeToken.value = null;
    refreshTokens();
  },
);

const i18n = useI18n();
const auth = useSporkAuth();
const { household } = useHouseholdSelf();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const firstDayOfWeek = computed(() => {
  return household.value?.preferences?.firstDayOfWeek || 0;
});

// ============================================================
// Token Actions

const userApi = useUserApi();

async function createNewToken() {
  // Convert expiration date to timestamp
  const { data } = await userApi.recipes.share.createOne({
    recipeId: props.recipeId,
    expiresAt: expirationDate.value.toISOString(),
  });

  if (data) {
    tokens.value.push(data);
  }
}

async function deleteToken(id: string) {
  await userApi.recipes.share.deleteOne(id);
  tokens.value = tokens.value.filter(token => token.id !== id);
}

async function refreshTokens() {
  const { data } = await userApi.recipes.share.getAll(1, -1, { recipe_id: props.recipeId });

  if (data) {
    // @ts-expect-error - TODO: This routes doesn't have pagination, but the type are mismatched.
    tokens.value = data ?? [];
  }
}

const { share, isSupported: shareIsSupported } = useShare();
const { copy, copied, isSupported } = useClipboard({ legacy: true });

function getTokenLink(token: string) {
  return `${window.location.origin}/g/${groupSlug.value}/shared/r/${token}`;
}

async function copyTokenLink(token: string) {
  if (isSupported.value) {
    await copy(getTokenLink(token));
    if (copied.value) {
      alert.success(i18n.t("recipe-share.recipe-link-copied-message") as string);
    }
    else {
      alert.error(i18n.t("general.clipboard-copy-failure") as string);
    }
  }
  else {
    alert.error(i18n.t("general.clipboard-not-supported") as string);
  }
}

async function shareRecipe(token: string) {
  if (shareIsSupported.value) {
    share({
      title: props.name,
      url: getTokenLink(token),
    });
  }
  else {
    await copyTokenLink(token);
  }
}

// ============================================================
// QR Code

const qrCodeDataUrl = computed(() => qrCodeToken.value
  ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(renderSVG(getTokenLink(qrCodeToken.value)))}`
  : "");

async function downloadQrCode() {
  // Rasterize the SVG so the download opens in any photo viewer
  const image = new Image();
  image.src = qrCodeDataUrl.value;
  await image.decode();

  const size = 1024;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  if (!context) {
    return;
  }
  context.imageSmoothingEnabled = false;
  context.drawImage(image, 0, 0, size, size);

  const a = document.createElement("a");
  a.download = `${props.name}.png`;
  a.href = canvas.toDataURL("image/png");
  a.click();
}
</script>

<style scoped>
.rp-share__intro {
  margin-bottom: 16px;
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
}

.rp-share__new {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 12px;
}

.rp-share__date {
  flex: 1 1 200px;
}

.rp-share__create.v-btn {
  height: 56px;
  padding-inline: 20px;
}

.rp-share__heading {
  margin: 22px 0 6px;
  font-size: 1.05rem;
}

.rp-share__list {
  margin: 0;
  padding: 4px 6px;
  list-style: none;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.rp-share__token {
  display: flex;
  align-items: center;
  gap: 2px;
  border-bottom: 1px dashed var(--sp-line-strong);
}

.rp-share__token:last-child {
  border-bottom: 0;
}

.rp-share__main {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
  min-height: 56px;
  padding: 6px;
  border: 0;
  background: none;
  color: var(--sp-ink);
  font: inherit;
  text-align: start;
  cursor: pointer;
}

.rp-share__tile.sp-icon-tile {
  width: 36px;
  height: 36px;
  border-radius: 12px;
}

.rp-share__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.rp-share__label {
  font-weight: 800;
}

.rp-share__expires {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

@media (hover: hover) {
  .rp-share__delete.v-btn:hover {
    color: var(--sp-error);
  }
}

.qr-code {
  display: block;
  width: 100%;
  max-width: 320px;
  height: auto;
}
</style>
