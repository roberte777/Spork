import { fileURLToPath } from "node:url";
import { defineNuxtConfig } from "nuxt/config";
import { DEFAULT_BRAND, SURFACES } from "./app/lib/theme/palette";

const AUTH_TOKEN = "spork.access_token";

export default defineNuxtConfig({
  // Global page headers: https://go.nuxtjs.dev/config-head
  // target: "static",

  modules: [
    "@vite-pwa/nuxt",
    "@nuxtjs/i18n",
    "@nuxt/fonts",
    "vuetify-nuxt-module",
    "@nuxt/eslint",
  ],
  ssr: false,

  components: [
    {
      path: "~/components",
      pathPrefix: false,
    },
  ],
  devtools: {
    enabled: false,
  },

  app: {
    baseURL: process.env.SUB_PATH || "/",

    head: {
      title: "Spork",
      meta: [
        { property: "og:type", content: "website" },
        { property: "og:title", content: "Spork" },
        { property: "og:site_name", content: "Spork" },
        {
          property: "og:description",
          content: "Spork is a recipe management app for your kitchen.",
        },
        {
          property: "og:image",
          content:
            "https://raw.githubusercontent.com/roberte777/Spork/abfd82deff0e7c17b1376706711202c63445b556/frontend/public/icons/android-chrome-512x512.png",
        },
        { charset: "utf-8" },
        { name: "viewport", content: "width=device-width, initial-scale=1, viewport-fit=cover" },
        { name: "theme-color", content: SURFACES.light.background },
        {
          name: "description",
          content: "Spork is a recipe management app for your kitchen.",
        },
      ],
      script: [
        {
          // Paints the page background and sets <html data-theme> before the app loads, so there's no flash.
          // The colours are SURFACES.*.background in app/lib/theme/palette.ts.
          innerHTML: `(function(){try{var d=localStorage.getItem('vueuse-color-scheme');var m=d==='dark'||(d!=='light'&&matchMedia('(prefers-color-scheme:dark)').matches);var r=document.documentElement;r.dataset.theme=m?'dark':'light';r.style.backgroundColor=m?'#211A1C':'#FBF5EC'}catch(e){}})()`,
          type: "text/javascript",
        },
      ],
      link: [
        { rel: "icon", type: "image/x-icon", href: "/favicon.ico" },
        { rel: "shortcut icon", type: "image/png", href: "/icons/icon-x64.png" },
        { rel: "apple-touch-icon", type: "image/png", href: "/icons/apple-touch-icon.png" },
        { rel: "mask-icon", href: "/icons/safari-pinned-tab.svg" },
        { rel: "manifest", href: "/manifest.webmanifest", crossorigin: "use-credentials" },
      ],
    },

    // Page entrances are animated by plugins/page-motion.client.ts
  },

  // Order matters: tokens.css fixes the cascade layer order and must come first
  css: [
    "~/assets/styles/tokens.css",
    "~/assets/styles/base.css",
    "~/assets/styles/motion.css",
    "~/assets/styles/vuetify.scss",
    "~/assets/styles/decor.css",
    "~/assets/styles/utilities.css",
    "~/assets/styles/print.css",
  ],

  runtimeConfig: {
    sessionPassword: process.env.SESSION_PASSWORD || "password-with-at-least-32-characters",
    apiUrl: process.env.API_URL || "http://localhost:9000",
    public: {
      AUTH_TOKEN,
      GLOBAL_MIDDLEWARE: process.env.GLOBAL_MIDDLEWARE || undefined,
      SUB_PATH: process.env.SUB_PATH || "",
      // ==============================================
      // Theme Runtime Config
      useDark: Boolean(process.env.THEME_USE_DARK) || false,
      themes: {
        dark: {
          primary: process.env.THEME_DARK_PRIMARY || DEFAULT_BRAND.dark.primary,
          accent: process.env.THEME_DARK_ACCENT || DEFAULT_BRAND.dark.accent,
          secondary: process.env.THEME_DARK_SECONDARY || DEFAULT_BRAND.dark.secondary,
          success: process.env.THEME_DARK_SUCCESS || DEFAULT_BRAND.dark.success,
          info: process.env.THEME_DARK_INFO || DEFAULT_BRAND.dark.info,
          warning: process.env.THEME_DARK_WARNING || DEFAULT_BRAND.dark.warning,
          error: process.env.THEME_DARK_ERROR || DEFAULT_BRAND.dark.error,
          background: SURFACES.dark.background,
        },
        light: {
          primary: process.env.THEME_LIGHT_PRIMARY || DEFAULT_BRAND.light.primary,
          accent: process.env.THEME_LIGHT_ACCENT || DEFAULT_BRAND.light.accent,
          secondary: process.env.THEME_LIGHT_SECONDARY || DEFAULT_BRAND.light.secondary,
          success: process.env.THEME_LIGHT_SUCCESS || DEFAULT_BRAND.light.success,
          info: process.env.THEME_LIGHT_INFO || DEFAULT_BRAND.light.info,
          warning: process.env.THEME_LIGHT_WARNING || DEFAULT_BRAND.light.warning,
          error: process.env.THEME_LIGHT_ERROR || DEFAULT_BRAND.light.error,
          background: SURFACES.light.background,
        },
      },
    },
  },

  // Build Configuration: https://go.nuxtjs.dev/config-build
  build: {
    // https://nuxtjs.org/docs/2.x/configuration-glossary/configuration-build
    analyze: false,
    /* babel: {
      plugins: [
        ["@babel/plugin-proposal-private-property-in-object", { loose: true }],
      ],
    }, */
    transpile: process.env.NODE_ENV !== "production" ? [/@vue[\\/]composition-api/] : [],
  },
  future: {
    compatibilityVersion: 4,
  },

  compatibilityDate: "2026-04-08",

  nitro: {
    baseURL: process.env.SUB_PATH || "",
  },

  vite: {
    server: {
      fs: {
        // app/lang/locales/*.ts import the seeded unit names from spork/, which is outside
        // this project. Vite's fs.allow *replaces* its default rather than extending it, and
        // the default here resolves to frontend/ itself — there's no pnpm-workspace.yaml or
        // root package.json for vite to detect — so the project root has to be listed too.
        allow: [
          fileURLToPath(new URL(".", import.meta.url)),
          fileURLToPath(new URL("../spork/repos/seed/resources/units/locales", import.meta.url)),
        ],
      },
    },
  },

  // eslint rules
  eslint: {
    config: {
      formatters: true,
      stylistic: {
        indent: 2,
        semi: true,
        quotes: "double",
        commaDangle: "always-multiline",
      },
    },
  },
  // Self-hosted: @nuxt/fonts downloads these at build time and serves them from /_fonts.
  // The UI is English only; latin-ext still covers accented names in recipes.
  fonts: {
    defaults: {
      subsets: ["latin-ext", "latin"],
    },
    google: {
      experimental: {
        // Fraunces' optical size, SOFT and WONK axes (used by --sp-display-variation)
        variableAxis: {
          Fraunces: {
            opsz: [["9", "144"]],
            SOFT: [["0", "100"]],
            WONK: [["0", "1"]],
          },
        },
      },
    },
    families: [
      { name: "Fraunces", provider: "google", global: true, weights: ["300 700"], styles: ["normal"] },
      { name: "Nunito", provider: "google", global: true, weights: ["300 900"], styles: ["normal", "italic"] },
      { name: "Caveat", provider: "google", global: true, weights: ["400 700"], styles: ["normal"] },
      // Vuetify's fallback stack names Roboto; it's never shown, so don't fetch it
      { name: "Roboto", provider: "none" },
    ],
  },

  i18n: {
    locales: [
      // CODE_GEN_ID: MESSAGE_LOCALES
      { code: "en-US", file: "en-US.ts", dir: "ltr" },
      // END: MESSAGE_LOCALES
    ],
    strategy: "no_prefix",
    lazy: true,
    langDir: "./../app/lang/locales", // note: we need to up one ../ because the default root of lang dir is the /frontend/i18n, which can not be configured
    defaultLocale: "en-US",
    detectBrowserLanguage: {
      useCookie: true,
      alwaysRedirect: true,
      fallbackLocale: "en-US",
    },
    compilation: {
      strictMessage: false,
      escapeHtml: true,
    },
    vueI18n: "./../app/i18n.config.ts", // note: we need to up one ../ because the default root of lang dir is the /frontend/i18n, which can not be configured
  },

  // PWA module configuration: https://vite-pwa-org.netlify.app/frameworks/nuxt.html
  pwa: {
    registerType: "autoUpdate",
    devOptions: {
      enabled: false,
      suppressWarnings: true,
    },
    workbox: {
      navigateFallback: "/",
      navigateFallbackAllowlist: [/^(?!\/api|\/docs)/],
      globPatterns: ["**/*.{js,css,html,png,svg,ico}"],
      // Install screenshots appear only in the browser's install dialog, so they aren't precached
      globIgnores: ["404.html", "200.html", "index.html", "screenshots/**"],
      cleanupOutdatedCaches: true,
      skipWaiting: true,
      clientsClaim: true,
    },
    client: {
      installPrompt: true,
      periodicSyncForUpdates: 120,
    },
    includeAssets: ["favicon.ico", "apple-touch-icon.png", "safari-pinned-tab.svg"],
    manifest: false, // This is served via the backend, see spork/routes/spa/manifest.py
  },

  // Vuetify module configuration: https://go.nuxtjs.dev/config-vuetify
  vuetify: {
    moduleOptions: {
      prefixComposables: ["useLayout"],
    },
    vuetifyOptions: {
      icons: {
        defaultSet: "mdi-svg",
      },
      // Theme Config set at runtime by /plugins/theme.ts
      // This config doesn't do anything.
      theme: {},
      locale: {
        locale: "en-US",
        fallback: "en-US",
      },
      // Styling lives in app/assets/styles/vuetify.scss; these are the default props that go with it
      defaults: {
        global: {
          // Presses squish (vuetify.scss) instead of rippling
          ripple: false,
        },
        VOverlay: {
          scrollStrategy: "close",
        },
        VMenu: {
          scrollStrategy: "close",
        },
        VAutocomplete: {
          scrollStrategy: "close",
          color: "primary",
        },
        VCombobox: {
          scrollStrategy: "close",
          color: "primary",
        },
        VSelect: {
          scrollStrategy: "close",
          color: "primary",
        },
        VTextField: { color: "primary" },
        VTextarea: { color: "primary" },
        VFileInput: { color: "primary" },
        VNumberInput: { color: "primary" },
        VAlert: { variant: "tonal" },
        VCheckbox: { color: "primary" },
        VCheckboxBtn: { color: "primary" },
        VRadioGroup: { color: "primary" },
        VRadio: { color: "primary" },
        VSwitch: { color: "primary", inset: true },
        VSlider: { color: "primary" },
        VRangeSlider: { color: "primary" },
        VTabs: { color: "primary" },
        VProgressLinear: { color: "primary", rounded: true },
        VProgressCircular: { color: "primary" },
        VPagination: { activeColor: "primary", density: "comfortable" },
        VBadge: { color: "primary" },
        VDatePicker: { color: "primary" },
        VDataTable: { hover: true },
        VDataTableServer: { hover: true },
      },
    },
  },
});
