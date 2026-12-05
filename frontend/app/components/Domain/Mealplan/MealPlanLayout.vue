<template>
  <div class="mp-layout">
    <div class="mp-layout__grid">
      <template
        v-for="cell in cells"
        :key="cell.key"
      >
        <h2
          v-if="cell.kind === 'divider'"
          class="mp-layout__divider"
          :style="cell.style"
        >
          <span class="sp-hand">{{ cell.label }}</span>
        </h2>
        <div
          v-else
          :id="cell.id"
          class="mp-layout__cell sp-stagger-item"
          :class="{ 'mp-layout__cell--week': cell.plan.endDate }"
          :style="cell.style"
        >
          <slot v-bind="{ plan: cell.plan, index: cell.index, day: getDay(cell.plan) }" />
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { getScaledRecipes } from "~/composables/use-group-mealplan";
import type { DaySection, Days, MealsByDate } from "~/composables/use-group-mealplan";
import { useGlobalI18n } from "~/composables/use-global-i18n";
import { getDayElementId, useMealPlanDateFormat } from "~/composables/use-mealplan-dates";

const props = defineProps<{
  mealplans: MealsByDate[];
}>();
const i18n = useGlobalI18n();
const { monthDay } = useMealPlanDateFormat();

type Cell
  = | { kind: "divider"; key: string; label: string; style: Record<string, string | number> }
    | { kind: "plan"; key: string; id?: string; plan: MealsByDate; index: number; style: Record<string, string | number> };

/**
 * Lays the plans out as a grid of cards. In weeks mode the planner passes each week's days followed by the
 * week itself, so the whole-week card comes after the seven days (the 8th slot of a four-column grid). In one
 * column (phones) the whole-week card moves to the top of its days instead. With more than one week on
 * screen, each week gets a heading.
 *
 * Each week takes a block of 100 `order` values: its heading, then (in one column) its whole-week card, then
 * its days by their place in the week, then (in more columns) its whole-week card. The entrance stagger
 * follows the same visual order in each layout, so the cards fade in top to bottom.
 */
const cells = computed<Cell[]>(() => {
  const weekCount = props.mealplans.filter(plan => plan.endDate).length;
  const result: Cell[] = [];
  let week = 0;
  let dayInWeek = 0;
  let needsDivider = weekCount > 1;

  props.mealplans.forEach((plan, index) => {
    const base = week * 100;
    if (needsDivider) {
      const weekPlan = props.mealplans.slice(index).find(p => p.endDate);
      if (weekPlan) {
        result.push({
          kind: "divider",
          key: `divider-${index}`,
          label: i18n.t("meal-plan.week-of", { date: monthDay(weekPlan.date) }),
          style: { "--mp-order": base },
        });
      }
      needsDivider = false;
    }

    if (plan.endDate) {
      result.push({
        kind: "plan",
        key: `week-${plan.date.toISOString()}`,
        plan,
        index,
        style: { "--mp-order": base + 99, "--mp-order-one-column": base + 1 },
      });
      week += 1;
      dayInWeek = 0;
      needsDivider = weekCount > 1;
    }
    else {
      result.push({
        kind: "plan",
        key: `day-${plan.date.toISOString()}`,
        id: getDayElementId(plan.date),
        plan,
        index,
        style: { "--mp-order": base + 2 + dayInWeek++ },
      });
    }
  });

  // stagger indexes in on-screen order: the plans' own order in more columns, the week card first in one
  const plans = result.filter(cell => cell.kind === "plan");
  plans.forEach((cell, i) => {
    cell.style["--mp-i"] = i;
  });
  const oneColumnOrder = (cell: Cell) => Number(cell.style["--mp-order-one-column"] ?? cell.style["--mp-order"]);
  [...plans].sort((a, b) => oneColumnOrder(a) - oneColumnOrder(b)).forEach((cell, i) => {
    cell.style["--mp-i-one-column"] = i;
  });

  return result;
});

function getDay(day: MealsByDate): Days {
  // Group only adjacent types so headings never change the saved meal order.
  const sections: DaySection[] = [];
  for (const meal of day.meals) {
    const last = sections.at(-1);
    if (last && last.meals[0].entryType === meal.entryType) {
      last.meals.push(meal);
    }
    else {
      sections.push({ title: i18n.t("meal-plan." + meal.entryType), meals: [meal] });
    }
  }
  return {
    date: day.date,
    endDate: day.endDate,
    sections,
    recipes: getScaledRecipes(day.meals),
  };
}
</script>

<style scoped>
.mp-layout {
  container-type: inline-size;
}

.mp-layout__grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
}

.mp-layout__cell,
.mp-layout__divider {
  min-width: 0;
  order: var(--mp-order, 0);
}

/* in one column the whole-week card leads its days */
.mp-layout__cell--week {
  order: var(--mp-order-one-column, 0);
}

.mp-layout__cell {
  --i: var(--mp-i-one-column, 0);
  /* clear the top bar and the day strip when a day is scrolled to */
  scroll-margin-top: calc(var(--sp-topbar-height) + 116px);
}

.mp-layout__divider {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 12px 0 -4px;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.5rem;
  color: var(--sp-primary);
}

.mp-layout__divider:first-child {
  margin-top: 0;
}

.mp-layout__divider::after {
  content: "";
  flex: 1 1 auto;
  border-top: 2px dashed var(--sp-line-strong);
}

/* 600px is MEALPLAN_MULTI_COLUMN_MIN_WIDTH in ~/lib/theme/breakpoints (CSS can't read it); change both together */
@container (min-width: 600px) {
  .mp-layout__grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .mp-layout__cell {
    --i: var(--mp-i, 0);
  }

  .mp-layout__cell--week {
    order: var(--mp-order, 0);
  }
}

@container (min-width: 760px) {
  .mp-layout__grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@container (min-width: 920px) {
  .mp-layout__grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
</style>
