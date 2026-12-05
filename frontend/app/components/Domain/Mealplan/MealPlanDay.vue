<template>
  <RecipeDialogAddToShoppingList
    v-model="shoppingListDialog"
    :recipes="recipes"
    :shopping-lists="shoppingLists"
    @list-created="addShoppingList"
  />
  <GroupMealPlanEntryDialog
    v-model="dialog.open"
    :entry="dialog.entry"
    :date="dialog.date"
    :end-date="endDate"
    :initial-mode="dialog.mode"
    @create="actions.createOne($event)"
    @update="actions.updateOne($event)"
  />
  <section
    class="mp-day"
    :class="{
      'mp-day--today': isToday,
      'mp-day--past': isPast,
      'mp-day--week': !!endDate,
      'mp-day--empty': empty,
    }"
    :aria-label="dayLabel"
  >
    <MealPlanDayHeader
      :day="day"
      :end-date="endDate"
      :week-label="weekLabel"
    >
      <BaseButtonGroup
        v-bind="bindings"
        :buttons="[{
          icon: $globals.icons.dotsVertical,
          event: 'day-menu',
          text: $t('meal-plan.day-options', { day: dayLabel }),
          children: [
            {
              text: endDate ? $t('meal-plan.add-week-to-list') : $t('meal-plan.add-day-to-list'),
              icon: $globals.icons.cartCheck,
              event: 'shopping-list',
              loading: addAllLoading,
              disabled: !props.recipes.length,
            },
            ...commonButtons,
            ...randomMenu,
          ],
        }]"
      />
    </MealPlanDayHeader>

    <div class="mp-day__body">
      <slot />
      <div
        v-if="empty"
        class="mp-day__empty"
      >
        <BaseDoodle
          :name="endDate ? 'pot' : 'plate'"
          :size="40"
          tint="none"
          class="mp-day__empty-doodle"
        />
        <p class="sp-hand mp-day__empty-text">
          {{ $t("meal-plan.nothing-planned-yet") }}
        </p>
      </div>
    </div>

    <footer class="mp-day__foot">
      <v-btn
        :variant="empty ? 'tonal' : 'text'"
        color="primary"
        size="small"
        :prepend-icon="$globals.icons.createAlt"
        :aria-label="$t('meal-plan.add-to-day', { day: dayLabel })"
        @click="openDialog('recipe')"
      >
        {{ $t("general.add") }}
      </v-btn>
      <template v-if="inlineActions">
        <v-btn
          variant="text"
          size="small"
          :prepend-icon="$globals.icons.noteTextOutline"
          :aria-label="$t('meal-plan.add-note-to-day', { day: dayLabel })"
          @click="openDialog('note')"
        >
          {{ $t("meal-plan.add-note") }}
        </v-btn>
        <v-menu location="bottom start">
          <template #activator="{ props: randomProps }">
            <v-btn
              variant="text"
              size="small"
              :prepend-icon="$globals.icons.diceMultiple"
              :append-icon="$globals.icons.chevronDown"
              :aria-label="$t('meal-plan.random-meal-for-day', { day: dayLabel })"
              v-bind="randomProps"
            >
              {{ $t("meal-plan.random") }}
            </v-btn>
          </template>
          <v-list density="compact">
            <v-list-item
              v-for="option in planTypeOptions"
              :key="option.value"
              @click="randomMeal(day, option.value)"
            >
              <MealPlanTypeSticker
                :type="option.value"
                class="mp-day__random-sticker"
              />
            </v-list-item>
          </v-list>
        </v-menu>
      </template>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { format, isSameDay } from "date-fns";
import MealPlanDayHeader from "./MealPlanDayHeader.vue";
import MealPlanTypeSticker from "./MealPlanTypeSticker.vue";
import GroupMealPlanEntryDialog from "~/components/Domain/Household/GroupMealPlanEntryDialog.vue";
import RecipeDialogAddToShoppingList from "~/components/Domain/Recipe/RecipeDialogAddToShoppingList.vue";
import { useUserApi } from "~/composables/api";
import { useAddToShoppingListDialog } from "~/composables/shopping-list-page/use-add-to-shopping-list-dialog";
import type { ScaledRecipe, useMealplans } from "~/composables/use-group-mealplan";
import { usePlanTypeOptions } from "~/composables/use-group-mealplan";
import { isPastDay, useMealPlanDateFormat } from "~/composables/use-mealplan-dates";
import type { PlanEntryType, PlanEntryOut } from "~/lib/api/types/meal-plan";

interface Props {
  recipes?: ScaledRecipe[];
  day: Date;
  /** Set for a week, whose meals aren't planned for a specific day */
  endDate?: Date | null;
  actions: ReturnType<typeof useMealplans>["actions"];
  /** Edit mode: adds the note and random-meal buttons to the footer */
  inlineActions?: boolean;
  /** Nothing is planned for this day */
  empty?: boolean;
  /** Handwritten line above a week's title */
  weekLabel?: string;
}

const { open: shoppingListDialog, shoppingLists, addAllLoading, addAllToList, addShoppingList } = useAddToShoppingListDialog();
const { $globals } = useNuxtApp();
const i18n = useI18n();
const api = useUserApi();
const planTypeOptions = usePlanTypeOptions();
const { weekday, monthDay, range } = useMealPlanDateFormat();

const props = withDefaults(defineProps<Props>(), {
  recipes: () => [],
  endDate: null,
  inlineActions: false,
  empty: false,
  weekLabel: "",
});

const isToday = computed(() => !props.endDate && isSameDay(props.day, new Date()));
const isPast = computed(() => !props.endDate && isPastDay(props.day));
const dayLabel = computed(() => props.endDate
  ? `${i18n.t("meal-plan.whole-week")}, ${range(props.day, props.endDate)}`
  : `${weekday(props.day)}, ${monthDay(props.day)}`);

