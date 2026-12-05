<template>
  <div v-if="preferences">
    <SettingsSwitchRow
      v-model="local.privateGroup"
      :label="$t('group.private-group')"
      :description="$t('group.private-group-description')"
    >
      <DocLink link="/documentation/getting-started/faq/#how-do-private-groups-households-and-recipes-work" />
    </SettingsSwitchRow>
    <SettingsSwitchRow
      v-model="local.showAnnouncements"
      :label="$t('announcements.show-announcements-from-spork')"
      :description="$t('announcements.show-announcements-setting-description')"
    />
  </div>
</template>

<script setup lang="ts">
import type { GroupPreferencesOut } from "~/lib/api/types/user";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

const preferences = defineModel<GroupPreferencesOut>({ required: true });
const local = reactive({ ...preferences.value });
watch(local, (newVal) => { preferences.value = { ...newVal }; });
watch(preferences, (newVal) => { if (newVal) Object.assign(local, newVal); });
</script>
