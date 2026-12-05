<template>
  <BaseDialog
    v-model="mealplannerDialog"
    bottom-sheet
    :title="$t('recipe.add-recipe-to-mealplan')"
    color="primary"
    :icon="$globals.icons.calendar"
    can-confirm
    @confirm="addRecipeToPlan"
  >
    <v-card-text class="mp-add-recipe">
      <section>
        <h3 class="mp-add-recipe__heading">
          {{ $t("meal-plan.dialog-meal") }}
        </h3>
        <MealPlanTypePicker v-model="newMealType" />
      </section>
      <section>
        <h3 class="mp-add-recipe__heading">
          {{ $t("meal-plan.dialog-when") }}
        </h3>
        <div class="mp-add-recipe__calendar">
          <MealPlanDatePicker v-model="pickerModel" :multiple="pickerMultiple" :entry-type="newMealType" />
        </div>
        <!-- the dates are part of the label, so they stay with the switch instead of floating above the next field -->
        <v-switch
          v-if="mealPlanPreferences.mode === 'weeks'"
          v-model="isWeekEntry"
          color="primary"
          hide-details
        >
          <template #label>
            <div>
              <div>{{ $t("meal-plan.plan-for-the-whole-week") }}</div>
              <div v-if="isWeekEntry" class="text-caption text-medium-emphasis">
                {{ $d(weekRange.start, "short") }} - {{ $d(weekRange.end, "short") }}
              </div>
            </div>
          </template>
        </v-switch>
      </section>
    </v-card-text>
  </BaseDialog>
</template>

<script setup lang="ts">
import MealPlanDatePicker from "./MealPlanDatePicker.vue";
import MealPlanTypePicker from "./MealPlanTypePicker.vue";
import { useUserApi } from "~/composables/api";
import { useMealPlanEntryDates } from "~/composables/use-group-mealplan";
import { alert } from "~/composables/use-toast";
import { useUserMealPlanPreferences } from "~/composables/use-users/preferences";
import type { PlanEntryType } from "~/lib/api/types/meal-plan";

const props = withDefaults(defineProps<{
  recipeId: string;
  recipeScale?: number;
}>(), {
  recipeScale: 1,
});

const mealplannerDialog = defineModel<boolean>({
  default: false,
});

const i18n = useI18n();
const api = useUserApi();
const router = useRouter();

const mealPlanPreferences = useUserMealPlanPreferences();
const newMealType = ref<PlanEntryType>("dinner");
const { isWeekEntry, weekRange, entryDatesPayload, pickerModel, pickerMultiple } = useMealPlanEntryDates();

async function addRecipeToPlan() {
  const { response } = await api.mealplans.createOne({
    ...entryDatesPayload.value,
    entryType: newMealType.value,
    title: "",
    text: "",
    recipeId: props.recipeId,
    recipeScale: props.recipeScale,
  });

  if (response?.status === 201) {
    alert.success(i18n.t("recipe.recipe-added-to-mealplan"), null, {
      action: {
        message: i18n.t("general.view"),
        onClick: () => router.push("/household/mealplan/planner/view"),
      },
    });
  }
  else {
    alert.error(i18n.t("recipe.failed-to-add-recipe-to-mealplan"));
  }
}
</script>

<style scoped>
.mp-add-recipe {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.mp-add-recipe__heading {
  margin: 0 0 8px;
  font-size: 1.05rem;
}

.mp-add-recipe__calendar {
  border-radius: var(--sp-radius-lg);
  background: var(--sp-foam);
  padding: 4px;
}

.mp-add-recipe__calendar :deep(.v-picker) {
  background: transparent;
}

.mp-add-recipe__calendar :deep(.v-date-picker) {
  width: 100%;
}
</style>
