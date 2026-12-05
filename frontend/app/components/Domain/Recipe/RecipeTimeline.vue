<template>
  <div class="sp-journal-wrap">
    <div class="sp-journal-bar">
      <!-- Filters -->
      <v-menu
        location="bottom end"
        :close-on-content-click="false"
      >
        <template #activator="{ props: activatorProps }">
          <v-btn
            variant="outlined"
            class="sp-journal-bar__filter"
            v-bind="activatorProps"
            :prepend-icon="$globals.icons.filter"
          >
            {{ $t("general.filter") }}
            <span
              v-if="filterBadgeCount > 0"
              class="sp-journal-bar__badge"
              :aria-label="$t('recipe.timeline-hidden-types', { count: filterBadgeCount }, filterBadgeCount)"
            >{{ filterBadgeCount }}</span>
          </v-btn>
        </template>
        <v-card>
          <v-list>
            <v-list-item
              :prepend-icon="preferences.orderDirection === 'asc' ? $globals.icons.sortCalendarDescending : $globals.icons.sortCalendarAscending"
              :title="preferences.orderDirection === 'asc' ? $t('general.sort-descending') : $t('general.sort-ascending')"
              @click="reverseSort"
            />
            <v-divider class="my-1" />
            <v-list-item
              v-for="option, idx in eventTypeFilterState"
              :key="idx"
              :active="option.checked"
              :color="option.checked ? 'primary' : undefined"
              @click="toggleEventTypeOption(option.value)"
            >
              <template #prepend>
                <v-icon>
                  {{ option.icon }}
                </v-icon>
              </template>
              <v-list-item-title>
                {{ option.label }}
              </v-list-item-title>
              <template #append>
                <v-icon
                  v-if="option.checked"
                  size="small"
                  :icon="$globals.icons.check"
                />
              </template>
            </v-list-item>
          </v-list>
        </v-card>
      </v-menu>
    </div>
    <div
      v-if="timelineEvents.length"
      id="timeline-container"
      class="sp-journal"
      :style="maxHeight ? `max-height: ${maxHeight}; overflow-y: auto;` : ''"
    >
      <section
        v-for="(day, dayIndex) in days"
        :key="day.key"
        class="sp-journal__day"
        :style="{ '--i': Math.min(dayIndex, 8) }"
      >
        <h3 class="sp-journal__date">
          <span
            class="sp-journal__date-dot"
            aria-hidden="true"
          />
          {{ day.label }}
        </h3>
        <ol class="sp-journal__events">
          <RecipeTimelineItem
            v-for="entry in day.entries"
            :key="entry.event.id"
            :event="entry.event"
            :recipe="recipes.get(entry.event.recipeId)"
            :show-recipe-cards="showRecipeCards"
            @update="updateTimelineEvent(entry.index, $event)"
            @delete="deleteTimelineEvent(entry.index)"
          />
        </ol>
      </section>
    </div>
    <BaseEmptyState
      v-else-if="!loading"
      doodle="book"
      tint="caramel"
      :title="$t('recipe.timeline-empty')"
      :message="$t('recipe.timeline-empty-message')"
    />
    <AppLoader
      v-if="loading"
      :small="timelineEvents.length > 0"
      :loading="loading"
      :waiting-text="$t('general.loading-events')"
    />
  </div>
</template>

<script setup lang="ts">
import { useThrottleFn, whenever } from "@vueuse/core";
import RecipeTimelineItem from "./RecipeTimelineItem.vue";
import type { TimelineEventEdit } from "./RecipeTimelineContextMenu.vue";
import { useTimelinePreferences } from "~/composables/use-users/preferences";
import { useTimelineEventTypes } from "~/composables/recipes/use-recipe-timeline-events";
import { alert } from "~/composables/use-toast";
import { useUserApi } from "~/composables/api";
import type { RecipeSummary, RecipeTimelineEventOut, TimelineEventType } from "~/lib/api/types/recipe";

interface Props {
  modelValue?: boolean;
  queryFilter: string;
  maxHeight?: number | string;
  showRecipeCards?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  modelValue: false,
  maxHeight: undefined,
  showRecipeCards: false,
});

const api = useUserApi();
const i18n = useI18n();
const preferences = useTimelinePreferences();
const { eventTypeOptions } = useTimelineEventTypes();
const loading = ref(true);
const ready = ref(false);

const page = ref(1);
const perPage = 32;
const hasMore = ref(true);

