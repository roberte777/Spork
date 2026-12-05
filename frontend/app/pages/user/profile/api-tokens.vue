<template>
  <v-container class="sp-tokens">
    <BaseDialog
      v-model="deleteDialog"
      bottom-sheet
      color="error"
      :title="$t('settings.token.delete-token')"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="confirmDelete"
    >
      <v-card-text>
        <p>{{ $t('settings.token.delete-token-warning') }}</p>
        <p
          v-if="deleteTarget"
          class="sp-tokens__target"
        >
          <v-icon
            size="18"
            :icon="$globals.icons.api"
          />
          {{ deleteTarget.name }}
        </p>
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('settings.token.eyebrow')"
      :title="$t('settings.token.api-tokens')"
      image="/svgs/manage-api-tokens.svg"
      tint="lavender"
    >
      {{ $t('profile.api-tokens-description') }}
    </SettingsPageHeader>

    <!-- Create -->
    <SettingsSection
      class="mt-2"
      :icon="$globals.icons.api"
      tint="lavender"
      :title="$t('settings.token.create-an-api-token')"
      :description="$t('settings.token.create-description')"
    >
      <v-form
        ref="domNewTokenForm"
        class="sp-tokens__create"
        @submit.prevent="!createdToken && name ? createToken(name) : undefined"
      >
        <v-text-field
          v-model="name"
          class="sp-tokens__name"
          :label="$t('settings.token.token-name')"
          :hint="$t('settings.token.token-name-hint')"
          persistent-hint
          :disabled="!!createdToken"
        />
        <v-btn
          v-if="!createdToken"
          key="generate-button"
          color="primary"
          variant="flat"
          size="large"
          class="sp-tokens__generate"
          :prepend-icon="$globals.icons.createAlt"
          :disabled="name == ''"
          :loading="loading"
          type="submit"
        >
          {{ $t('settings.token.generate') }}
        </v-btn>
      </v-form>

      <v-expand-transition>
        <aside
          v-if="createdToken"
          class="sp-tokens__note"
          role="status"
        >
          <p class="sp-tokens__note-heading">
            {{ $t('settings.token.copy-it-now') }}
          </p>
          <p class="sp-tokens__note-text">
            {{ $t("settings.token.copy-this-token-for-use-with-an-external-application-this-token-will-not-be-viewable-again") }}
          </p>
          <code class="sp-tokens__value">{{ createdToken }}</code>
          <div class="sp-tokens__note-actions">
            <AppButtonCopy
              :icon="false"
              color="primary"
              :copy-text="createdToken"
            />
            <v-btn
              variant="text"
              @click="resetCreate()"
            >
              {{ $t('general.done') }}
            </v-btn>
          </div>
        </aside>
      </v-expand-transition>
    </SettingsSection>

    <!-- Active tokens -->
    <SettingsSection
      :icon="$globals.icons.lock"
      tint="matcha"
      :title="$t('settings.token.active-tokens')"
      :description="$t('settings.token.you-have-token-count', user.tokens!.length)"
    >
      <ul
        v-if="user.tokens && user.tokens.length > 0"
        class="sp-tokens__list"
      >
        <li
          v-for="(token, index) in user.tokens"
          :key="token.id"
          class="sp-tokens__row sp-stagger-item"
          :style="{ '--i': index }"
        >
          <span class="sp-icon-tile sp-icon-tile--lavender">
            <v-icon
              :icon="$globals.icons.api"
              size="20"
            />
          </span>
          <div class="sp-tokens__row-text">
            <p class="sp-tokens__row-name">
              {{ token.name }}
            </p>
            <p class="sp-tokens__row-date">
              {{ $t('general.created-on-date', [$d(new Date(token.createdAt!))]) }}
            </p>
          </div>
          <v-btn
            variant="outlined"
            color="error"
            class="sp-tokens__delete"
            :prepend-icon="$globals.icons.delete"
            :aria-label="$t('general.delete-with-name', { name: token.name })"
            @click="openDelete(token)"
          >
            {{ $t('general.delete') }}
          </v-btn>
        </li>
      </ul>
      <BaseEmptyState
        v-else
        compact
        doodle="sparkle"
        tint="lavender"
        :message="$t('settings.token.no-tokens-yet')"
      />
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import { useUserApi } from "~/composables/api";
import type { VForm } from "~/types/auto-forms";
import type { LongLiveTokenOut } from "~/lib/api/types/user";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

