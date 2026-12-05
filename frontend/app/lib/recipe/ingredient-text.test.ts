import { describe, expect, test } from "vitest";
import { stripCheckboxGlyphs } from "./ingredient-text";

describe("stripCheckboxGlyphs", () => {
  test("drops the box a recipe site prints in front of an ingredient", () => {
    expect(stripCheckboxGlyphs("▢ 1½ cups all-purpose flour")).toBe("1½ cups all-purpose flour");
    expect(stripCheckboxGlyphs("☐ 2 eggs")).toBe("2 eggs");
    expect(stripCheckboxGlyphs("□□ salt")).toBe("salt");
  });

  test("drops a box that ends up mid-label once quantity and unit are put in front of the note", () => {
    expect(stripCheckboxGlyphs("2 cups ▢ flour, sifted")).toBe("2 cups flour, sifted");
  });

  test("leaves ordinary text alone", () => {
    expect(stripCheckboxGlyphs("1 cup milk")).toBe("1 cup milk");
    expect(stripCheckboxGlyphs("salt & pepper")).toBe("salt & pepper");
    expect(stripCheckboxGlyphs("a□b")).toBe("a□b");
  });

  test("passes empty values through", () => {
    expect(stripCheckboxGlyphs("")).toBe("");
    expect(stripCheckboxGlyphs(null)).toBeNull();
    expect(stripCheckboxGlyphs(undefined)).toBeUndefined();
  });
});
