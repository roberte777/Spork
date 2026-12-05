<template>
  <div>
    <GroupMealPlanEntryDialog
      v-model="dialog.open"
      :entry="dialog.entry"
      :date="dialog.date"
      @create="actions.createOne($event)"
      @update="actions.updateOne($event)"
    />
    <MealPlanLayout :mealplans="mealplans">
      <template #default="{ day }">
        <MealPlanDay
          :day="day.date"
          :end-date="day.endDate"
          :actions="actions"
          :recipes="day.recipes"
          :empty="!day.sections.length"
        >
          <TransitionGroup
            name="mp-pop"
            tag="div"
            class="mp-sections"
          >
            <section
              v-for="section in day.sections"
              :key="section.meals[0].id"
              class="mp-section"
            >
              <h4 class="mp-section__title">
                <MealPlanTypeSticker :type="section.meals[0].entryType" />
              </h4>
              <TransitionGroup
                name="mp-pop"
                tag="div"
                class="mp-section__meals"
              >
                <MealPlanEntry
                  v-for="mealplan in section.meals"
                  :key="mealplan.id"
                  :meal="mealplan"
                  :actions="actions"
                  @edit="editMeal(mealplan)"
                  @remove="actions.deleteOne(mealplan.id)"
                  @cook-today="cookToday(mealplan)"
                />
              </TransitionGroup>
            </section>
          </TransitionGroup>
        </MealPlanDay>
      </template>
    </MealPlanLayout>
  </div>
</template>

<script setup lang="ts">
import { format } from "date-fns";
import GroupMealPlanEntryDialog from "~/components/Domain/Household/GroupMealPlanEntryDialog.vue";
import MealPlanEntry from "~/components/Domain/Mealplan/MealPlanEntry.vue";
import MealPlanTypeSticker from "~/components/Domain/Mealplan/MealPlanTypeSticker.vue";
import type { MealsByDate, useMealplans } from "~/composables/use-group-mealplan";
import type { PlanEntryOut } from "~/lib/api/types/meal-plan";

const props = defineProps<{
  mealplans: MealsByDate[];
  actions: ReturnType<typeof useMealplans>["actions"];
}>();

const dialog = reactive({
  open: false,
  entry: null as PlanEntryOut | null,
  date: null as Date | null,
});

function editMeal(mealplan: PlanEntryOut) {
  if (!mealplan.entryType) return;

  dialog.entry = mealplan;
  dialog.date = null;
  dialog.open = true;
}

/** Moves a week entry onto today, so it's treated like any other meal made today */
function cookToday(mealplan: PlanEntryOut) {
  props.actions.updateOne({ ...mealplan, date: format(new Date(), "yyyy-MM-dd"), endDate: null });
}
</script>

<style scoped>
.mp-sections {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 6px;
}

.mp-section__title {
  margin: 4px 0 2px;
  line-height: 1;
}

.mp-section__meals {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

/* a meal that's just been added pops into place */
.mp-pop-enter-active {
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.mp-pop-leave-active {
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.mp-pop-leave-to {
  opacity: 0;
}
</style>
