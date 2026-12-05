import { describe, expect, test } from "vitest";
import { stripLeadingBoxes } from "../use-shopping-list-item-text";

describe("stripLeadingBoxes", () => {
  test.each([
    ["▢ 1½ cups flour", "1½ cups flour"],
    ["☐ 2 eggs", "2 eggs"],
    ["  □□ salt", "salt"],
    ["✔ milk", "milk"],
  ])("removes checkbox glyphs at the start: %s", (input, expected) => {
    expect(stripLeadingBoxes(input)).toBe(expected);
  });

  test("leaves the rest of the text alone", () => {
    expect(stripLeadingBoxes("Salt ▢ and pepper")).toBe("Salt ▢ and pepper");
    expect(stripLeadingBoxes("Oat milk")).toBe("Oat milk");
  });

  test("handles missing text", () => {
    expect(stripLeadingBoxes(null)).toBe("");
    expect(stripLeadingBoxes(undefined)).toBe("");
  });
});
