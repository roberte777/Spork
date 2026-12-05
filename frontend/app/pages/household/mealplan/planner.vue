<template>
  <v-container class="mp-page">
    <RecipeDialogAddToShoppingList
      v-if="shoppingLists"
      v-model="shoppingListDialog"
      :recipes="weekRecipesWithScales"
      :shopping-lists="shoppingLists"
      @list-created="addShoppingList"
    />
    <GroupMealPlanCalendarDialog v-model="calendarDialog" />

    <header class="mp-head">
      <div class="mp-head__title">
        <span class="sp-eyebrow">{{ eyebrow }}</span>
        <h1 class="mp-head__range">
          {{ rangeTitle }}
        </h1>
        <BaseSquiggle
          :key="rangeTitle"
          :width="112"
          class="mp-head__squiggle"
        />
      </div>
      <div class="mp-head__actions">
        <v-btn
          v-if="!edit"
          color="primary"
          :prepend-icon="$globals.icons.calendarEdit"
          :to="{ name: TABS.edit, query: route.query }"
        >
          {{ $t("meal-plan.edit-plan") }}
        </v-btn>
        <v-btn
          v-else
          color="primary"
          :prepend-icon="$globals.icons.check"
          :to="{ name: TABS.view, query: route.query }"
        >
          {{ $t("meal-plan.done-editing") }}
        </v-btn>
        <BaseButtonGroup
          :buttons="[
            {
              icon: $globals.icons.dotsVertical,
              text: $t('meal-plan.planner-options'),
              event: 'three-dot',
              children: [
                {
                  icon: $globals.icons.cartCheck,
                  text: $t('meal-plan.add-all-to-list'),
                  event: 'add-to-list',
                  disabled: !hasRecipes,
                },
                {
                  icon: $globals.icons.calendar,
                  text: $t('meal-plan.calendar-feed'),
                  event: 'calendar-feed',
                },
                {
                  icon: $globals.icons.cog,
                  text: $t('meal-plan.planner-rules'),
                  event: 'settings',
                },
              ],
            },
          ]"
          @add-to-list="addAllToList"
          @settings="router.push('/household/mealplan/settings')"
          @calendar-feed="calendarDialog = true"
        />
      </div>
    </header>

    <!-- moving through the dates, picking dates, and weeks or days -->
    <div class="mp-toolbar">
      <div class="mp-nav">
        <v-btn
          :icon="$globals.icons.chevronLeft"
          variant="outlined"
          size="small"
          class="mp-nav__arrow"
          :aria-label="$t('meal-plan.show-earlier')"
          @click="() => changeWeek(-1)"
        />
        <v-btn
          variant="outlined"
          class="mp-nav__today"
          :aria-label="$t('meal-plan.jump-to-today-label')"
          @click="jumpToToday"
        >
          {{ $t("meal-plan.jump-to-today") }}
        </v-btn>
        <v-btn
          :icon="$globals.icons.chevronRight"
          variant="outlined"
          size="small"
          class="mp-nav__arrow"
          :aria-label="$t('meal-plan.show-later')"
          @click="() => changeWeek(1)"
        />
        <component
          :is="isDesktop ? VMenu : VBottomSheet"
          v-model="state.picker"
          :close-on-content-click="false"
          location="bottom start"
          min-width="auto"
        >
          <template #activator="{ props: pickerProps }">
            <v-btn
              v-bind="pickerProps"
              variant="text"
              class="mp-nav__pick"
              :prepend-icon="$globals.icons.calendar"
              :aria-label="$t('meal-plan.pick-dates')"
            >
              <span class="mp-nav__pick-text">{{ $t("meal-plan.pick-dates") }}</span>
            </v-btn>
          </template>
          <MealPlanRangePicker
            v-model:range="state.range"
            v-model:days-past="numberOfDaysPast"
            v-model:days="numberOfDays"
            v-model:weeks-past="numberOfWeeksPast"
            v-model:weeks="numberOfWeeks"
            :days-mode="isDaysMode"
            :first-day-of-week="firstDayOfWeek"
          />
        </component>
      </div>
      <v-btn-toggle
        v-model="mealPlanPreferences.mode"
        mandatory
        density="comfortable"
        class="mp-mode"
      >
        <v-btn value="weeks">
          {{ $t("meal-plan.weeks") }}
          <span
            v-if="hiddenWeekMealCount > 0"
            class="mp-mode__badge"
          >{{ hiddenWeekMealCount }}</span>
        </v-btn>
        <v-btn value="days">
          {{ $t("meal-plan.days") }}
        </v-btn>
      </v-btn-toggle>
    </div>

    <p
      v-if="hiddenWeekMealCount > 0"
      class="mp-hidden-note"
    >
      <v-icon
        :icon="$globals.icons.informationOutline"
        size="18"
      />
      {{ $t("meal-plan.week-meals-hidden", hiddenWeekMealCount) }}
    </p>

    <MealPlanDayStrip
      v-if="!isWideGrid"
      :days="stripDays"
      :container="planRef"
    />

    <div
      ref="planRef"
      class="mp-page__plan"
    >
      <NuxtPage
        :mealplans="plans"
        :actions="actions"
      />
    </div>
  </v-container>
