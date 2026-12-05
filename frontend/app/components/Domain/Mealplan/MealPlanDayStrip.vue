<template>
  <nav
    class="mp-strip"
    :aria-label="$t('meal-plan.jump-to-day')"
  >
    <ol
      ref="trackRef"
      class="mp-strip__track"
      :class="{ 'mp-strip__track--more-start': moreStart, 'mp-strip__track--more-end': moreEnd }"
      @scroll.passive="updateEdges"
    >
      <li
        v-for="day in days"
        :key="day.date.toISOString()"
      >
        <button
          type="button"
          class="mp-strip__chip"
          :class="{
            'mp-strip__chip--today': isSameDay(day.date, today),
            'mp-strip__chip--current': current === getDayKey(day.date),
            'mp-strip__chip--past': isPastDay(day.date),
          }"
          :aria-label="$t('meal-plan.day-chip-label', { day: `${weekday(day.date)}, ${monthDay(day.date)}`, count: day.count }, day.count)"
          :aria-current="isSameDay(day.date, today) ? 'date' : undefined"
          @click="jumpTo(day.date)"
        >
          <span class="mp-strip__letter">{{ weekdayLetter(day.date) }}</span>
          <span class="mp-strip__date">{{ day.date.getDate() }}</span>
          <span
            class="mp-strip__dot"
            :class="{ 'mp-strip__dot--on': day.count > 0 }"
          />
        </button>
      </li>
    </ol>
  </nav>
</template>

<script setup lang="ts">
/**
 * A sticky row of day chips for phones: the weekday letter, the date and a dot when something is
 * planned. Tapping a chip scrolls to that day's card; the chip for the day in view is highlighted.
 */
import { useMutationObserver, useResizeObserver } from "@vueuse/core";
import { isSameDay } from "date-fns";
import { getDayElementId, getDayKey, isPastDay, useMealPlanDateFormat } from "~/composables/use-mealplan-dates";

const props = defineProps<{
  days: { date: Date; count: number }[];
  /** The element that holds the day cards; when they are swapped for new ones, the strip follows the new ones */
  container?: HTMLElement | null;
}>();

const { weekday, weekdayLetter, monthDay } = useMealPlanDateFormat();
const today = new Date();
const trackRef = ref<HTMLElement | null>(null);
const current = ref<string>("");

function jumpTo(date: Date) {
  const el = document.getElementById(getDayElementId(date));
  if (!el) return;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  current.value = getDayKey(date);
}

// Highlight the day whose card is nearest the top of the screen
let observer: IntersectionObserver | null = null;
const visible = new Map<string, number>();
const observed = new Map<string, HTMLElement>();

function observe() {
  observer?.disconnect();
  visible.clear();
  observed.clear();
  if (typeof IntersectionObserver === "undefined") return;
  observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      const key = (entry.target as HTMLElement).id.replace("mealplan-day-", "");
      if (entry.isIntersecting) visible.set(key, entry.boundingClientRect.top);
      else visible.delete(key);
    }
    const first = [...visible.entries()].sort((a, b) => a[1] - b[1])[0];
    if (first) current.value = first[0];
  }, { rootMargin: "-140px 0px -45% 0px" });
  for (const day of props.days) {
    const el = document.getElementById(getDayElementId(day.date));
    if (el) {
      observer.observe(el);
      observed.set(getDayKey(day.date), el);
    }
  }
}

onMounted(() => nextTick(observe));
watch(() => props.days.map(d => getDayKey(d.date)).join(), () => nextTick(observe));

// Switching between viewing and editing the plan rebuilds the day cards for the same dates, so follow the new ones
useMutationObserver(() => props.container, () => {
  const replaced = props.days.some((day) => {
    const el = document.getElementById(getDayElementId(day.date));
    return (el ?? undefined) !== observed.get(getDayKey(day.date));
  });
  if (replaced) observe();
}, { childList: true, subtree: true });
onBeforeUnmount(() => observer?.disconnect());

// keep the highlighted chip in view when there are more days than fit and the strip scrolls sideways
watch(current, (key) => {
  const track = trackRef.value;
  const index = props.days.findIndex(d => getDayKey(d.date) === key);
  const chip = track?.children[index] as HTMLElement | undefined;
  if (!track || !chip) return;
  const left = chip.offsetLeft - track.offsetLeft;
  if (left < track.scrollLeft || left + chip.offsetWidth > track.scrollLeft + track.clientWidth) {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    track.scrollTo({ left: left - 24, behavior: reduce ? "auto" : "smooth" });
  }
});

// fade the edge where more days are hidden, so it's clear the strip scrolls
const moreStart = ref(false);
const moreEnd = ref(false);

function updateEdges() {
  const track = trackRef.value;
  if (!track) return;
  moreStart.value = track.scrollLeft > 2;
  moreEnd.value = track.scrollLeft + track.clientWidth < track.scrollWidth - 2;
}

useResizeObserver(trackRef, updateEdges);
watch(() => props.days.length, () => nextTick(updateEdges));
</script>

<style scoped>
.mp-strip {
  position: sticky;
  top: var(--sp-topbar-height);
  z-index: 3;
  margin: 0 calc(var(--sp-gutter) * -1);
  padding: 6px var(--sp-gutter) 8px;
  background: var(--sp-glass);
  -webkit-backdrop-filter: saturate(1.4) blur(14px);
  backdrop-filter: saturate(1.4) blur(14px);
  border-bottom: 1px solid var(--sp-line);
}

.mp-strip__track {
  display: flex;
  gap: 4px;
  margin: 0;
  padding: 2px;
  list-style: none;
  overflow-x: auto;
  scrollbar-width: none;
}

.mp-strip__track::-webkit-scrollbar {
  display: none;
}

.mp-strip__track--more-end {
  mask-image: linear-gradient(to right, black calc(100% - 28px), transparent);
}

.mp-strip__track--more-start {
  mask-image: linear-gradient(to right, transparent, black 28px);
}

.mp-strip__track--more-start.mp-strip__track--more-end {
  mask-image: linear-gradient(to right, transparent, black 28px, black calc(100% - 28px), transparent);
}

.mp-strip__track > li {
  flex: 1 0 44px;
}

.mp-strip__chip {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  width: 100%;
  min-height: 60px;
  padding: 6px 0 5px;
  border: 0;
  border-radius: 16px;
  background: transparent;
  color: var(--sp-ink);
  font: inherit;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    background-color var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

.mp-strip__chip:active {
  transform: scale(var(--sp-press-scale));
}

.mp-strip__chip:focus-visible {
  outline: none;
  box-shadow: var(--sp-focus-ring);
}

.mp-strip__letter {
  font-size: 0.8125rem;
  font-weight: 800;
  line-height: 1.2;
  color: var(--sp-ink-muted);
}

.mp-strip__date {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.2rem;
  line-height: 1.15;
}

.mp-strip__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-top: 2px;
  background: transparent;
}

.mp-strip__dot--on {
  background: var(--sp-primary);
}

.mp-strip__chip--past {
  color: var(--sp-ink-muted);
}

.mp-strip__chip--current {
  background: var(--sp-surface);
  box-shadow:
    0 0 0 1px var(--sp-line),
    var(--sp-shadow-sm);
}

.mp-strip__chip--today {
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  box-shadow: inset 0 0 0 2px var(--sp-primary);
}

.mp-strip__chip--today .mp-strip__letter {
  color: var(--sp-primary-ink);
}

.mp-strip__chip--today.mp-strip__chip--current {
  box-shadow:
    inset 0 0 0 2px var(--sp-primary),
    var(--sp-shadow-sm);
}
</style>
