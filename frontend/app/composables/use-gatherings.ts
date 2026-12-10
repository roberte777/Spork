import type { MaybeRefOrGetter, Ref } from "vue";
import { useUserApi } from "~/composables/api";
import type { GatheringAudience, GatheringItemOut, GatheringSummary } from "~/lib/api/types/household";

/**
 * i18n keys for the words that say who's making what. They live in one place so a later
 * per-gathering style (a potluck, or cooking together) only has to swap this set.
 */
export const GATHERING_LABELS = {
  onTheMenu: "gathering.on-the-menu",
  everythingHasSomeone: "gathering.everything-has-someone",
  whoIsMakingWhat: "gathering.who-is-making-what",
  makeIt: "gathering.make-it",
  unassign: "gathering.unassign",
  whoIsMaking: "gathering.who-is-making",
  changeWhoIsMaking: "gathering.change-who-is-making",
} as const;

/** The editable details of a gathering, as the editor form holds them */
export interface GatheringDraft {
  name: string;
  date: string;
  startTime: string | null;
  location: string | null;
  description: string | null;
  audience: GatheringAudience;
}

/** The browser's IANA timezone, such as "America/Chicago", sent with a gathering's date and time */
export function browserTimeZone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
}

interface GatheringWhenInput {
  date: string;
  startTime?: string | null;
  timezone: string;
}

export interface GatheringWhen {
  /** The calendar date, e.g. "Thursday, December 24, 2026" */
  date: string;
  /** The start time on the gathering's own clock, e.g. "7:00 PM", or null when no time was set */
  time: string | null;
  /** The timezone's short name, e.g. "CST", only when the viewer is in another timezone */
  timeZoneLabel: string | null;
}

function wallClock(date: string, startTime?: string | null): Date {
  const [year, month, day] = date.split("-").map(Number);
  const [hour = 0, minute = 0] = (startTime ?? "").split(":").map(Number);
  return new Date(Date.UTC(year!, month! - 1, day!, hour, minute));
}

function timeZoneName(instant: Date, timeZone: string, locale: string): string | null {
  try {
    const parts = new Intl.DateTimeFormat(locale, { timeZone, timeZoneName: "short" }).formatToParts(instant);
    return parts.find(part => part.type === "timeZoneName")?.value ?? null;
  }
  catch {
    return null;
  }
}

/**
 * Formats a gathering's date and start time as the wall-clock values it was saved with, which are
 * in the gathering's own timezone. Viewers elsewhere also get that timezone's short name, so a 7 PM
 * dinner in Chicago reads "7:00 PM CST" rather than being shifted to their clock.
 */
export function formatGatheringWhen(
  gathering: GatheringWhenInput,
  locale: string,
  viewerTimeZone: string = browserTimeZone(),
): GatheringWhen {
  // The stored values are already local to the gathering, so format them without any conversion
  const local = wallClock(gathering.date, gathering.startTime);
  const date = new Intl.DateTimeFormat(locale, {
    timeZone: "UTC",
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(local);
  const time = gathering.startTime
    ? new Intl.DateTimeFormat(locale, { timeZone: "UTC", hour: "numeric", minute: "2-digit" }).format(local)
    : null;

  let timeZoneLabel: string | null = null;
  if (gathering.timezone !== viewerTimeZone) {
    // Close enough to the real instant to pick standard or daylight time
    timeZoneLabel = timeZoneName(local, gathering.timezone, locale) ?? gathering.timezone;
  }

  return { date, time, timeZoneLabel };
}

function chronological(a: GatheringSummary, b: GatheringSummary): number {
  return a.date.localeCompare(b.date) || (a.startTime ?? "").localeCompare(b.startTime ?? "");
}

/** Upcoming gatherings soonest first, and past ones (by the server's `isPast`) newest first */
export function splitGatherings(gatherings: GatheringSummary[]) {
  const sorted = [...gatherings].sort(chronological);
  return {
    upcoming: sorted.filter(g => !g.isPast),
    past: sorted.filter(g => g.isPast).reverse(),
  };
}

export interface GatheringBringer {
  userId: string;
  name: string;
  items: GatheringItemOut[];
}

/** Splits items into unclaimed ones and those grouped by who's bringing them, keeping the order they were added */
export function groupGatheringItems(items: GatheringItemOut[]) {
  const unclaimed: GatheringItemOut[] = [];
  const bringers = new Map<string, GatheringBringer>();

  for (const item of items) {
    if (!item.assignedUserId) {
      unclaimed.push(item);
      continue;
    }
    let bringer = bringers.get(item.assignedUserId);
    if (!bringer) {
      const name = item.assignedUser?.fullName || item.assignedUser?.username || "";
      bringer = { userId: item.assignedUserId, name, items: [] };
      bringers.set(item.assignedUserId, bringer);
    }
    bringer.items.push(item);
  }

  return { unclaimed, bringers: [...bringers.values()] };
}

/**
 * Recipe items the shopping-list step starts with checked: the current user's, or every recipe
 * item when no one has picked anything yet (everyone cooking together, say).
 */
export function preselectedShoppingItemIds(items: GatheringItemOut[], currentUserId: string): string[] {
  const recipeItems = items.filter(item => item.recipe);
  if (!recipeItems.some(item => item.assignedUserId)) {
    return recipeItems.map(item => item.id);
  }
  return recipeItems.filter(item => item.assignedUserId === currentUserId).map(item => item.id);
}

/** Recipe ids that appear on more than one item of the gathering */
export function duplicateRecipeIds(items: GatheringItemOut[]): Set<string> {
  const seen = new Set<string>();
  const duplicates = new Set<string>();
  for (const item of items) {
    if (!item.recipeId) {
      continue;
    }
    if (seen.has(item.recipeId)) {
      duplicates.add(item.recipeId);
    }
    seen.add(item.recipeId);
  }
  return duplicates;
}

/**
 * How many gatherings in the group would lose an item if the recipe were deleted. Fetched each time
 * `open` turns true, so a recipe delete dialog can warn about it.
 */
export function useRecipeGatheringUsage(recipeId: MaybeRefOrGetter<string>, open: Ref<boolean>) {
  const api = useUserApi();
  const count = ref(0);

  watch(open, async (isOpen) => {
    if (!isOpen) {
      return;
    }
    count.value = 0;
    const id = toValue(recipeId);
    if (!id) {
      return;
    }
    const { data } = await api.gatherings.getRecipeUsage(id);
    count.value = data?.count ?? 0;
  });

  return { count };
}
