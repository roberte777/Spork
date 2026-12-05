<template>
  <v-container
    v-if="group"
    class="sp-admin-detail"
  >
    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="group.name"
      image="/svgs/manage-group-settings.svg"
      tint="caramel"
    >
      <template #actions>
        <v-btn
          variant="text"
          class="ml-n3"
          :prepend-icon="$globals.icons.backArrow"
          to="/admin/manage/groups"
        >
          {{ $t("admin.back-to-groups") }}
        </v-btn>
      </template>
    </SettingsPageHeader>
    <v-form
      v-if="!userError"
      ref="refGroupEditForm"
      @submit.prevent="handleSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.group"
        tint="caramel"
        :title="$t('group.group-preferences')"
        :description="$t('group.group-preferences-description')"
        sticky-actions
      >
        <dl class="sp-admin-detail__facts">
          <dt>{{ $t("general.id") }}</dt>
          <dd>
            <SettingsIdChip
              :value="group.id"
              full
            />
          </dd>
        </dl>
        <v-text-field
          v-model="group.name"
          :label="$t('group.group-name')"
        />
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
            {{ $t("admin.save-group") }}
          </v-btn>
        </template>
      </SettingsSection>
      <SettingsSection
        class="mt-5"
        :icon="$globals.icons.robot"
        tint="lavender"
        :title="$t('group.ai-provider-settings.ai-provider-settings')"
        :description="$t('admin.ai-saved-with-group')"
      >
        <GroupAIProviderSettingsEditor
          v-if="group.aiProviderSettings"
          v-model="group.aiProviderSettings"
          hide-header
          @create="handleCreateProvider"
          @update="handleUpdateProvider"
          @delete="handleDeleteProvider"
        />
      </SettingsSection>
    </v-form>
    <SettingsSection
      v-if="!userError"
      class="mt-5"
      :icon="$globals.icons.textBox"
      tint="matcha"
      :title="$t('group.ai-prompts.ai-prompts')"
      :description="$t('group.ai-prompts.ai-prompts-description')"
    >
      <GroupAIPromptEditor
        :group-id="group.id"
        hide-header
      />
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import GroupPreferencesEditor from "~/components/Domain/Group/GroupPreferencesEditor.vue";
import GroupAIProviderSettingsEditor from "~/components/Domain/Group/GroupAIProviderSettingsEditor.vue";
import GroupAIPromptEditor from "~/components/Domain/Group/GroupAIPromptEditor.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";
import { useAdminApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import type { AIProviderCreate, AIProviderUpdate } from "~/lib/api/types/group";
import type { VForm } from "vuetify/components";

definePageMeta({
  layout: "admin",
});
const route = useRoute();

const i18n = useI18n();

const groupId = computed(() => route.params.id as string);

// ==============================================
// New User Form

const refGroupEditForm = ref<VForm | null>(null);

const adminApi = useAdminApi();

const userError = ref(false);

const { data: group, refresh } = useLazyAsyncData(`get-household-${groupId.value}`, async () => {
  if (!groupId.value) {
    return null;
  }
  const { data, error } = await adminApi.groups.getOne(groupId.value);

  if (error?.response?.status === 404) {
    alert.error(i18n.t("user.user-not-found"));
    userError.value = true;
  }
  return data;
}, { watch: [groupId] });

async function handleSubmit() {
  if (!refGroupEditForm.value?.validate() || !group.value) {
    return;
  }

  const { response, data } = await adminApi.groups.updateOne(group.value.id, group.value);
  if (response?.status === 200 && data) {
    if (group.value.slug !== data.slug) {
      // the slug updated, which invalidates the nav URLs
      window.location.reload();
    }
    group.value = data;
    alert.success(i18n.t("settings.settings-updated"));
  }
  else {
    alert.error(i18n.t("settings.settings-update-failed"));
  }
}

async function handleCreateProvider(data: AIProviderCreate) {
  if (!group.value) return;
  const result = await adminApi.aiProviders.createProvider(group.value.id, data);
  if (result.data) {
    await refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-created"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-create-failed"));
  }
}

async function handleUpdateProvider(id: string, data: AIProviderUpdate) {
  if (!group.value) return;
  const result = await adminApi.aiProviders.updateProvider(group.value.id, id, data);
  if (result.data) {
    await refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-updated"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-update-failed"));
  }
}

async function handleDeleteProvider(id: string) {
  if (!group.value) return;
  const result = await adminApi.aiProviders.deleteProvider(group.value.id, id);
  if (result.data) {
    await refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-deleted"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-delete-failed"));
  }
}
</script>

<style scoped>
.sp-admin-detail {
  max-width: 860px;
  padding-bottom: 40px;
}

.sp-admin-detail__facts {
  margin: 0 0 16px;
}

.sp-admin-detail__facts dt {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-admin-detail__facts dd {
  margin: 4px 0 0;
}
</style>
