import { describe, expect, test } from "vitest";
import { buildThemeColors, DEFAULT_BRAND, mixHex, resolveBrand, softTint } from "./palette";

describe("resolveBrand", () => {
  test("uses the default palette without server overrides", () => {
    expect(resolveBrand("light")).toEqual(DEFAULT_BRAND.light);
    expect(resolveBrand("dark", {})).toEqual(DEFAULT_BRAND.dark);
  });

  test("applies the server overrides for the matching mode only", () => {
    const light = resolveBrand("light", { lightPrimary: "#123456", darkPrimary: "#654321" });
    expect(light.primary).toBe("#123456");
    expect(light.secondary).toBe(DEFAULT_BRAND.light.secondary);
    expect(resolveBrand("dark", { lightPrimary: "#123456" }).primary).toBe(DEFAULT_BRAND.dark.primary);
  });
});

describe("buildThemeColors", () => {
  test("keeps the hand-picked tint for a default colour", () => {
    expect(buildThemeColors("light")["primary-soft"]).toBe("#FBE3E6");
  });

  test("computes a tint for an overridden colour", () => {
    const colors = buildThemeColors("light", { lightPrimary: "#1867C0" });
    expect(colors.primary).toBe("#1867C0");
    expect(colors["primary-soft"]).not.toBe("#FBE3E6");
    expect(colors["primary-soft"]).toBe(softTint("#1867C0", "light"));
  });

  test("provides a soft tint for every brand colour and caramel in both modes", () => {
    for (const mode of ["light", "dark"] as const) {
      const colors = buildThemeColors(mode);
      for (const name of ["primary", "secondary", "accent", "info", "success", "warning", "error", "caramel"]) {
        expect(colors[`${name}-soft`]).toMatch(/^#[0-9A-F]{6}$/);
      }
    }
  });
});

describe("colour helpers", () => {
  test("mixHex blends two colours", () => {
    expect(mixHex("#FFFFFF", "#000000", 0.5)).toBe("#808080");
    expect(mixHex("#ff0000", "#0000ff", 1)).toBe("#FF0000");
  });

  test("light tints stay light and dark tints stay dark", () => {
    const light = softTint("#1867C0", "light");
    const dark = softTint("#1867C0", "dark");
    const brightness = (hex: string) => Number.parseInt(hex.slice(1, 3), 16) + Number.parseInt(hex.slice(3, 5), 16) + Number.parseInt(hex.slice(5, 7), 16);
    expect(brightness(light)).toBeGreaterThan(600);
    expect(brightness(dark)).toBeLessThan(250);
  });
});