</template>

<script setup lang="ts">
import { useElementSize } from "@vueuse/core";
import { addDays, addWeeks, differenceInCalendarDays, endOfDay, format, isSameDay, isValid, isWithinInterval, parseISO, startOfDay } from "date-fns";
import { VBottomSheet, VMenu } from "vuetify/components";
import GroupMealPlanCalendarDialog from "~/components/Domain/Household/GroupMealPlanCalendarDialog.vue";
import MealPlanDayStrip from "~/components/Domain/Mealplan/MealPlanDayStrip.vue";
import MealPlanRangePicker from "~/components/Domain/Mealplan/MealPlanRangePicker.vue";
import RecipeDialogAddToShoppingList from "~/components/Domain/Recipe/RecipeDialogAddToShoppingList.vue";
import { useAddToShoppingListDialog } from "~/composables/shopping-list-page/use-add-to-shopping-list-dialog";
import { useIsDesktopShell } from "~/composables/use-app-navigation";
import type { MealsByDate } from "~/composables/use-group-mealplan";
import { getScaledRecipes, getWeekRange, useMealplans } from "~/composables/use-group-mealplan";
import { useHouseholdSelf } from "~/composables/use-households";
import { getDayElementId, useMealPlanDateFormat } from "~/composables/use-mealplan-dates";
import { MEALPLAN_MULTI_COLUMN_MIN_WIDTH } from "~/lib/theme/breakpoints";
import { useUserMealPlanPreferences } from "~/composables/use-users/preferences";

definePageMeta({
  middleware: ["auth"],
});

const TABS = {
  view: "household-mealplan-planner-view",
  edit: "household-mealplan-planner-edit",
};

const route = useRoute();
const router = useRouter();
const i18n = useI18n();
const isDesktop = useIsDesktopShell();
// MealPlanLayout shows one column of days while the plan is narrower than MEALPLAN_MULTI_COLUMN_MIN_WIDTH (a
// container query on its width, which matches this element's), and that's where the day strip helps to get around
const planRef = ref<HTMLElement | null>(null);
const { width: viewportWidth } = useDisplay();
// before the plan is measured, the screen width is the closest guess
const { width: planWidth } = useElementSize(planRef, { width: viewportWidth.value, height: 0 });
const isWideGrid = computed(() => planWidth.value >= MEALPLAN_MULTI_COLUMN_MIN_WIDTH);
const dateFormat = useMealPlanDateFormat();
const { household, actions: householdActions } = useHouseholdSelf();
const { shoppingLists, open: shoppingListDialog, addAllToList, addShoppingList } = useAddToShoppingListDialog();
const calendarDialog = ref(false);

useSeoMeta({
  title: i18n.t("meal-plan.dinner-this-week"),
});

// useHouseholdSelf() caches data in a module-level singleton for the lifetime of the tab,
// so revisiting this page via client-side navigation can otherwise use a stale
// firstDayOfWeek value if household preferences were changed elsewhere (e.g. Admin
// Households panel) in the same session. Force a revalidation whenever this page is entered.
onMounted(() => {
  householdActions.refresh();
});

