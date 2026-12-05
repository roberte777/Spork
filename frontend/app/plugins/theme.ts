import { buildThemeColors, buildThemeVariables } from "~/lib/theme/palette";
import type { ThemeConfig } from "~/lib/theme/palette";

export type { ThemeConfig };

let __cachedTheme: ThemeConfig | undefined;

async function fetchTheme(): Promise<ThemeConfig | undefined> {
  const route = "/api/app/about/theme";

  try {
    const response = await fetch(route);
    const data = await response.json();
    return data as ThemeConfig;
  }
  catch {
    return undefined;
  }
}

export default defineNuxtPlugin(async (nuxtApp) => {
  nuxtApp.hook("vuetify:before-create", async ({ vuetifyOptions }) => {
    let theme = __cachedTheme;
    if (!theme) {
      theme = await fetchTheme();
      __cachedTheme = theme;
    }
    vuetifyOptions.theme = {
      defaultTheme: nuxtApp.$config.public.useDark ? "dark" : "light",
      variations: {
        colors: ["primary", "accent", "secondary", "success", "info", "warning", "error", "background"],
        lighten: 3,
        darken: 3,
      },
      themes: {
        light: {
          dark: false,
          colors: buildThemeColors("light", theme),
          variables: buildThemeVariables("light"),
        },
        dark: {
          dark: true,
          colors: buildThemeColors("dark", theme),
          variables: buildThemeVariables("dark"),
        },
      },
    };
  });
});
