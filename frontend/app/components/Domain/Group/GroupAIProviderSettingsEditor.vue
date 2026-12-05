<template>
  <div
    v-if="providerSettings"
    class="sp-ai"
  >
    <template v-if="!hideHeader">
      <BaseCardSectionTitle :title="$t('group.ai-provider-settings.ai-provider-settings')" />
      <p class="sp-ai__intro">
        {{ $t("group.ai-provider-settings.ai-provider-settings-description") }}
      </p>
    </template>

    <v-alert
      v-if="noDefaultProviderWarning"
      type="warning"
      variant="tonal"
      density="compact"
      class="mb-4"
    >
      {{ $t('group.ai-provider-settings.no-default-provider-warning') }}
    </v-alert>

    <!-- Providers -->
    <div class="sp-ai__providers-head">
      <h3 class="sp-ai__subtitle">
        {{ $t('group.ai-provider-settings.providers') }}
      </h3>
      <v-btn
        variant="tonal"
        color="primary"
        :prepend-icon="$globals.icons.createAlt"
        @click="openCreate"
      >
        {{ $t('group.ai-provider-settings.create-provider') }}
      </v-btn>
    </div>
    <ul
      v-if="local.providers.length > 0"
      class="sp-ai__providers"
    >
      <li
        v-for="provider in local.providers"
        :key="provider.id"
        class="sp-ai__provider"
      >
        <span class="sp-icon-tile sp-icon-tile--lavender">
          <v-icon
            :icon="$globals.icons.robot"
            size="20"
          />
        </span>
        <span class="sp-ai__provider-name">
          {{ provider.name }}
          <span
            v-if="provider.id === local.defaultProviderId"
            class="sp-sticker sp-sticker--matcha sp-ai__default"
          >{{ $t('group.ai-provider-settings.default') }}</span>
        </span>
        <v-btn
          variant="text"
          :prepend-icon="$globals.icons.edit"
          @click="openEdit(provider.id)"
        >
          {{ $t('general.edit') }}
        </v-btn>
        <v-btn
          variant="text"
          color="error"
          :icon="$globals.icons.delete"
          :aria-label="$t('general.delete-with-name', { name: provider.name })"
          @click="$emit('delete', provider.id)"
        />
      </li>
    </ul>
    <p
      v-else
      class="sp-ai__none"
    >
      {{ $t('group.ai-provider-settings.no-providers-yet') }}
    </p>

    <!-- Which provider does what -->
    <div class="sp-ai__roles">
      <v-autocomplete
        v-model="local.defaultProviderId"
        :label="$t('group.ai-provider-settings.default-provider')"
        :hint="$t('group.ai-provider-settings.default-provider-description')"
        persistent-hint
        :items="local.providers"
        item-title="name"
        item-value="id"
        clearable
      />
      <v-autocomplete
        v-model="local.audioProviderId"
        :label="$t('group.ai-provider-settings.audio-provider')"
        :hint="$t('group.ai-provider-settings.audio-provider-description')"
        persistent-hint
        :items="local.providers"
        item-title="name"
        item-value="id"
        clearable
      />
      <v-autocomplete
        v-model="local.imageProviderId"
        :label="$t('group.ai-provider-settings.image-provider')"
        :hint="$t('group.ai-provider-settings.image-provider-description')"
        persistent-hint
        :items="local.providers"
        item-title="name"
        item-value="id"
        clearable
      />
    </div>
    <SettingsSwitchRow
      v-model="local.enrichNonAiImports"
      :disabled="!local.defaultProviderId"
      :label="$t('group.ai-provider-settings.enrich-non-ai-imports')"
      :description="$t('group.ai-provider-settings.enrich-non-ai-imports-description')"
    />

    <GroupAIProviderDialog
      v-model="dialogOpen"
      :provider-id="editingProviderId ?? undefined"
      @create="(data) => $emit('create', data)"
      @update="(id, data) => $emit('update', id, data)"
    />
  </div>
</template>

<script setup lang="ts">
import type { AIProviderCreate, AIProviderUpdate } from "~/lib/api/types/group";
import type { AIProviderSettingsOut } from "~/lib/api/types/user";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

const providerSettings = defineModel<AIProviderSettingsOut>({ required: true });

const props = withDefaults(defineProps<{
  hideHeader?: boolean;
}>(), {
  hideHeader: false,
});

const { hideHeader } = toRefs(props);

const local = reactive({ ...providerSettings.value });
watch(local, (newVal) => { providerSettings.value = { ...newVal }; });
// Sync back when the parent refreshes after create/update/delete
watch(providerSettings, (newVal) => { if (newVal) Object.assign(local, newVal); });

const noDefaultProviderWarning = computed(
  () => local.providers.length > 0 && !local.defaultProviderId,
);

defineEmits<{
  (e: "create", data: AIProviderCreate): void;
  (e: "update", id: string, data: AIProviderUpdate): void;
  (e: "delete", id: string): void;
}>();

const dialogOpen = ref(false);
const editingProviderId = ref<string | null>(null);

function openCreate() {
  editingProviderId.value = null;
  dialogOpen.value = true;
}

function openEdit(id: string) {
  editingProviderId.value = id;
  dialogOpen.value = true;
}
</script>

<style scoped>
.sp-ai__intro {
  margin: -4px 0 16px;
  color: var(--sp-ink-muted);
}

.sp-ai__providers-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.sp-ai__subtitle {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.125rem;
  margin: 0;
}

.sp-ai__providers {
  list-style: none;
  margin: 0 0 18px;
  padding: 0;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-md);
}

.sp-ai__provider {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 8px 10px 14px;
}

.sp-ai__provider + .sp-ai__provider {
  border-top: 1px solid var(--sp-line);
}

.sp-ai__provider-name {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 10px;
  font-weight: 800;
}

.sp-ai__none {
  margin: 0 0 18px;
  padding: 14px 16px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  color: var(--sp-ink-muted);
}

.sp-ai__roles {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-top: 16px;
  border-top: 2px dashed var(--sp-line);
}
</style>