const commonButtons = [
  {
    icon: $globals.icons.createAlt,
    text: i18n.t("general.new"),
    event: "create",
  },
  {
    icon: $globals.icons.potSteam,
    text: i18n.t("meal-plan.random-dinner"),
    event: "randomDinner",
  },
  {
    icon: $globals.icons.bowlMixOutline,
    text: i18n.t("meal-plan.random-side"),
    event: "randomSide",
  },
];
const randomMenu = [
  {
    icon: $globals.icons.diceMultiple,
    text: i18n.t("meal-plan.random-meal"),
    event: "random",
    children: [
      { icon: $globals.icons.diceMultiple, text: i18n.t("meal-plan.breakfast"), event: "randomBreakfast" },
      { icon: $globals.icons.diceMultiple, text: i18n.t("meal-plan.lunch"), event: "randomLunch" },
      { icon: $globals.icons.diceMultiple, text: i18n.t("meal-plan.side"), event: "randomSide" },
      { icon: $globals.icons.diceMultiple, text: i18n.t("meal-plan.snack"), event: "randomSnack" },
      { icon: $globals.icons.diceMultiple, text: i18n.t("meal-plan.drink"), event: "randomDrink" },
      { icon: $globals.icons.diceMultiple, text: i18n.t("meal-plan.dessert"), event: "randomDessert" },
    ],
  },
];

async function randomMeal(date: Date, type: PlanEntryType) {
  const { data } = await api.mealplans.setRandom({
    date: format(date, "yyyy-MM-dd"),
    endDate: props.endDate ? format(props.endDate, "yyyy-MM-dd") : null,
    entryType: type,
  });

  if (data) {
    props.actions.refreshAll();
  }
}

const dialog = reactive({
  open: false,
  entry: null as PlanEntryOut | null,
  date: null as Date | null,
  mode: "recipe" as "recipe" | "note",
});

function openDialog(mode: "recipe" | "note" = "recipe") {
  dialog.entry = null;
  dialog.date = props.day;
  dialog.mode = mode;
  dialog.open = true;
}

const bindings = {
  onCreate: () => openDialog("recipe"),
  onRandomBreakfast: () => randomMeal(props.day, "breakfast"),
  onRandomLunch: () => randomMeal(props.day, "lunch"),
  onRandomDinner: () => randomMeal(props.day, "dinner"),
  onRandomSide: () => randomMeal(props.day, "side"),
  onRandomSnack: () => randomMeal(props.day, "snack"),
  onRandomDrink: () => randomMeal(props.day, "drink"),
  onRandomDessert: () => randomMeal(props.day, "dessert"),
  onShoppingList: addAllToList,
};
</script>

<style scoped>
.mp-day {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-lg);
  box-shadow: var(--sp-shadow-sm);
  transition:
    box-shadow var(--sp-dur) var(--sp-ease-out),
    opacity var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .mp-day:hover {
    box-shadow: var(--sp-shadow-md);
  }
}

/* Today: a rose ring around the card */
.mp-day--today {
  border-color: transparent;
  box-shadow:
    0 0 0 2px var(--sp-primary),
    var(--sp-shadow-md);
}

@media (hover: hover) {
  .mp-day--today:hover {
    box-shadow:
      0 0 0 2px var(--sp-primary),
      var(--sp-shadow-lg);
  }
}

/* Days that are over sit back a little, and come forward again when used */
.mp-day--past {
  background: color-mix(in srgb, var(--sp-surface) 72%, transparent);
  box-shadow: none;
}

/* only pictures and the calendar leaf fade, so the text keeps its contrast */
.mp-day--past :deep(:is(.mp-entry__thumb, .mp-day-head__leaf)) {
  opacity: 0.68;
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.mp-day--past :deep(.mp-day-head__title) {
  color: var(--sp-ink-muted);
}

.mp-day--past:is(:hover, :focus-within) :deep(:is(.mp-entry__thumb, .mp-day-head__leaf)) {
  opacity: 1;
}

/* The whole-week card is a dashed, foam-coloured note rather than a day */
.mp-day--week {
  background: color-mix(in srgb, var(--sp-foam) 70%, transparent);
  border: 2px dashed var(--sp-line-strong);
  box-shadow: none;
}

.mp-day__body {
  position: relative;
  container: mp-day / inline-size;
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  padding: 6px 14px 4px;
}

.mp-day__empty {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  min-height: 92px;
  padding: 12px 0 4px;
  color: var(--sp-ink-faint);
  text-align: center;
}

/* an empty whole-week card stays a slim note */
.mp-day--week .mp-day__empty {
  justify-content: flex-start;
  min-height: 0;
  padding: 6px 0 0;
}

@media (max-width: 599.98px) {
  .mp-day__empty {
    min-height: 64px;
    padding-top: 6px;
  }
}

.mp-day--week .mp-day__empty-doodle {
  display: none;
}

.mp-day__empty-doodle {
  color: var(--sp-ink-muted);
  opacity: 0.6;
}

.mp-day__empty-text {
  color: var(--sp-ink-muted);
  font-size: 1.35rem;
  transform: rotate(-2deg);
}

.mp-day__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0;
  padding: 4px 6px 10px;
}

.mp-day__foot .v-btn {
  padding: 0 8px;
}

.mp-day__foot .v-btn :deep(.v-btn__prepend) {
  margin-inline-end: 4px;
}

.mp-day__foot .v-btn :deep(.v-btn__append) {
  margin-inline-start: 2px;
}

.mp-day__random-sticker {
  margin: 2px 0;
}
</style>
