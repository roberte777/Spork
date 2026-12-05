<template>
  <v-container class="sp-hooks-page">
    <BaseDialog
      v-model="deleteDialog"
      bottom-sheet
      color="error"
      :title="$t('settings.webhooks.delete-webhook')"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="confirmDelete"
    >
      <v-card-text>
        {{ $t("general.confirm-delete-generic") }}
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('settings.webhooks.eyebrow')"
      :title="$t('settings.webhooks.webhooks')"
      image="/svgs/manage-webhooks.svg"
      tint="matcha"
    >
      {{ $t('settings.webhooks.description') }}
      <template #actions>
        <BaseButton
          create
          @click="actions.createOne()"
        >
          {{ $t('settings.webhooks.new-webhook') }}
        </BaseButton>
      </template>
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.webhook"
      tint="matcha"
      :title="$t('settings.webhooks.webhooks')"
      :description="$t('settings.webhooks.section-description')"
    >
      <v-expansion-panels
        v-if="webhooks && webhooks.length > 0"
        class="sp-hooks"
        variant="accordion"
      >
        <v-expansion-panel
          v-for="webhook in webhooks"
          :key="webhook.id"
          class="sp-hook"
        >
          <v-expansion-panel-title class="sp-hook__title">
            <span
              class="sp-icon-tile"
              :class="webhook.enabled ? 'sp-icon-tile--matcha' : 'sp-icon-tile--foam'"
            >
              <v-icon
                :icon="$globals.icons.webhook"
                size="20"
              />
            </span>
            <span class="sp-hook__name">
              {{ webhook.name }}
              <span class="sp-hook__time">
                <v-icon
                  size="14"
                  :icon="$globals.icons.clockOutline"
                />
                {{ $d(timeUTC(webhook.scheduledTime), "time") }}
              </span>
            </span>
            <span
              class="sp-hook__status"
              :class="{ 'sp-hook__status--on': webhook.enabled }"
            >
              <v-icon
                size="16"
                :icon="webhook.enabled ? $globals.icons.checkboxMarkedCircle : $globals.icons.minusCircle"
              />
              {{ webhook.enabled ? $t('events.notifier-on') : $t('events.notifier-off') }}
            </span>
          </v-expansion-panel-title>
          <v-expansion-panel-text>
            <GroupWebhookEditor
              :key="webhook.id"
              :webhook="webhook"
              @save="actions.updateOne($event)"
              @delete="openDelete($event)"
              @test="actions.testOne($event).then(() => alert.success($t('events.test-message-sent')))"
            />
          </v-expansion-panel-text>
        </v-expansion-panel>
      </v-expansion-panels>
      <BaseEmptyState
        v-else
        compact
        doodle="calendar"
        tint="matcha"
        :message="$t('settings.webhooks.no-webhooks-yet')"
      >
        <template #actions>
          <BaseButton
            create
            @click="actions.createOne()"
          >
            {{ $t('settings.webhooks.new-webhook') }}
          </BaseButton>
        </template>
      </BaseEmptyState>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { useGroupWebhooks, timeUTC } from "~/composables/use-group-webhooks";
import GroupWebhookEditor from "~/components/Domain/Household/GroupWebhookEditor.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import { alert } from "~/composables/use-toast";

definePageMeta({
  middleware: ["auth", "advanced-only", "can-manage-household-only"],
});

const i18n = useI18n();
const { actions, webhooks } = useGroupWebhooks();

useSeoMeta({
  title: i18n.t("settings.webhooks.webhooks"),
});

// Deleting a webhook asks first
const deleteDialog = ref(false);
const deleteTargetId = ref("");

function openDelete(id: string) {
  deleteTargetId.value = id;
  deleteDialog.value = true;
}

function confirmDelete() {
  if (deleteTargetId.value) {
    actions.deleteOne(deleteTargetId.value);
  }
  deleteTargetId.value = "";
}
</script>

<style scoped>
.sp-hooks-page {
  max-width: 900px;
  padding-bottom: 40px;
}

.sp-guides {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: -8px 0 22px;
}

.sp-guides__label {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-inline-end: 4px;
}

.sp-guides__link {
  text-decoration: none;
  min-height: 32px;
}

.sp-hooks {
  border-radius: var(--sp-radius-md);
}

.sp-hook {
  border: 1px solid var(--sp-line);
  background: var(--sp-surface);
}

.sp-hook :deep(.v-expansion-panel__shadow) {
  box-shadow: none;
}

.sp-hook__title {
  gap: 12px;
  min-height: 64px;
}

.sp-hook__title :deep(.v-expansion-panel-title__overlay) {
  opacity: 0;
}

.sp-hook__name {
  flex: 1 1 auto;
  min-width: 0;
  font-weight: 800;
  overflow-wrap: anywhere;
}

.sp-hook__time {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-inline-start: 6px;
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-hook__status {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-size: 0.8125rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-inline-end: 6px;
}

.sp-hook__status--on {
  background: var(--sp-success-soft);
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-hook__body {
  padding-top: 4px;
}

.sp-hook__events-title {
  margin: 18px 0 10px;
  font-weight: 800;
}

.sp-hook__events {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 10px;
}

.sp-hook__event-group {
  border: 0;
  margin: 0;
  padding: 10px 12px 8px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.sp-hook__event-group legend {
  float: left;
  width: 100%;
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-bottom: 2px;
}

.sp-hook__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 2px dashed var(--sp-line);
}

@media (max-width: 599.98px) {
  .sp-hook__actions .v-spacer {
    display: none;
  }

  .sp-hook__actions .v-btn {
    flex: 1 1 auto;
  }

  .sp-hook__title :deep(.v-expansion-panel-title__icon) {
    margin-inline-start: 4px;
  }
}
</style>
