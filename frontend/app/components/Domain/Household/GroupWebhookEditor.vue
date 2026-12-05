<template>
  <div class="sp-webhook">
    <SettingsSwitchRow
      v-model="webhookCopy.enabled"
      :label="$t('general.enabled')"
      :description="$t('settings.webhooks.enabled-description')"
    />
    <v-text-field
      v-model="webhookCopy.name"
      class="mt-2"
      :label="$t('settings.webhooks.webhook-name')"
    />
    <v-text-field
      v-model="webhookCopy.url"
      :label="$t('settings.webhooks.webhook-url')"
      :prepend-inner-icon="$globals.icons.link"
    />
    <v-text-field
      v-model="scheduledTime"
      type="time"
      clearable
      class="sp-webhook__time"
      :label="$t('settings.webhooks.scheduled-time')"
      :hint="$t('settings.webhooks.scheduled-time-hint')"
      persistent-hint
      :prepend-inner-icon="$globals.icons.clockOutline"
    />
    <div class="sp-webhook__actions">
      <v-btn
        variant="text"
        color="error"
        :prepend-icon="$globals.icons.delete"
        @click="$emit('delete', webhookCopy.id)"
      >
        {{ $t('general.delete') }}
      </v-btn>
      <v-spacer />
      <v-btn
        variant="outlined"
        :prepend-icon="$globals.icons.testTube"
        @click="$emit('test', webhookCopy.id)"
      >
        {{ $t('events.send-test') }}
      </v-btn>
      <v-btn
        color="primary"
        variant="flat"
        :prepend-icon="$globals.icons.save"
        @click="handleSave"
      >
        {{ $t('general.save') }}
      </v-btn>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { WebhookOut } from "~/lib/api/types/household";
import { timeLocalToUTC, timeUTCToLocal } from "~/composables/use-group-webhooks";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

const props = defineProps<{
  webhook: WebhookOut;
}>();

const emit = defineEmits<{
  delete: [id: string];
  save: [webhook: WebhookOut];
  test: [id: string];
}>();

const i18n = useI18n();
const itemUTC = ref<string>(props.webhook.scheduledTime);
const itemLocal = ref<string>(timeUTCToLocal(props.webhook.scheduledTime));

const scheduledTime = computed({
  get() {
    return itemLocal.value;
  },
  set(v: string) {
    itemUTC.value = timeLocalToUTC(v);
    itemLocal.value = v;
  },
});

const webhookCopy = ref({ ...props.webhook });

function handleSave() {
  webhookCopy.value.scheduledTime = itemLocal.value;
  emit("save", webhookCopy.value);
}

// Set page title using useSeoMeta
useSeoMeta({
  title: i18n.t("settings.webhooks.webhooks"),
});
</script>

<style scoped>
.sp-webhook__time {
  max-width: 280px;
}

.sp-webhook__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 2px dashed var(--sp-line);
}

@media (max-width: 599.98px) {
  .sp-webhook__time {
    max-width: none;
  }

  .sp-webhook__actions .v-spacer {
    display: none;
  }

  .sp-webhook__actions .v-btn {
    flex: 1 1 auto;
  }
}
</style>