const mealPlanPreferences = useUserMealPlanPreferences();
const isDaysMode = computed(() => mealPlanPreferences.value.mode === "days");
const numberOfDaysPast = ref<number>(mealPlanPreferences.value.numberOfDaysPast || 0);
const numberOfDays = ref<number>(mealPlanPreferences.value.numberOfDays || 7);
watch(numberOfDaysPast, (val) => {
  mealPlanPreferences.value.numberOfDaysPast = Number(val);
});
watch(numberOfDays, (val) => {
  mealPlanPreferences.value.numberOfDays = Number(val);
});
const numberOfWeeksPast = ref<number>(mealPlanPreferences.value.numberOfWeeksPast || 0);
const numberOfWeeks = ref<number>(mealPlanPreferences.value.numberOfWeeks || 1);
watch(numberOfWeeksPast, (val) => {
  mealPlanPreferences.value.numberOfWeeksPast = Number(val);
});
watch(numberOfWeeks, (val) => {
  mealPlanPreferences.value.numberOfWeeks = Number(val);
});

// Force to /view if current route is /planner
if (route.path === "/household/mealplan/planner") {
  router.push({
    name: TABS.view,
    query: route.query,
  });
}

const edit = computed(() => {
  return route.path.startsWith("/household/mealplan/planner/edit");
});

function safeParseISO(date: string, fallback: Date | undefined = undefined) {
  try {
    const parsed = parseISO(date);
    return isValid(parsed) ? parsed : fallback;
  }
  catch {
    return fallback;
  }
}

// In weeks mode these are a day in the first and last week of the default range; `visibleRange` rounds them out to whole weeks
function defaultStartDate() {
  return isDaysMode.value
    ? addDays(new Date(), -numberOfDaysPast.value)
    : addWeeks(new Date(), -numberOfWeeksPast.value);
}

function defaultEndDate() {
  return isDaysMode.value
    ? addDays(new Date(), numberOfDays.value - 1)
    : addWeeks(new Date(), numberOfWeeks.value - 1);
}

// Initialize dates from query parameters or defaults
const initialStartDate = safeParseISO(route.query.start as string, defaultStartDate());
const initialEndDate = safeParseISO(route.query.end as string, defaultEndDate());

const state = ref({
  range: [initialStartDate, initialEndDate] as [Date, Date],
  start: initialStartDate,
  picker: false,
  end: initialEndDate,
});

const firstDayOfWeek = computed(() => {
  return household.value?.preferences?.firstDayOfWeek || 0;
});

function changeWeek(step: number) {
  const { start, end } = visibleRange.value;
  const stepSize = differenceInCalendarDays(end, start) + 1;
  state.value.range = [
    addDays(start, step * stepSize),
    addDays(end, step * stepSize),
  ];
}

watch(isDaysMode, () => {
  state.value.range = [defaultStartDate(), defaultEndDate()];
});

// In weeks mode the planner shows whole weeks, so the selected range is rounded out to the weeks it touches
const visibleRange = computed(() => {
  const sorted = [...state.value.range].sort((a, b) => a.getTime() - b.getTime());

  const start = sorted[0] ?? defaultStartDate();
  const end = sorted[sorted.length - 1] ?? defaultEndDate();

  if (isDaysMode.value) {
    return { start, end };
  }

  return {
    start: getWeekRange(start, firstDayOfWeek.value).start,
    end: getWeekRange(end, firstDayOfWeek.value).end,
  };
});

// Once a range is fully picked, show the whole weeks in the picker too. A half-picked range (one date)
// is left alone, so the picker can still take the second click.
watch(visibleRange, ({ start, end }) => {
  if (isDaysMode.value) return;

  const [first, last] = state.value.range;
  if (state.value.range.length === 2 && !(first && last && isSameDay(first, start) && isSameDay(last, end))) {
    state.value.range = [start, end];
  }
});

// Update query parameters when date range changes
watch(visibleRange, (newRange) => {
  // Keep current route name and params, just update the query
  router.replace({
    name: route.name || TABS.view,
    params: route.params,
    query: {
      ...route.query,
      start: format(newRange.start, "yyyy-MM-dd"),
      end: format(newRange.end, "yyyy-MM-dd"),
    },
  });
}, { immediate: true });

const { mealplans, actions } = useMealplans(visibleRange);

function filterMealByDate(date: Date) {
  if (!mealplans.value) return [];
  return mealplans.value.filter((meal) => {
    // week entries aren't planned for a specific day
    if (meal.endDate) return false;

    const mealDate = parseISO(meal.date);
    return isSameDay(mealDate, date);
  });
}

