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
      <template #default="{ plan, index, day }">
        <MealPlanDay
          :day="day.date"
          :end-date="day.endDate"
          :recipes="day.recipes"
          :actions="actions"
          :empty="!mealplansByDate[planKey(plan)]?.length"
          inline-actions
        >
          <VueDraggable
            v-model="mealplansByDate[planKey(plan)]!"
            tag="div"
            handle=".handle"
            :delay="250"
            :delay-on-touch-only="true"
            :animation="180"
            ghost-class="mp-drag-ghost"
            group="meals"
            :data-index="index"
            :data-box="plan.date"
            class="mp-drop"
            :class="{ 'mp-drop--empty': !mealplansByDate[planKey(plan)]?.length }"
            @end="onMoveCallback"
          >
            <MealPlanEntry
              v-for="mealplan in mealplansByDate[planKey(plan)]"
              :key="mealplan.id"
              :class="{ handle: $vuetify.display.smAndUp }"
              :meal="mealplan"
              :actions="actions"
              editing
              @edit="editMeal(mealplan)"
              @remove="actions.deleteOne(mealplan.id)"
              @randomize="randomizeMeal(mealplan)"
            />
          </VueDraggable>
        </MealPlanDay>
      </template>
    </MealPlanLayout>
  </div>
</template>

<script setup lang="ts">
import { format } from "date-fns";
import type { SortableEvent } from "sortablejs";
import { VueDraggable } from "vue-draggable-plus";
import GroupMealPlanEntryDialog from "~/components/Domain/Household/GroupMealPlanEntryDialog.vue";
import MealPlanEntry from "~/components/Domain/Mealplan/MealPlanEntry.vue";
import { useUserApi } from "~/composables/api";
import type { MealsByDate, useMealplans } from "~/composables/use-group-mealplan";
import type { PlanEntryOut } from "~/lib/api/types/meal-plan";

const props = defineProps<{
  mealplans: MealsByDate[];
  actions: ReturnType<typeof useMealplans>["actions"];
}>();

const api = useUserApi();

// a week and the day it starts on share a date, so weeks get their own keys
function planKey(plan: MealsByDate) {
  return `${plan.endDate ? "week-" : ""}${plan.date.toString()}`;
}

// Local mutable meals object
const mealplansByDate = reactive<{ [key: string]: PlanEntryOut[] }>({});
watch(
  () => props.mealplans,
  (plans) => {
    for (const plan of plans) {
      mealplansByDate[planKey(plan)] = plan.meals ? [...plan.meals] : [];
    }
    // Remove any dates that no longer exist
    Object.keys(mealplansByDate).forEach((key) => {
      if (!plans.find(p => planKey(p) === key)) {
        mealplansByDate[key] = [];
      }
    });
  },
  { immediate: true, deep: true },
);

async function onMoveCallback(evt: SortableEvent) {
  // VueDraggable has already updated the source and destination arrays.
  const fromMealsByIndex = parseInt(evt.from.getAttribute("data-index") ?? "");
  const toMealsByIndex = parseInt(evt.to.getAttribute("data-index") ?? "");

  if (Number.isNaN(fromMealsByIndex) || Number.isNaN(toMealsByIndex)) return;

  const fromDay = props.mealplans[fromMealsByIndex];
  const toDay = props.mealplans[toMealsByIndex];
  if (!fromDay || !toDay) return;

  const affectedDays = fromMealsByIndex === toMealsByIndex ? [toDay] : [fromDay, toDay];
  const movedMeal = mealplansByDate[planKey(toDay)][evt.newIndex as number];
  if (!movedMeal) return;

  // keep the local entry in sync with the destination before saving both lists
  movedMeal.date = format(toDay.date, "yyyy-MM-dd");
  movedMeal.endDate = toDay.endDate ? format(toDay.endDate, "yyyy-MM-dd") : null;

  const orderedDays = affectedDays.map(day => ({
    date: format(day.date, "yyyy-MM-dd"),
    endDate: day.endDate ? format(day.endDate, "yyyy-MM-dd") : null,
    entryIds: mealplansByDate[planKey(day)].map(meal => meal.id),
  }));

  await props.actions.reorder(orderedDays);
}

// =====================================================
// Meal Entry Dialog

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

async function randomizeMeal(mealplan: PlanEntryOut) {
  if (!mealplan.entryType) {
    return;
  }

  // Create the new random entry first, so a failure here doesn't lose the current entry
  const { data: created } = await api.mealplans.setRandom({
    date: mealplan.date,
    endDate: mealplan.endDate,
    entryType: mealplan.entryType,
  });

  if (created) {
    await api.mealplans.deleteOne(mealplan.id);
    props.actions.refreshAll();
  }
}
</script>

<style scoped>
/* the drop area fills the card down to its footer, so a meal can be dropped anywhere on a day */
.mp-drop {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-height: 12px;
  padding-top: 6px;
}

/* on an empty day it lies over the "nothing planned yet" note */
.mp-drop--empty {
  position: absolute;
  inset: 0;
  z-index: 1;
}

:deep(.mp-drag-ghost) {
  opacity: 0.45;
  background: var(--sp-primary-soft);
}
</style>
