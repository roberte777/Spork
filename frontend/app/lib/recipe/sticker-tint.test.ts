import { describe, expect, test } from "vitest";
import { placeholderArt, stickerTint } from "./sticker-tint";

describe("stickerTint", () => {
  test("the same name always gets the same tint", () => {
    expect(stickerTint("Vegetarian")).toBe(stickerTint("Vegetarian"));
    expect(stickerTint(" vegetarian ")).toBe(stickerTint("Vegetarian"));
  });

  test("names spread over more than one tint", () => {
    const tints = new Set(["Breakfast", "Dinner", "Soup", "Cake", "Salad", "Snack", "Winter", "Fall"].map(stickerTint));
    expect(tints.size).toBeGreaterThan(1);
  });
});

describe("placeholderArt", () => {
  test("is stable for a recipe id", () => {
    expect(placeholderArt("abc")).toEqual(placeholderArt("abc"));
  });
});
