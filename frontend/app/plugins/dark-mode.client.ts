import { useDark } from "@vueuse/core";
import { SURFACES } from "~/lib/theme/palette";

/** Mirrors the mode onto <html> so page-level styles (background, scrollbars, browser chrome) follow it */
function applyDocumentMode(dark: boolean) {
  const root = document.documentElement;
  root.dataset.theme = dark ? "dark" : "light";
  root.style.backgroundColor = dark ? SURFACES.dark.background : SURFACES.light.background;

  let meta = document.querySelector<HTMLMetaElement>("meta[name='theme-color']");
  if (!meta) {
    meta = document.createElement("meta");
    meta.name = "theme-color";
    document.head.appendChild(meta);
  }
  meta.content = dark ? SURFACES.dark.background : SURFACES.light.background;
}

export default defineNuxtPlugin((nuxtApp) => {
  const isDark = useDark({
    onChanged: (v) => {
      applyDocumentMode(v);
      const $vuetify = nuxtApp.vueApp.$nuxt.$vuetify;
      if ($vuetify)
        $vuetify.theme.change(v ? "dark" : "light");
    },
  });

  nuxtApp.hook("vuetify:ready", (vuetify) => {
    vuetify.theme.change(isDark.value ? "dark" : "light");
    applyDocumentMode(isDark.value);
  });

  return {
    provide: {},
  };
});
