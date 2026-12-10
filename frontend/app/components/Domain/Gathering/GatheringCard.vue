<template>
  <article
    class="gt-card sp-lift"
    :class="{ 'gt-card--past': gathering.isPast }"
  >
    <div
      class="gt-card__date sp-icon-tile"
      :class="gathering.isPast ? '' : 'sp-icon-tile--caramel'"
      aria-hidden="true"
    >
      <span class="gt-card__month">{{ month }}</span>
      <span class="gt-card__day">{{ day }}</span>
    </div>
    <div class="gt-card__body">
      <h3 class="gt-card__name">
        <NuxtLink
          :to="`/g/${groupSlug}/gatherings/${gathering.id}`"
          class="gt-card__link"
        >
          {{ gathering.name }}
        </NuxtLink>
      </h3>
      <p class="gt-card__when">
        {{ when.date }}<template v-if="when.time">
          · {{ when.timeZoneLabel ? $t("gathering.timezone-label", { time: when.time, zone: when.timeZoneLabel }) : when.time }}
        </template>
      </p>
      <p
        v-if="gathering.location"
        class="gt-card__where"
      >
        {{ gathering.location }}
      </p>
      <p class="gt-card__meta">
        <span>{{ $t("gathering.item-count", gathering.itemCount) }}</span>
        <span
          v-if="gathering.unclaimedCount"
          class="sp-sticker sp-sticker--lavender"
        >
          {{ $t("gathering.unclaimed-count", { count: gathering.unclaimedCount }) }}
        </span>
        <span
          v-if="gathering.audience === 'group'"
          class="sp-sticker sp-sticker--matcha"
        >
          {{ $t("gathering.whole-group-sticker") }}
        </span>
        <span v-if="gathering.householdId !== currentHouseholdId">
          {{ $t("gathering.hosted-by", { household: gathering.household.name }) }}
        </span>
      </p>
    </div>
  </article>
</template>

<script setup lang="ts">
import { formatGatheringWhen } from "~/composables/use-gatherings";
import type { GatheringSummary } from "~/lib/api/types/household";

const props = defineProps<{
  gathering: GatheringSummary;
  groupSlug: string;
  currentHouseholdId: string;
}>();

const i18n = useI18n();

const when = computed(() => formatGatheringWhen(props.gathering, i18n.locale.value));

const calendarDate = computed(() => {
  const [year, month, day] = props.gathering.date.split("-").map(Number);
  return new Date(Date.UTC(year!, month! - 1, day!));
});
const month = computed(() =>
  new Intl.DateTimeFormat(i18n.locale.value, { month: "short", timeZone: "UTC" }).format(calendarDate.value),
);
const day = computed(() => calendarDate.value.getUTCDate());
</script>

<style scoped>
.gt-card {
  position: relative;
  display: flex;
  gap: 16px;
  padding: 16px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  box-shadow:
    inset 0 0 0 1px var(--sp-line),
    var(--sp-shadow-sm);
}

.gt-card:has(.gt-card__link:focus-visible) {
  outline: 2.5px solid var(--sp-primary);
  outline-offset: 3px;
}

.gt-card__date {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  line-height: 1;
}

.gt-card__month {
  font-size: 0.8125rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.gt-card__day {
  margin-top: 2px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-size: 1.6rem;
  font-weight: 600;
}

.gt-card__body {
  min-width: 0;
}

.gt-card__name {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.3rem;
  line-height: 1.2;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

.gt-card__link {
  color: inherit;
  text-decoration: none;
  outline: none;
}

/* The whole card is the link's hit area */
.gt-card__link::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
}

.gt-card__when,
.gt-card__where {
  margin: 4px 0 0;
  color: var(--sp-ink);
  font-size: 0.9375rem;
}

.gt-card__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  margin: 8px 0 0;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.gt-card--past .gt-card__name {
  color: var(--sp-ink-muted);
}
</style>