const timelineEvents = ref([] as RecipeTimelineEventOut[]);
const recipes = new Map<string, RecipeSummary>();
const filterBadgeCount = computed(() => eventTypeOptions.value.length - preferences.value.types.length);
const eventTypeFilterState = computed(() => {
  return eventTypeOptions.value.map((option) => {
    return {
      ...option,
      checked: preferences.value.types.includes(option.value),
    };
  });
});
const screenBuffer = 4;

// The journal groups entries by day, with a handwritten date above each day
const dayKeyFormat = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", day: "2-digit" });
const days = computed(() => {
  const groups: { key: string; label: string; entries: { event: RecipeTimelineEventOut; index: number }[] }[] = [];
  timelineEvents.value.forEach((event, index) => {
    const date = event.timestamp ? new Date(event.timestamp) : null;
    const key = date ? dayKeyFormat.format(date) : "undated";
    let group = groups.at(-1);
    if (!group || group.key !== key) {
      group = { key, label: date ? dayLabel(date) : "", entries: [] };
      groups.push(group);
    }
    group.entries.push({ event, index });
  });
  return groups;
});

function dayLabel(date: Date) {
  const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const diffDays = Math.round((startOfDay(date) - startOfDay(new Date())) / 86_400_000);
  if (diffDays === 0 || diffDays === -1) {
    return new Intl.RelativeTimeFormat(i18n.locale.value, { numeric: "auto" }).format(diffDays, "day");
  }
  const sameYear = date.getFullYear() === new Date().getFullYear();
  return new Intl.DateTimeFormat(i18n.locale.value, {
    weekday: "long",
    month: "short",
    day: "numeric",
    year: sameYear ? undefined : "numeric",
  }).format(date);
}

whenever(
  () => props.modelValue,
  () => {
    initializeTimelineEvents();
  },
);

// Preferences
function reverseSort() {
  if (loading.value) {
    return;
  }

  preferences.value.orderDirection = preferences.value.orderDirection === "asc" ? "desc" : "asc";
  initializeTimelineEvents();
}

function toggleEventTypeOption(option: TimelineEventType) {
  if (loading.value) {
    return;
  }

  const index = preferences.value.types.indexOf(option);
  if (index === -1) {
    preferences.value.types.push(option);
  }
  else {
    preferences.value.types.splice(index, 1);
  }

  initializeTimelineEvents();
}

// Timeline Actions
async function updateTimelineEvent(index: number, edit: TimelineEventEdit) {
  const eventId = timelineEvents.value[index].id;
  const { response } = await api.recipes.updateTimelineEvent(eventId, edit.event);
  if (response?.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong") as string);
    return;
  }

  const updatedEvent = response.data;
  if (edit.image) {
    try {
      const { data } = await api.recipes.updateTimelineEventImage(eventId, edit.image.file, edit.image.fileName);
      if (!data) {
        throw new Error("Failed to upload image");
      }
      updatedEvent.image = data.image;
    }
    catch (error) {
      console.error("Failed to upload image for timeline event:", error);
      timelineEvents.value[index] = updatedEvent;
      alert.error(i18n.t("events.something-went-wrong") as string);
      return;
    }
  }

  // Update the local event data to reflect the changes in the UI
  timelineEvents.value[index] = updatedEvent;

  alert.success(i18n.t("events.event-updated") as string);
}

async function deleteTimelineEvent(index: number) {
  const { response } = await api.recipes.deleteTimelineEvent(timelineEvents.value[index].id);
  if (response?.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong") as string);
    return;
  }

  timelineEvents.value.splice(index, 1);
  alert.success(i18n.t("events.event-deleted") as string);
}

async function getRecipes(recipeIds: string[]): Promise<RecipeSummary[]> {
  if (!recipeIds.length) {
    return [];
  }

  const qf = "id IN [" + recipeIds.map(id => `"${id}"`).join(", ") + "]";
  const { data } = await api.recipes.getAll(1, -1, { queryFilter: qf });
  return data?.items || [];
}

async function updateRecipes(events: RecipeTimelineEventOut[]) {
  const recipeIds: string[] = [];
  events.forEach((event) => {
    if (recipeIds.includes(event.recipeId) || recipes.has(event.recipeId)) {
      return;
    }

    recipeIds.push(event.recipeId);
  });

  const results = await getRecipes(recipeIds);
  results.forEach((result) => {
    if (!result?.id) {
      return;
    }
    recipes.set(result.id, result);
  });
}

