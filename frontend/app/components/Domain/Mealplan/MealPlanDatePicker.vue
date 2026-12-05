<template>
  <v-date-picker
    v-model="selectedDate"
    class="mx-auto"
    hide-header
    show-adjacent-months
    color="primary"
    :first-day-of-week="firstDayOfWeek"
    :local="$i18n.locale"
    :events="hasMealPlanned"
    @update:month="updateMonth"
    @update:year="updateYear"
  >
    <template #controls="{ yearText, monthYearText, prevMonth, nextMonth, disabled }">
      <div class="mp-date-controls">
        <v-btn
          :disabled="disabled.includes('prev-month')"
          :icon="$globals.icons.chevronLeft"
          :aria-label="$t('general.previous')"
          variant="text"
          density="comfortable"
          @click="prevMonth"
        />
        <div class="mp-date-controls__label">
          <span class="mp-date-controls__month">{{ monthYearText.split(' ')[0] }}</span>
          <span class="mp-date-controls__year">{{ yearText }}</span>
        </div>
        <v-btn
          :disabled="disabled.includes('next-month')"
          :icon="$globals.icons.chevronRight"
          :aria-label="$t('general.next')"
          variant="text"
          density="comfortable"
          @click="nextMonth"
        />
      </div>
    </template>
  </v-date-picker>
</template>

<script setup lang="ts">
import { addMonths, format, isDate } from "date-fns";
import type { DatePickerEventColorValue } from "vuetify/lib/components/VDatePicker/VDatePickerMonth.mjs";
import type { PlanEntryType } from "~/lib/api/types/meal-plan";

const selectedDate = defineModel<Date | [Date, Date]>();
const props = defineProps<{
  entryType?: PlanEntryType;
}>();

const { household } = useHouseholdSelf();

const target = ref(new Date());
const range = computed(() => ({
  start: addMonths(target.value, -1),
  end: addMonths(target.value, 2),
}));
const { mealplans } = useMealplans(range);

const firstDayOfWeek = computed(() => {
  return household.value?.preferences?.firstDayOfWeek || 0;
});

function updateMonth(month: number) {
  const copy = new Date(target.value);
  copy.setMonth(month);
  target.value = copy;
}

function updateYear(year: number) {
  const copy = new Date(target.value);
  copy.setFullYear(year);
  target.value = copy;
}

function hasMealPlanned(date: string): DatePickerEventColorValue {
  const planned = mealplans.value ?? [];
  // date range entries (e.g. a week) aren't on a specific day
  const dateMatched = planned.filter(meal => meal.date === date && !meal.endDate);
  const typeMatched = dateMatched.filter(meal => !props.entryType || meal.entryType === props.entryType);
  const earlierDate = isDate(selectedDate.value) ? selectedDate.value : selectedDate.value?.[0];
  const laterDate = isDate(selectedDate.value) ? selectedDate.value : selectedDate.value?.[1];
  const isSelected = (earlierDate && date === format(earlierDate, "yyyy-MM-dd")) || (laterDate && date === format(laterDate, "yyyy-MM-dd"));
  if (!dateMatched.length) return false;
  if (typeMatched.length) return isSelected ? "primary-lighten-3" : "primary";
  return isSelected ? "grey-lighten-3" : "grey";
}
</script>

<style scoped>
.mp-date-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 4px 4px 0;
}

.mp-date-controls__label {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.mp-date-controls__month {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
}

.mp-date-controls__year {
  color: var(--sp-ink-muted);
  font-size: 0.875rem;
  font-weight: 700;
}
</style>
