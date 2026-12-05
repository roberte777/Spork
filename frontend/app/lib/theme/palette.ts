/**
 * Spork's colour palette ("Corner Café"): cream and espresso surfaces with a rose primary.
 *
 * The seven brand colours can be overridden by the server admin (THEME_* settings, served from
 * /api/app/about/theme). Everything else here (surfaces, text, caramel) is fixed. Each brand colour
 * also gets a soft tint (`primary-soft`, …) for tinted fills; the default palette ships hand-picked
 * tints, and overridden colours get a computed one so a custom palette still looks coherent.
 */

export type ThemeMode = "light" | "dark";

export const BRAND_COLORS = ["primary", "secondary", "accent", "info", "success", "warning", "error"] as const;
export type BrandColor = (typeof BRAND_COLORS)[number];
export type BrandPalette = Record<BrandColor, string>;

/** Server-side THEME_* overrides, as returned by /api/app/about/theme */
export interface ThemeConfig {
  lightPrimary: string;
  lightAccent: string;
  lightSecondary: string;
  lightSuccess: string;
  lightInfo: string;
  lightWarning: string;
  lightError: string;
  darkPrimary: string;
  darkAccent: string;
  darkSecondary: string;
  darkSuccess: string;
  darkInfo: string;
  darkWarning: string;
  darkError: string;
}

export const DEFAULT_BRAND: Record<ThemeMode, BrandPalette> = {
  light: {
    primary: "#BF4563", // berry rose
    secondary: "#547857", // matcha
    accent: "#A75721", // pumpkin spice
    info: "#6D62B5", // lavender
    success: "#3E7C5A",
    warning: "#9E5C00", // honey
    error: "#C23B3B", // cranberry
  },
  dark: {
    primary: "#F291A8",
    secondary: "#A9CBA4",
    accent: "#EBA869",
    info: "#B5ADEA",
    success: "#8FCBA5",
    warning: "#F0BD6A",
    error: "#F08A85",
  },
};

export const SURFACES: Record<ThemeMode, {
  background: string;
  surface: string;
  foam: string;
  text: string;
  muted: string;
  caramel: string;
  shadow: string;
}> = {
  light: {
    background: "#FBF5EC", // oat cream
    surface: "#FFFDF8",
    foam: "#F4EADB",
    text: "#3A2A24", // espresso
    muted: "#7A655B", // mocha
    caramel: "#E3A04F",
    shadow: "#5A3228",
  },
  dark: {
    background: "#211A1C",
    surface: "#2B2225",
    foam: "#382C30",
    text: "#F6ECE2",
    muted: "#BBA79C",
    caramel: "#F0BD6A",
    shadow: "#0D0708",
  },
};

/** Hand-picked tints for the default light palette */
const DEFAULT_LIGHT_SOFT: Partial<Record<BrandColor | "caramel", string>> = {
  primary: "#FBE3E6",
  secondary: "#DDEBD8",
  info: "#E8E4F7",
  warning: "#FCEFCF",
  error: "#FBE1DF",
  caramel: "#FBEBD3",
};

