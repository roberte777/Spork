import { describe, expect, test } from "vitest";
import {
  duplicateRecipeIds,
  formatGatheringWhen,
  preselectedShoppingItemIds,
  groupGatheringItems,
  splitGatherings,
} from "./use-gatherings";
import type { GatheringItemOut, GatheringSummary } from "~/lib/api/types/household";

function summary(id: string, date: string, isPast: boolean, startTime: string | null = null): GatheringSummary {
  return {
    id,
    date,
    isPast,
    startTime,
    groupId: "g",
    householdId: "h",
    household: { id: "h", name: "Home" },
    createdById: null,
    createdBy: null,
    name: id,
    timezone: "UTC",
    location: null,
    audience: "household",
    itemCount: 0,
    unclaimedCount: 0,
  };
}

function item(id: string, assignedUserId: string | null = null, recipeId: string | null = null): GatheringItemOut {
  return {
    id,
    gatheringId: "gathering",
    recipeId,
    recipe: recipeId ? ({ id: recipeId, name: recipeId, slug: recipeId } as GatheringItemOut["recipe"]) : null,
    title: id,
    note: null,
    addedById: null,
    addedBy: null,
    assignedUserId,
    assignedUser: assignedUserId
      ? { id: assignedUserId, groupId: "g", householdId: "h", username: assignedUserId, fullName: `Name ${assignedUserId}` }
      : null,
    createdAt: null,
  };
}

describe("formatGatheringWhen", () => {
  test("viewer in the gathering's timezone sees no label", () => {
    const when = formatGatheringWhen(
      { date: "2026-12-24", startTime: "19:00:00", timezone: "America/Chicago" },
      "en-US",
      "America/Chicago",
    );
    expect(when.date).toBe("Thursday, December 24, 2026");
    expect(when.time).toBe("7:00 PM");
    expect(when.timeZoneLabel).toBeNull();
  });

  test("viewer elsewhere sees the gathering's clock with its timezone", () => {
    const when = formatGatheringWhen(
      { date: "2026-12-24", startTime: "19:00:00", timezone: "America/Chicago" },
      "en-US",
      "America/New_York",
    );
    expect(when.time).toBe("7:00 PM");
    expect(when.timeZoneLabel).toBe("CST");
  });

  test("a gathering without a time has only a date", () => {
    const when = formatGatheringWhen({ date: "2026-07-04", timezone: "UTC" }, "en-US", "UTC");
    expect(when.date).toBe("Saturday, July 4, 2026");
    expect(when.time).toBeNull();
  });
});

describe("splitGatherings", () => {
  test("upcoming soonest first, past newest first", () => {
    const { upcoming, past } = splitGatherings([
      summary("next-week", "2026-12-16", false),
      summary("last-year", "2025-12-09", true),
      summary("tomorrow-evening", "2026-12-10", false, "18:00:00"),
      summary("tomorrow-noon", "2026-12-10", false, "12:00:00"),
      summary("last-month", "2026-11-09", true),
    ]);
    expect(upcoming.map(g => g.id)).toEqual(["tomorrow-noon", "tomorrow-evening", "next-week"]);
    expect(past.map(g => g.id)).toEqual(["last-month", "last-year"]);
  });
});

describe("groupGatheringItems", () => {
  test("splits unclaimed from bringers, keeping the order items were added", () => {
    const { unclaimed, bringers } = groupGatheringItems([
      item("ice"),
      item("pie", "sam"),
      item("ham", "alex"),
      item("rolls", "sam"),
      item("napkins"),
    ]);
    expect(unclaimed.map(i => i.id)).toEqual(["ice", "napkins"]);
    expect(bringers.map(b => [b.name, b.items.map(i => i.id)])).toEqual([
      ["Name sam", ["pie", "rolls"]],
      ["Name alex", ["ham"]],
    ]);
  });
});

describe("duplicateRecipeIds", () => {
  test("finds recipes that appear more than once", () => {
    const duplicates = duplicateRecipeIds([item("a", null, "r1"), item("b", null, "r2"), item("c", "sam", "r1"), item("d")]);
    expect([...duplicates]).toEqual(["r1"]);
  });
});

describe("preselectedShoppingItemIds", () => {
  test("checks the current user's recipe items", () => {
    const items = [item("ham", "me", "r1"), item("pie", "sam", "r2"), item("rolls", null, "r3"), item("ice", "me")];
    expect(preselectedShoppingItemIds(items, "me")).toEqual(["ham"]);
  });

  test("checks every recipe item when no one has picked anything", () => {
    const items = [item("ham", null, "r1"), item("pie", null, "r2"), item("ice")];
    expect(preselectedShoppingItemIds(items, "me")).toEqual(["ham", "pie"]);
  });

  test("checks nothing when others are making everything", () => {
    expect(preselectedShoppingItemIds([item("ham", "sam", "r1")], "me")).toEqual([]);
  });
});