const days = computed(() => {
  const numDays
    = Math.floor((visibleRange.value.end.getTime() - visibleRange.value.start.getTime()) / (1000 * 60 * 60 * 24)) + 1;

  // Calculate absolute value
  if (numDays < 0) return [];

  return Array.from(Array(numDays).keys()).map(
    (i) => {
      const date = new Date(visibleRange.value.start.getTime());
      date.setDate(date.getDate() + i);
      return date;
    },
  );
});

const mealsByDate = computed(() => {
  return days.value.map((day) => {
    return { date: day, meals: filterMealByDate(day) };
  });
});

/**
 * The visible days grouped by week, each with that week's entries, so meals can be planned for any visible week.
 * Week entries are grouped by their own dates rather than the current weeks, so they still show up (as a week
 * without days) if the household's first day of the week has changed since they were planned.
 */
const mealsByWeek = computed(() => {
  const weeks = new Map<string, { week: MealsByDate; days: MealsByDate[] }>();
  const getWeek = (start: Date, end: Date) => {
    const key = format(start, "yyyy-MM-dd");
    if (!weeks.has(key)) {
      weeks.set(key, { week: { date: start, endDate: end, meals: [] }, days: [] });
    }
    return weeks.get(key)!;
  };

  for (const day of mealsByDate.value) {
    const { start, end } = getWeekRange(day.date, firstDayOfWeek.value);
    getWeek(start, end).days.push(day);
  }

  for (const meal of mealplans.value ?? []) {
    if (meal.endDate) {
      getWeek(parseISO(meal.date), parseISO(meal.endDate)).week.meals.push(meal);
    }
  }

  return [...weeks.values()].sort((a, b) => a.week.date.getTime() - b.week.date.getTime());
});

/**
 * Each week's days followed by the week itself, the order the planner pages lay them out in (the layout moves
 * the week to the top of its days on phones). Days mode leaves out the weeks.
 */
const plans = computed(() => isDaysMode.value
  ? mealsByDate.value
  : mealsByWeek.value.flatMap(({ week, days }) => [...days, week]));

const stripDays = computed(() => mealsByDate.value.map(({ date, meals }) => ({ date, count: meals.length })));

const showsToday = computed(() => isWithinInterval(new Date(), {
  start: startOfDay(visibleRange.value.start),
  end: endOfDay(visibleRange.value.end),
}));

/** A handwritten word for what's on screen: this week, next week, last week, coming up, or the month */
const eyebrow = computed(() => {
  const { start, end } = visibleRange.value;
  const thisWeek = getWeekRange(new Date(), firstDayOfWeek.value).start;
  if (!isDaysMode.value && differenceInCalendarDays(end, start) === 6) {
    if (isSameDay(start, thisWeek)) return i18n.t("meal-plan.eyebrow-this-week");
    if (isSameDay(start, addDays(thisWeek, 7))) return i18n.t("meal-plan.eyebrow-next-week");
    if (isSameDay(start, addDays(thisWeek, -7))) return i18n.t("meal-plan.eyebrow-last-week");
  }
  if (showsToday.value) return i18n.t("meal-plan.eyebrow-coming-up");
  return dateFormat.month(start).toLocaleLowerCase(i18n.locale.value);
});

const rangeTitle = computed(() => dateFormat.range(visibleRange.value.start, visibleRange.value.end));

/** Back to the default dates; if today is already on screen, scroll to it instead */
function jumpToToday() {
  if (showsToday.value) {
    const el = document.getElementById(getDayElementId(new Date()));
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    return;
  }
  state.value.range = [defaultStartDate(), defaultEndDate()];
}

/*
 * On phones the days are one long column, so when today is on screen the planner opens with today's card
 * just under the day strip instead of at the top of the week. It jumps straight there (no smooth scroll on
 * load), once the meals have loaded and after the router has done its own scroll-to-top for the navigation,
 * and only if the user hasn't started scrolling. The day strip picks up the new position by itself.
 */
const nuxtApp = useNuxtApp();
const routerSettled = ref(false);
const landedOnToday = ref(false);
let settleTimer: ReturnType<typeof setTimeout> | undefined;

const unhookLoadingEnd = nuxtApp.hooks.hookOnce("page:loading:end", () => {
  // the router scrolls to the top in the frame after this hook
  requestAnimationFrame(() => requestAnimationFrame(() => {
    routerSettled.value = true;
  }));
});

onMounted(() => {
  // a reload or a query-only change doesn't send the hook for this page
  settleTimer = setTimeout(() => {
    routerSettled.value = true;
  }, 500);
});

