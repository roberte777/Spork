<template>
  <v-container
    v-if="household"
    class="sp-settings-page"
  >
    <SettingsPageHeader
      :eyebrow="$t('household.eyebrow')"
      :title="$t('profile.household-settings')"
      image="/svgs/manage-group-settings.svg"
      tint="matcha"
    >
      {{ $t("profile.household-description") }}
    </SettingsPageHeader>
    <v-form
      ref="refHouseholdEditForm"
      @submit.prevent="handleSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.household"
        tint="matcha"
        :title="household.name"
        :description="$t('household.settings-section-description')"
        sticky-actions
      >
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
import { useHouseholdSelf } from "~/composables/use-households";
import { alert } from "~/composables/use-toast";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  middleware: ["auth", "can-manage-household-only"],
});

const { household, actions: householdActions } = useHouseholdSelf();
const i18n = useI18n();

useSeoMeta({
  title: i18n.t("household.household"),
});

// useHouseholdSelf() caches data in a module-level singleton for the lifetime of the tab,
// so revisiting this page via client-side navigation can otherwise show stale
// preferences if they were changed elsewhere (e.g. Admin Households panel) in the
// same session. Force a revalidation whenever this page is entered.
onMounted(() => {
  householdActions.refresh();
});

const refHouseholdEditForm = ref<VForm | null>(null);

async function handleSubmit() {
  if (!refHouseholdEditForm.value?.validate() || !household.value?.preferences) {
    return;
  }

  const data = await householdActions.updatePreferences();
  if (data) {
    alert.success(i18n.t("settings.settings-updated"));
  }
  else {
    alert.error(i18n.t("settings.settings-update-failed"));
  }
}
</script>

<style scoped>
.sp-settings-page {
  max-width: 820px;
  padding-bottom: 40px;
}
</style>