definePageMeta({
  middleware: ["auth", "advanced-only"],
});

const i18n = useI18n();
const auth = useSporkAuth();

useSeoMeta({
  title: i18n.t("settings.token.api-tokens"),
});

const user = computed(() => {
  return auth.user.value;
});

const api = useUserApi();

const domNewTokenForm = ref<VForm | null>(null);

const createdToken = ref("");
const name = ref("");
const loading = ref(false);

function resetCreate() {
  createdToken.value = "";
  loading.value = false;
  name.value = "";
  auth.getSession();
}

async function createToken(name: string) {
  if (loading.value) {
    return;
  }

  loading.value = true;
  try {
    const validation = await domNewTokenForm.value?.validate();
    if (validation && !validation.valid) {
      return;
    }

    const { data } = await api.users.createAPIToken({ name });

    if (data) {
      createdToken.value = data.token;
    }
  }
  finally {
    loading.value = false;
  }
}

async function deleteToken(id: number) {
  const { data } = await api.users.deleteAPIToken(id);
  auth.getSession();
  return data;
}

// Deleting asks first: apps using the token stop working straight away
const deleteDialog = ref(false);
const deleteTarget = ref<LongLiveTokenOut | null>(null);

function openDelete(token: LongLiveTokenOut) {
  deleteTarget.value = token;
  deleteDialog.value = true;
}

async function confirmDelete() {
  if (deleteTarget.value) {
    await deleteToken(deleteTarget.value.id);
  }
  deleteTarget.value = null;
}
</script>

<style scoped>
.sp-tokens {
  max-width: 760px;
  padding-bottom: 40px;
}

.sp-tokens__create {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 4px 14px;
}

.sp-tokens__name {
  flex: 1 1 260px;
}

.sp-tokens__generate {
  flex: none;
  margin-top: 4px;
}

/* The one moment that matters: a paper note taped to the card */
.sp-tokens__note {
  position: relative;
  margin: 22px 4px 6px;
  padding: 20px 18px 14px;
  border-radius: 6px 6px 18px 6px;
  background: var(--sp-caramel-soft);
  color: var(--sp-ink);
  box-shadow: var(--sp-shadow-md);
  transform: rotate(-0.6deg);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-tokens__note::before {
  content: "";
  position: absolute;
  top: -10px;
  left: 50%;
  width: 92px;
  height: 22px;
  margin-left: -46px;
  background: color-mix(in srgb, var(--sp-surface) 70%, transparent);
  border: 1px solid var(--sp-line);
  transform: rotate(2deg);
}

.sp-tokens__note-heading {
  font-family: var(--sp-font-hand);
  font-weight: 700;
  font-size: 1.6rem;
  line-height: 1.1;
}

.sp-tokens__note-text {
  margin-top: 4px;
  font-size: 0.9375rem;
  line-height: 1.5;
}

.sp-tokens__value {
  display: block;
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-surface);
  border: 1px dashed var(--sp-line-strong);
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.8125rem;
  line-height: 1.5;
  word-break: break-all;
  user-select: all;
  max-height: 8.5em;
  overflow-y: auto;
}

.sp-tokens__note-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 12px;
}

.sp-tokens__list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.sp-tokens__row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
}

.sp-tokens__row + .sp-tokens__row {
  border-top: 1px solid var(--sp-line);
}

.sp-tokens__row-text {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-tokens__row-name {
  font-weight: 800;
  overflow-wrap: anywhere;
}

.sp-tokens__row-date {
  margin-top: 2px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-tokens__delete {
  flex: none;
  margin-inline-start: 8px;
}

.sp-tokens__target {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 14px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-error-soft);
  font-weight: 800;
}

@media (max-width: 599.98px) {
  .sp-tokens__generate {
    flex: 1 1 100%;
  }

  .sp-tokens__row {
    flex-wrap: wrap;
  }

  .sp-tokens__delete {
    margin-inline-start: 54px;
  }
}
</style>
