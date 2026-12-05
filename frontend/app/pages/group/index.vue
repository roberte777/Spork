<template>
  <v-container
    v-if="group"
    class="sp-settings-page"
  >
    <SettingsPageHeader
      :eyebrow="$t('group.eyebrow')"
      :title="$t('profile.group-settings')"
      image="/svgs/manage-group-settings.svg"
      tint="caramel"
    >
      {{ $t("profile.group-description") }}
    </SettingsPageHeader>

    <v-form
      ref="refGroupPrefsEditForm"
      @submit.prevent="handlePrefsSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.group"
        tint="caramel"
        :title="$t('group.group-preferences')"
        :description="$t('group.group-preferences-description')"
        sticky-actions
      >
        <GroupPreferencesEditor
          v-if="group.preferences"
          v-model="group.preferences"
        />
        <template #actions>
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :prepend-icon="$globals.icons.save"
          >
            {{ $t("group.save-group-preferences") }}
          </v-btn>
        </template>
      </SettingsSection>
    </v-form>

    <v-form
      ref="refGroupAISettingsForm"
      class="mt-5"
      @submit.prevent="handleAISettingsSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.robot"
        tint="lavender"
        :title="$t('group.ai-provider-settings.ai-provider-settings')"
        :description="$t('group.ai-provider-settings.ai-provider-settings-description')"
      >
        <GroupAIProviderSettingsEditor
          v-if="group.aiProviderSettings"
          v-model="group.aiProviderSettings"
          hide-header
          @create="handleCreateProvider"
          @update="handleUpdateProvider"
          @delete="handleDeleteProvider"
        />
        <template #actions>
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :prepend-icon="$globals.icons.save"
          >
            {{ $t("group.save-ai-settings") }}
          </v-btn>
        </template>
      </SettingsSection>
    </v-form>

    <SettingsSection
      class="mt-5"
      :icon="$globals.icons.textBox"
      tint="matcha"
      :title="$t('group.ai-prompts.ai-prompts')"
      :description="$t('group.ai-prompts.ai-prompts-description')"
    >
      <GroupAIPromptEditor hide-header />
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import GroupPreferencesEditor from "~/components/Domain/Group/GroupPreferencesEditor.vue";
import GroupAIProviderSettingsEditor from "~/components/Domain/Group/GroupAIProviderSettingsEditor.vue";
import GroupAIPromptEditor from "~/components/Domain/Group/GroupAIPromptEditor.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import { useGroupSelf } from "~/composables/use-groups";
import { useAIProviders } from "~/composables/use-ai-providers";
import { alert } from "~/composables/use-toast";
import type { AIProviderCreate, AIProviderUpdate } from "~/lib/api/types/group";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  middleware: ["auth", "can-manage-only"],
});

const { group, actions: groupActions } = useGroupSelf();
const i18n = useI18n();

useSeoMeta({
  title: i18n.t("group.group"),
});

// useGroupSelf() caches data in a module-level singleton for the lifetime of the tab,
// so revisiting this page via client-side navigation can otherwise show stale
// preferences/AI settings if they were changed elsewhere (e.g. Admin Groups panel)
// in the same session. Force a revalidation whenever this page is entered.
onMounted(() => {
  groupActions.refresh();
});

const refGroupPrefsEditForm = ref<VForm | null>(null);
const refGroupAISettingsForm = ref<VForm | null>(null);

async function handlePrefsSubmit() {
  if (!refGroupPrefsEditForm.value?.validate() || !group.value?.preferences) {
    return;
  }

  const data = await groupActions.updatePreferences();
  if (data) {
    alert.success(i18n.t("settings.settings-updated"));
  }
  else {
    alert.error(i18n.t("settings.settings-update-failed"));
  }
}

async function handleAISettingsSubmit() {
  if (!refGroupAISettingsForm.value?.validate() || !group.value?.aiProviderSettings) {
    return;
  }

  const data = await groupActions.updateAIProviderSettings();
  if (data) {
    alert.success(i18n.t("settings.settings-updated"));
  }
  else {
    alert.error(i18n.t("settings.settings-update-failed"));
  }
}

const { createOne, updateOne, deleteOne } = useAIProviders();

async function handleCreateProvider(data: AIProviderCreate) {
  const result = await createOne(data);
  if (result.data) {
    await groupActions.refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-created"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-create-failed"));
  }
}

async function handleUpdateProvider(id: string, data: AIProviderUpdate) {
  const result = await updateOne(id, data);
  if (result.data) {
    await groupActions.refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-updated"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-update-failed"));
  }
}

async function handleDeleteProvider(id: string) {
  const result = await deleteOne(id);
  if (result.data) {
    await groupActions.refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-deleted"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-delete-failed"));
  }
}
</script>

<style scoped>
.sp-settings-page {
  max-width: 820px;
  padding-bottom: 40px;
}
</style>