async function scrollTimelineEvents() {
  const orderBy = "timestamp";
  const orderDirection = preferences.value.orderDirection === "asc" ? "asc" : "desc";

  const eventTypeValue = `["${preferences.value.types.join("\", \"")}"]`;
  const queryFilter = `(${props.queryFilter}) AND eventType IN ${eventTypeValue}`;

  const response = await api.recipes.getAllTimelineEvents(page.value, perPage, { orderBy, orderDirection, queryFilter });
  page.value += 1;
  if (!response?.data) {
    return;
  }

  const events = response.data.items;
  if (events.length < perPage) {
    hasMore.value = false;
    if (!events.length) {
      return;
    }
  }

  // fetch recipes
  if (props.showRecipeCards) {
    await updateRecipes(events);
  }

  // this is set last so Vue knows to re-render
  timelineEvents.value.push(...events);
}

async function initializeTimelineEvents() {
  loading.value = true;
  ready.value = false;

  page.value = 1;
  hasMore.value = true;
  timelineEvents.value = [];
  await scrollTimelineEvents();

  ready.value = true;
  loading.value = false;
}

const infiniteScroll = useThrottleFn(async () => {
  if (!hasMore.value || loading.value) {
    return;
  }
  loading.value = true;
  try {
    await scrollTimelineEvents();
  }
  finally {
    loading.value = false;
  }
}, 500);

// preload events
initializeTimelineEvents();

onMounted(
  () => {
    document.onscroll = () => {
      // if the inner element is scrollable, let its scroll event handle the infiniteScroll
      const timelineContainerElement = document.getElementById("timeline-container");
      if (timelineContainerElement) {
        const { clientHeight, scrollHeight } = timelineContainerElement;

        // if scrollHeight == clientHeight, the element is not scrollable, so we need to look at the global position
        // if scrollHeight > clientHeight, it is scrollable and we don't need to do anything here
        if (scrollHeight > clientHeight) {
          return;
        }
      }

      const bottomOfWindow = document.documentElement.scrollTop + window.innerHeight >= document.documentElement.offsetHeight - (window.innerHeight * screenBuffer);
      if (bottomOfWindow) {
        infiniteScroll();
      }
    };
  },
);
</script>

<style scoped>
.sp-journal-wrap {
  height: 100%;
}

.sp-journal-bar {
  display: flex;
  justify-content: flex-end;
  max-width: 760px;
  margin-bottom: 8px;
}

.sp-journal-bar__filter.v-btn {
  height: 42px;
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
  box-shadow: var(--sp-shadow-xs);
}

.sp-journal-bar__filter.v-btn :deep(.v-btn__prepend .v-icon) {
  color: var(--sp-ink-muted);
}

.sp-journal-bar__badge {
  display: inline-grid;
  place-items: center;
  min-width: 22px;
  height: 22px;
  margin-left: 8px;
  padding: 0 6px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  font-size: 0.8125rem;
  font-weight: 800;
}

/* The journal: a dashed line down the left with the days and entries hanging off it */
.sp-journal {
  position: relative;
  max-width: 760px;
  padding: 4px 4px 8px 2px;
}

.sp-journal::before {
  content: "";
  position: absolute;
  top: 18px;
  bottom: 24px;
  left: 13px;
  border-left: 2px dashed var(--sp-line-strong);
}

.sp-journal__day {
  position: relative;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) backwards;
  animation-delay: calc(var(--i, 0) * 60ms);
}

.sp-journal__day + .sp-journal__day {
  margin-top: 22px;
}

.sp-journal__date {
  display: flex;
  align-items: center;
  gap: 14px;
  margin: 0 0 10px;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.6rem;
  line-height: 1.1;
  color: var(--sp-primary);
  transform: rotate(-1.5deg);
  transform-origin: left center;
}

.sp-journal__date-dot {
  flex: none;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--sp-primary);
  border: 6px solid var(--sp-primary-soft);
  box-shadow: 0 0 0 4px var(--sp-bg);
}

/* Inside a dialog (a recipe's own timeline): room at the edges and the dialog's own surface */
.v-dialog .sp-journal-wrap {
  padding: 0 20px 12px;
}

.v-dialog .sp-journal,
.v-dialog .sp-journal-bar {
  max-width: none;
}

.v-dialog .sp-journal__date-dot {
  box-shadow: 0 0 0 4px var(--sp-surface);
}

.v-dialog .sp-journal :deep(.sp-jevent__dot) {
  box-shadow: 0 0 0 4px var(--sp-surface);
}

.sp-journal__events {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
}
</style>
