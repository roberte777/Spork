<template>
  <v-container
    v-if="household"
    class="sp-admin-detail"
  >
    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="household.name"
      image="/svgs/manage-group-settings.svg"
      tint="matcha"
    >
      <template #actions>
        <v-btn
          variant="text"
          class="ml-n3"
          :prepend-icon="$globals.icons.backArrow"
          to="/admin/manage/households"
        >
          {{ $t("admin.back-to-households") }}
        </v-btn>
      </template>
    </SettingsPageHeader>
    <v-form
      v-if="!userError"
      ref="refHouseholdEditForm"
      @submit.prevent="handleSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.household"
        tint="matcha"
        :title="$t('household.household')"
        :description="$t('household.settings-section-description')"
        sticky-actions
      >
        <dl class="sp-admin-detail__facts">
          <dt>{{ $t("general.id") }}</dt>
          <dd>
            <SettingsIdChip
              :value="household.id"
              full
            />
          </dd>
        </dl>
        <v-row dense>
          <v-col
            cols="12"
            sm="6"
          >
            <v-select
              v-if="groups"
              v-model="household.groupId"
              disabled
              :items="groups"
              item-title="name"
              item-value="id"
              :return-object="false"
              :label="$t('group.user-group')"
              :rules="[validators.required]"
            />
          </v-col>
          <v-col
            cols="12"
            sm="6"
          >
            <v-text-field
              v-model="household.name"
              :label="$t('household.household-name')"
              :rules="[validators.required]"
            />
          </v-col>
        </v-row>
        <HouseholdPreferencesEditor
          v-if="household.preferences"
          v-model="household.preferences"
        />
        <template #actions>
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :prepend-icon="$globals.icons.save"
          >
            {{ $t("household.save-household-settings") }}
          </v-btn>
        </template>
      </SettingsSection>
    </v-form>
  </v-container>
</template>

<script setup lang="ts">
import HouseholdPreferencesEditor from "~/components/Domain/Household/HouseholdPreferencesEditor.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";
import { useGroups } from "~/composables/use-groups";
import { useAdminApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import { validators } from "~/composables/use-validators";
import type { VForm } from "vuetify/components";

definePageMeta({
  layout: "admin",
});

const route = useRoute();
const i18n = useI18n();

const { groups } = useGroups();
const householdId = computed(() => route.params.id as string);

// ==============================================
// New User Form

const refHouseholdEditForm = ref<VForm | null>(null);

const adminApi = useAdminApi();

const userError = ref(false);

const { data: household } = useAsyncData(`get-household-${householdId.value}`, async () => {
  if (!householdId.value) {
    return null;
  }
  const { data, error } = await adminApi.households.getOne(householdId.value);

  if (error?.response?.status === 404) {
    alert.error(i18n.t("user.user-not-found"));
    userError.value = true;
  }
  return data;
}, { watch: [householdId] });

async function handleSubmit() {
  if (!refHouseholdEditForm.value?.validate() || household.value === null) {
    return;
  }

  const { response, data } = await adminApi.households.updateOne(household.value.id, household.value);
  if (response?.status === 200 && data) {
    household.value = data;
    alert.success(i18n.t("settings.settings-updated"));
  }
  else {
    alert.error(i18n.t("settings.settings-update-failed"));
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
