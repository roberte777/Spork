<template>
  <v-card class="mp-range">
    <section class="mp-range__section">
      <h3 class="mp-range__heading">
        {{ $t("meal-plan.range-dates") }}
      </h3>
      <MealPlanDatePicker
        v-model="range"
        hide-header
        :multiple="'range'"
        :first-day-of-week="firstDayOfWeek"
        :local="$i18n.locale"
      />
    </section>

    <hr class="sp-rule-dashed">

    <section class="mp-range__section">
      <h3 class="mp-range__heading">
        {{ $t("meal-plan.range-defaults") }}
      </h3>
      <div class="mp-range__fields">
        <template v-if="daysMode">
          <v-number-input
            v-model="daysPast"
            :min="0"
            inset
            :label="$t('meal-plan.numberOfDaysPast-label')"
            :hint="$t('meal-plan.numberOfDaysPast-hint')"
            persistent-hint
          />
          <v-number-input
            v-model="days"
            :min="1"
            inset
            :label="$t('meal-plan.numberOfDays-label')"
            :hint="$t('meal-plan.numberOfDays-hint')"
            persistent-hint
          />
        </template>
        <template v-else>
          <v-number-input
            v-model="weeksPast"
            :min="0"
            inset
            :label="$t('meal-plan.numberOfWeeksPast-label')"
            :hint="$t('meal-plan.numberOfWeeksPast-hint')"
            persistent-hint
          />
          <v-number-input
            v-model="weeks"
            :min="1"
            inset
            :label="$t('meal-plan.numberOfWeeks-label')"
            :hint="$t('meal-plan.numberOfWeeks-hint')"
            persistent-hint
          />
        </template>
      </div>
    </section>
  </v-card>
</template>

<script setup lang="ts">
/**
 * The planner's date picker: which dates to show now, and how many days or weeks the planner shows
 * when it opens. Shown in a menu on desktop and a bottom sheet on phones.
 */
import MealPlanDatePicker from "./MealPlanDatePicker.vue";

defineProps<{
  daysMode: boolean;
  firstDayOfWeek: number;
}>();

const range = defineModel<[Date, Date]>("range", { required: true });
const daysPast = defineModel<number>("daysPast", { required: true });
const days = defineModel<number>("days", { required: true });
const weeksPast = defineModel<number>("weeksPast", { required: true });
const weeks = defineModel<number>("weeks", { required: true });
</script>

<style scoped>
.mp-range {
  max-width: 100%;
  padding-bottom: 8px;
}

.mp-range__section {
  padding: 16px 16px 8px;
}

.mp-range__heading {
  margin: 0 0 6px 4px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.05rem;
}

.mp-range :deep(.v-date-picker) {
  width: 100%;
  max-width: 360px;
}

.mp-range__fields {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 10px;
  max-width: 360px;
}

.mp-range .sp-rule-dashed {
  margin: 4px 16px;
}
</style>