onBeforeUnmount(() => {
  clearTimeout(settleTimer);
  unhookLoadingEnd();
});

watch([routerSettled, mealplans, isWideGrid], async () => {
  if (landedOnToday.value || !routerSettled.value || !mealplans.value || isWideGrid.value || !showsToday.value) {
    return;
  }
  await nextTick();
  const el = document.getElementById(getDayElementId(new Date()));
  if (!el) return;
  landedOnToday.value = true;
  if (window.scrollY > 40) return;
  el.scrollIntoView({ behavior: "instant", block: "start" });
}, { flush: "post" });

const hiddenWeekMealCount = computed(() => isDaysMode.value
  ? (mealplans.value ?? []).filter(meal => meal.endDate).length
  : 0);

const allMeals = computed(() => plans.value.flatMap(({ meals }) => meals));

const hasRecipes = computed(() => {
  return allMeals.value.some(meal => meal.recipe);
});

const weekRecipesWithScales = computed(() => {
  return getScaledRecipes(allMeals.value);
});
</script>

<style scoped>
.mp-page {
  max-width: var(--sp-content-max);
  padding-bottom: 40px;
}

.mp-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px 16px;
  margin-top: 8px;
}

.mp-head__title {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
}

.mp-head__range {
  margin: 2px 0 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.75rem, 1.3rem + 1.6vw, 2.4rem);
  line-height: 1.1;
  letter-spacing: -0.02em;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.mp-head__squiggle {
  margin-top: 2px;
  color: var(--sp-primary);
}

.mp-head__actions {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 10px;
}

.mp-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px 16px;
  margin: 18px 0 12px;
}

.mp-nav {
  display: flex;
  align-items: center;
  gap: 6px;
}

.mp-nav__arrow.v-btn {
  width: 40px;
  height: 40px;
}

.mp-nav__today.v-btn {
  --v-btn-height: 40px;
  padding: 0 16px;
}

.mp-nav__arrow,
.mp-nav__today {
  border-color: var(--sp-line-strong);
  background: var(--sp-surface);
}

.mp-nav__pick.v-btn {
  --v-btn-height: 40px;
  color: var(--sp-ink-muted);
}

.mp-mode__badge {
  display: inline-grid;
  place-items: center;
  min-width: 20px;
  height: 20px;
  margin-inline-start: 6px;
  padding: 0 6px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-primary);
  color: rgb(var(--v-theme-on-primary));
  font-size: 0.8125rem;
  font-weight: 800;
}

.mp-hidden-note {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: -6px 0 18px;
  padding: 8px 14px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-info-soft);
  color: color-mix(in srgb, var(--sp-info) var(--sp-ink-mix), var(--sp-ink));
  font-size: 0.9375rem;
  font-weight: 600;
}

/* room above the first card for today's sticker, which sits on the card's top edge */
.mp-page__plan {
  margin-top: 4px;
  padding-top: 10px;
}

/* On phones the picker opens as a bottom sheet */
:global(.v-bottom-sheet .mp-range) {
  border-radius: var(--sp-radius-xl) var(--sp-radius-xl) 0 0;
}

@media (max-width: 599.98px) {
  .mp-head {
    flex-wrap: nowrap;
    align-items: flex-start;
    gap: 8px;
  }

  .mp-head__title {
    flex: 1 1 auto;
  }

  .mp-head__range {
    font-size: 1.6rem;
  }

  .mp-head__actions {
    flex: none;
    margin: 26px -8px 0 0;
    gap: 0;
  }

  .mp-head__actions .v-btn:not(.v-btn--icon) {
    --v-btn-height: 36px;
    padding: 0 14px;
    font-size: 0.875rem;
  }

  .mp-toolbar {
    margin: 14px 0 12px;
  }

  .mp-page__plan {
    padding-top: 16px;
  }

  .mp-nav {
    gap: 4px;
  }

  .mp-nav__today.v-btn {
    padding: 0 12px;
  }

  .mp-nav__pick-text {
    display: none;
  }

  .mp-nav__pick.v-btn {
    min-width: 44px;
    padding: 0 10px;
  }

  .mp-nav__pick :deep(.v-btn__prepend) {
    margin-inline: 0;
  }

  .mp-mode :deep(.v-btn) {
    padding: 0 12px;
  }
}
</style>
