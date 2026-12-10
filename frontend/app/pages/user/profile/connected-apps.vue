<template>
  <v-container class="sp-apps">
    <BaseDialog
      v-model="revokeDialog"
      bottom-sheet
      color="error"
      :title="$t('oauth.revoke-access')"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="confirmRevoke"
    >
      <v-card-text>
        <p>{{ $t('oauth.revoke-warning') }}</p>
        <p
          v-if="revokeTarget"
          class="sp-apps__target"
        >
          <v-icon
            size="18"
            :icon="$globals.icons.robot"
          />
          {{ revokeTarget.clientName }}
        </p>
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('oauth.connected-apps-eyebrow')"
      :title="$t('oauth.connected-apps')"
      image="/svgs/manage-api-tokens.svg"
      tint="lavender"
    >
      {{ $t('oauth.connected-apps-description') }}
    </SettingsPageHeader>

    <SettingsSection
      class="mt-2"
      :icon="$globals.icons.robot"
      tint="lavender"
      :title="$t('oauth.apps')"
      :description="connections ? $t('oauth.you-have-app-count', connections.length) : ''"
    >
      <div
        v-if="!connections"
        class="sp-apps__loading"
      >
        <AppLoader />
      </div>
      <ul
        v-else-if="connections.length > 0"
        class="sp-apps__list"
      >
        <li
          v-for="(connection, index) in connections"
          :key="connection.id"
          class="sp-apps__row sp-stagger-item"
          :style="{ '--i': index }"
        >
          <span class="sp-icon-tile sp-icon-tile--lavender">
            <v-icon
              :icon="$globals.icons.robot"
              size="20"
            />
          </span>
          <div class="sp-apps__row-text">
            <p class="sp-apps__row-name">
              {{ connection.clientName }}
            </p>
            <p class="sp-apps__row-meta">
              {{ $t('oauth.connected-on', { date: $d(new Date(connection.approvedAt)) }) }}
              <span aria-hidden="true">·</span>
              {{ connection.lastUsedAt ? $t('oauth.last-used', { time: relativeTime(connection.lastUsedAt) }) : $t('oauth.not-used-yet') }}
            </p>
          </div>
          <v-btn
            variant="outlined"
            color="error"
            class="sp-apps__revoke"
            :aria-label="$t('oauth.revoke-with-name', { name: connection.clientName })"
            @click="openRevoke(connection)"
          >
            {{ $t('oauth.revoke') }}
          </v-btn>
        </li>
      </ul>
      <BaseEmptyState
        v-else
        compact
        doodle="sparkle"
        tint="lavender"
        :message="$t('oauth.no-apps-yet')"
      />
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import { useUserApi } from "~/composables/api";
import type { OAuthConnectionOut } from "~/lib/api/types/oauth";

definePageMeta({
  middleware: ["auth"],
});

const i18n = useI18n();
const api = useUserApi();

useSeoMeta({
  title: i18n.t("oauth.connected-apps"),
});

const connections = ref<OAuthConnectionOut[] | null>(null);

async function refresh() {
  const { data } = await api.oauth.getConnections();
  connections.value = data ?? [];
}

onMounted(refresh);

const RELATIVE_UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 24 * 3600],
  ["month", 30 * 24 * 3600],
  ["week", 7 * 24 * 3600],
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];

/** "an hour ago", "yesterday", "now": the largest whole unit since `iso` */
function relativeTime(iso: string): string {
  const seconds = (new Date(iso).getTime() - Date.now()) / 1000;
  const format = new Intl.RelativeTimeFormat(i18n.locale.value, { numeric: "auto" });
  for (const [unit, size] of RELATIVE_UNITS) {
    if (Math.abs(seconds) >= size) {
      return format.format(Math.round(seconds / size), unit);
    }
  }
  return format.format(0, "second");
}

// Revoking asks first: the app is signed out straight away
const revokeDialog = ref(false);
const revokeTarget = ref<OAuthConnectionOut | null>(null);

function openRevoke(connection: OAuthConnectionOut) {
  revokeTarget.value = connection;
  revokeDialog.value = true;
}

async function confirmRevoke() {
  if (revokeTarget.value) {
    await api.oauth.revokeConnection(revokeTarget.value.id);
    await refresh();
  }
  revokeTarget.value = null;
}
</script>

<style scoped>
.sp-apps {
  max-width: 760px;
  padding-bottom: 40px;
}

.sp-apps__loading {
  display: flex;
  justify-content: center;
  padding: 16px 0;
}

.sp-apps__list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.sp-apps__row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
}

.sp-apps__row + .sp-apps__row {
  border-top: 1px solid var(--sp-line);
}

.sp-apps__row-text {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-apps__row-name {
  font-weight: 800;
  overflow-wrap: anywhere;
}

.sp-apps__row-meta {
  margin-top: 2px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-apps__revoke {
  flex: none;
  margin-inline-start: 8px;
}

.sp-apps__target {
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
  .sp-apps__row {
    flex-wrap: wrap;
  }

  .sp-apps__revoke {
    margin-inline-start: 54px;
  }
}
</style>
