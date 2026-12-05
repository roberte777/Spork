<template>
  <div
    v-if="preferences"
    class="sp-prefs"
  >
    <section class="sp-prefs__group">
      <h3 class="sp-prefs__title">
        {{ $t('household.household-preferences') }}
      </h3>
      <SettingsSwitchRow
        v-model="local.privateHousehold"
        :label="$t('household.private-household')"
        :description="$t('household.private-household-description')"
      >
        <DocLink link="/documentation/getting-started/faq/#how-do-private-groups-households-and-recipes-work" />
      </SettingsSwitchRow>
      <SettingsSwitchRow
        v-model="local.lockRecipeEditsFromOtherHouseholds"
        :label="$t('household.lock-recipe-edits-from-other-households')"
        :description="$t('household.lock-recipe-edits-from-other-households-description')"
      >
        <p class="sp-prefs__note">
          <v-icon
            size="16"
            :icon="$globals.icons.informationOutline"
          />
          {{ $t("household.lock-recipe-edits-from-other-households-admin-note") }}
        </p>
      </SettingsSwitchRow>
      <SettingsSwitchRow
        v-model="local.showAnnouncements"
        :label="$t('announcements.show-announcements-from-spork')"
        :description="$t('announcements.show-announcements-setting-description')"
      />
      <div class="sp-prefs__field">
        <v-select
          v-model="local.firstDayOfWeek"
          :prepend-inner-icon="$globals.icons.calendarWeekBegin"
          :items="allDays"
          item-title="name"
          item-value="value"
          :label="$t('settings.first-day-of-week')"
          hide-details
        />
      </div>
    </section>

    <section class="sp-prefs__group">
      <h3 class="sp-prefs__title">
        {{ $t('household.household-recipe-preferences') }}
      </h3>
      <p class="sp-prefs__desc">
        {{ $t("household.default-recipe-preferences-description") }}
      </p>
      <SettingsSwitchRow
        v-for="p in recipePreferences"
        :key="p.key"
        v-model="local[p.key]"
        :label="p.label"
        :description="p.description"
      />
    </section>
  </div>
</template>

<script setup lang="ts">
import type { HouseholdPreferencesOut } from "~/lib/api/types/household";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

const preferences = defineModel<HouseholdPreferencesOut>({ required: true });
const local = reactive({ ...preferences.value });
watch(local, (newVal) => { preferences.value = { ...newVal }; });
watch(preferences, (newVal) => { if (newVal) Object.assign(local, newVal); });

const i18n = useI18n();

// Only the on/off preferences
type BooleanPreferenceKey = {
  [K in keyof HouseholdPreferencesOut]-?: HouseholdPreferencesOut[K] extends boolean | undefined ? K : never
}[keyof HouseholdPreferencesOut];

type Preference = {
  key: BooleanPreferenceKey;
  label: string;
  description: string;
};

const recipePreferences: Preference[] = [
  {
    key: "recipePublic",
    label: i18n.t("group.allow-users-outside-of-your-group-to-see-your-recipes"),
    description: i18n.t("group.allow-users-outside-of-your-group-to-see-your-recipes-description"),
  },
  {
    key: "recipeShowNutrition",
    label: i18n.t("group.show-nutrition-information"),
    description: i18n.t("group.show-nutrition-information-description"),
  },
  {
    key: "recipeShowAssets",
    label: i18n.t("group.show-recipe-assets"),
    description: i18n.t("group.show-recipe-assets-description"),
  },
  {
    key: "recipeLandscapeView",
    label: i18n.t("group.default-to-landscape-view"),
    description: i18n.t("group.default-to-landscape-view-description"),
  },
  {
    key: "recipeDisableComments",
    label: i18n.t("group.disable-users-from-commenting-on-recipes"),
    description: i18n.t("group.disable-users-from-commenting-on-recipes-description"),
  },
];

const allDays = [
  {
    name: i18n.t("general.sunday"),
    value: 0,
  },
  {
    name: i18n.t("general.monday"),
    value: 1,
  },
  {
    name: i18n.t("general.tuesday"),
    value: 2,
  },
  {
    name: i18n.t("general.wednesday"),
    value: 3,
  },
  {
    name: i18n.t("general.thursday"),
    value: 4,
  },
  {
    name: i18n.t("general.friday"),
    value: 5,
  },
  {
    name: i18n.t("general.saturday"),
    value: 6,
  },
];
</script>

<style scoped>
.sp-prefs__group + .sp-prefs__group {
  margin-top: 18px;
  padding-top: 20px;
  border-top: 2px dashed var(--sp-line);
}

.sp-prefs__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.125rem;
  line-height: 1.3;
  margin: 0 0 2px;
}

.sp-prefs__desc {
  margin: 4px 0 4px;
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
  max-width: 70ch;
}

.sp-prefs__note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}

.sp-prefs__note .v-icon {
  margin-top: 1px;
}

.sp-prefs__field {
  padding: 16px 0 4px;
  border-top: 1px solid var(--sp-line);
}

.sp-prefs__field .v-input {
  max-width: 360px;
}
</style>