function parseHex(hex: string): [number, number, number] {
  let value = hex.trim().replace(/^#/, "");
  if (value.length === 3 || value.length === 4) {
    value = value.slice(0, 3).split("").map(c => c + c).join("");
  }
  const n = Number.parseInt(value.slice(0, 6), 16);
  if (Number.isNaN(n)) {
    return [0, 0, 0];
  }
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function toHex(rgb: [number, number, number]): string {
  return "#" + rgb.map(c => Math.round(Math.min(255, Math.max(0, c))).toString(16).padStart(2, "0")).join("").toUpperCase();
}

/** Mixes `weight` of colour `a` into colour `b` */
export function mixHex(a: string, b: string, weight: number): string {
  const ca = parseHex(a);
  const cb = parseHex(b);
  return toHex([0, 1, 2].map(i => ca[i]! * weight + cb[i]! * (1 - weight)) as [number, number, number]);
}

function rgbToHsl([r, g, b]: [number, number, number]): [number, number, number] {
  const rn = r / 255;
  const gn = g / 255;
  const bn = b / 255;
  const max = Math.max(rn, gn, bn);
  const min = Math.min(rn, gn, bn);
  const l = (max + min) / 2;
  if (max === min) {
    return [0, 0, l];
  }
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  let h: number;
  if (max === rn) h = (gn - bn) / d + (gn < bn ? 6 : 0);
  else if (max === gn) h = (bn - rn) / d + 2;
  else h = (rn - gn) / d + 4;
  return [h * 60, s, l];
}

function hslToRgb([h, s, l]: [number, number, number]): [number, number, number] {
  const k = (n: number) => (n + h / 30) % 12;
  const a = s * Math.min(l, 1 - l);
  const f = (n: number) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
  return [f(0) * 255, f(8) * 255, f(4) * 255];
}

/**
 * A soft tint of `color` for tinted fills. Light mode gets a pastel of the same hue; dark mode
 * gets the colour at low strength over the dark surface, so it reads as a glow rather than a block.
 */
export function softTint(color: string, mode: ThemeMode): string {
  if (mode === "dark") {
    return mixHex(color, SURFACES.dark.surface, 0.18);
  }
  const [h, s] = rgbToHsl(parseHex(color));
  return toHex(hslToRgb([h, Math.min(Math.max(s, 0.25), 0.72), 0.925]));
}

function sameColor(a: string, b: string) {
  return a.trim().toUpperCase() === b.trim().toUpperCase();
}

/** The brand colours for a mode, with any server overrides applied */
export function resolveBrand(mode: ThemeMode, config?: Partial<ThemeConfig>): BrandPalette {
  const defaults = DEFAULT_BRAND[mode];
  const pick = (name: BrandColor) => {
    const key = `${mode}${name.charAt(0).toUpperCase()}${name.slice(1)}` as keyof ThemeConfig;
    return config?.[key] || defaults[name];
  };
  return Object.fromEntries(BRAND_COLORS.map(name => [name, pick(name)])) as BrandPalette;
}

/** Vuetify theme colours for a mode: surfaces, brand colours, caramel and the soft tints */
export function buildThemeColors(mode: ThemeMode, config?: Partial<ThemeConfig>): Record<string, string> {
  const surfaces = SURFACES[mode];
  const brand = resolveBrand(mode, config);

  const soft: Record<string, string> = {};
  for (const name of BRAND_COLORS) {
    const handPicked = mode === "light" && sameColor(brand[name], DEFAULT_BRAND.light[name])
      ? DEFAULT_LIGHT_SOFT[name]
      : undefined;
    soft[`${name}-soft`] = handPicked ?? softTint(brand[name], mode);
  }
  soft["caramel-soft"] = mode === "light" ? DEFAULT_LIGHT_SOFT.caramel! : softTint(surfaces.caramel, mode);

  return {
    "background": surfaces.background,
    "surface": surfaces.surface,
    "surface-bright": surfaces.surface,
    "surface-light": surfaces.foam,
    "surface-variant": surfaces.foam,
    "on-surface-variant": surfaces.text,
    "on-background": surfaces.text,
    "on-surface": surfaces.text,
    ...brand,
    "caramel": surfaces.caramel,
    ...soft,
  };
}

/** Vuetify theme variables (opacities, borders, shadows) for a mode */
export function buildThemeVariables(mode: ThemeMode): Record<string, string | number> {
  const surfaces = SURFACES[mode];
  const dark = mode === "dark";
  return {
    "border-color": surfaces.text,
    "border-opacity": dark ? 0.14 : 0.12,
    "shadow-color": surfaces.shadow,
    "high-emphasis-opacity": dark ? 0.98 : 0.96,
    "medium-emphasis-opacity": dark ? 0.74 : 0.74,
    "disabled-opacity": dark ? 0.46 : 0.42,
    "idle-opacity": dark ? 0.08 : 0.04,
    "hover-opacity": dark ? 0.08 : 0.05,
    "focus-opacity": 0.12,
    "selected-opacity": dark ? 0.12 : 0.08,
    "activated-opacity": dark ? 0.16 : 0.12,
    "pressed-opacity": dark ? 0.16 : 0.12,
    "dragged-opacity": 0.08,
    "theme-kbd": surfaces.foam,
    "theme-on-kbd": surfaces.text,
    "theme-code": surfaces.foam,
    "theme-on-code": surfaces.text,
    // Text colour Vuetify picks for content on a coloured background
    "theme-on-dark": dark ? surfaces.text : SURFACES.light.surface,
    "theme-on-light": dark ? SURFACES.dark.surface : surfaces.text,
    "elevation-overlay-color": dark ? surfaces.text : "black",
  };
}
