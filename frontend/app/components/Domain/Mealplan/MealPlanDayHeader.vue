<template>
  <header
    class="mp-day-head"
    :class="{ 'mp-day-head--today': isCurrent && !endDate }"
  >
    <span
      v-if="endDate"
      class="sp-icon-tile mp-day-head__week-tile"
      aria-hidden="true"
    >
      <BaseDoodle
        name="calendar"
        :size="30"
        tint="none"
      />
    </span>
    <span
      v-else
      class="mp-day-head__leaf"
      aria-hidden="true"
    >
      <span class="mp-day-head__leaf-month">{{ monthShort(day) }}</span>
      <span class="mp-day-head__leaf-day">{{ day.getDate() }}</span>
    </span>

    <div class="mp-day-head__text">
      <span
        v-if="endDate"
        class="sp-hand mp-day-head__hint"
      >{{ weekLabel || $t("meal-plan.any-day-this-week") }}</span>
      <h3 class="mp-day-head__title">
        <template v-if="endDate">
          {{ $t("meal-plan.whole-week") }}
        </template>
        <template v-else>
          {{ weekday(day) }}
          <span class="d-sr-only">, {{ monthDay(day) }}</span>
        </template>
      </h3>
    </div>

    <span
      v-if="isCurrent && !endDate"
      class="sp-hand mp-day-head__today"
    >{{ $t("meal-plan.today") }}</span>

    <div class="mp-day-head__actions">
      <slot />
    </div>
  </header>
</template>

<script setup lang="ts">
import { endOfDay, isSameDay, isWithinInterval, startOfDay } from "date-fns";
import { useMealPlanDateFormat } from "~/composables/use-mealplan-dates";

interface Props {
  day: Date;
  /** Set for a week, whose meals aren't planned for a specific day */
  endDate?: Date | null;
  /** Handwritten line above a week's title ("Week of Nov 29"); defaults to "any day this week" */
  weekLabel?: string;
};
const props = withDefaults(defineProps<Props>(), {
  endDate: null,
  weekLabel: "",
});

const { weekday, monthShort, monthDay } = useMealPlanDateFormat();

const isCurrent = computed(() => {
  const today = new Date();
  return props.endDate
    ? isWithinInterval(today, { start: startOfDay(props.day), end: endOfDay(props.endDate) })
    : isSameDay(props.day, today);
});
</script>

<style scoped>
.mp-day-head {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 64px;
  padding: 12px 8px 10px 14px;
  border-bottom: 1px dashed var(--sp-line-strong);
  border-radius: calc(var(--sp-radius-lg) - 1px) calc(var(--sp-radius-lg) - 1px) 0 0;
}

.mp-day-head--today {
  background: color-mix(in srgb, var(--sp-primary-soft) 70%, transparent);
  border-bottom-color: color-mix(in srgb, var(--sp-primary) 30%, transparent);
}

/* A tear-off calendar leaf: the month on a rose band over the day number */
.mp-day-head__leaf {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  width: 44px;
  overflow: hidden;
  border-radius: 12px;
  background: var(--sp-surface);
  box-shadow:
    0 0 0 1px var(--sp-line),
    var(--sp-shadow-xs);
  text-align: center;
  transform: rotate(-3deg);
}

.mp-day-head__leaf-month {
  padding: 2px 0 1px;
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  font-size: 0.8125rem;
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: 0.02em;
}

.mp-day-head__leaf-day {
  padding: 1px 0 3px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.25rem;
  line-height: 1.15;
  color: var(--sp-ink);
}

.mp-day-head--today .mp-day-head__leaf-month {
  background: var(--sp-primary);
  color: rgb(var(--v-theme-on-primary));
}

.mp-day-head__week-tile {
  width: 44px;
  height: 44px;
  color: var(--sp-ink);
}

.mp-day-head__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.mp-day-head__hint {
  font-size: 1.15rem;
  line-height: 1;
  color: var(--sp-primary);
  transform: rotate(-1.5deg);
  transform-origin: left bottom;
  white-space: nowrap;
}

.mp-day-head__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.2rem;
  line-height: 1.2;
  letter-spacing: -0.01em;
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* slapped onto the top edge of the card */
.mp-day-head__today {
  position: absolute;
  top: -13px;
  right: 50px;
  z-index: 1;
  padding: 0 11px 2px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-primary);
  color: rgb(var(--v-theme-on-primary));
  font-size: 1.2rem;
  line-height: 1.35;
  transform: rotate(4deg);
  box-shadow:
    0 0 0 2px var(--sp-surface),
    var(--sp-shadow-sm);
  animation: mp-sticker-slap var(--sp-dur-slow) var(--sp-ease-pop) 300ms both;
}

.mp-day-head__actions {
  flex: none;
  margin-inline-start: auto;
  display: flex;
  align-items: center;
}

@keyframes mp-sticker-slap {
  from {
    opacity: 0;
    transform: rotate(14deg) scale(1.5);
  }
  to {
    opacity: 1;
    transform: rotate(4deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .mp-day-head__today {
    animation: sp-fade-in var(--sp-dur) var(--sp-ease-out) both;
  }
}
</style>
