import { useDark } from "@vueuse/core";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useGroupSelf } from "~/composables/use-groups";
import { getFavoritesRoute } from "~/composables/use-recipe-explorer-search";
import { DESKTOP_MIN_WIDTH } from "~/lib/theme/breakpoints";
import type { SideBarLink } from "~/types/application-types";

export { DESKTOP_MIN_WIDTH };

export interface CreateLink {
  icon: string;
  title: string;
  subtitle: string;
  to: string;
}

export interface TabLink {
  key: string;
  icon: string;
  title: string;
  to?: string;
  /** Path prefixes that count as this tab */
  match?: string[];
}

/** Whether the desktop shell (sidebar + top bar) is in use, rather than the mobile tab bar */
export function useIsDesktopShell() {
  const { width } = useDisplay();
  return computed(() => width.value >= DESKTOP_MIN_WIDTH);
}

/** The group the shell links into: the one in the URL, else the signed-in user's */
export function useShellGroupSlug() {
  const auth = useSporkAuth();
  const route = useRoute();
  return computed(() => (route.params.groupSlug as string) || auth.user.value?.groupSlug || "");
}

/** Ways to add a recipe, shown by the Create button (sidebar menu, mobile sheet) */
export function useCreateLinks() {
  const i18n = useI18n();
  const { $globals } = useNuxtApp();
  const groupSlug = useShellGroupSlug();
  const { group } = useGroupSelf();

  return computed<CreateLink[]>(() => {
    const links: CreateLink[] = [
      {
        icon: $globals.icons.link,
        title: i18n.t("general.import"),
        subtitle: i18n.t("new-recipe.import-by-url"),
        to: `/g/${groupSlug.value}/r/create/url`,
      },
    ];
    if (group.value?.aiProviderSettings?.aiEnabled) {
      links.push({
        icon: $globals.icons.autoFix,
        title: i18n.t("recipe.import-with-ai"),
        subtitle: i18n.t("recipe.import-with-ai-subtitle"),
        to: `/g/${groupSlug.value}/r/create/ai`,
      });
    }
    links.push({
      icon: $globals.icons.edit,
      title: i18n.t("general.create"),
      subtitle: i18n.t("new-recipe.create-manually"),
      to: `/g/${groupSlug.value}/r/create/new`,
    });
    return links;
  });
}

/** The mobile tab bar: the four places people go most, with Create in the middle */
export function useTabLinks() {
  const i18n = useI18n();
  const { $globals } = useNuxtApp();
  const groupSlug = useShellGroupSlug();
  const { loggedIn, isOwnGroup } = useLoggedInState();

  return computed<TabLink[]>(() => {
    const recipes: TabLink = {
      key: "recipes",
      icon: $globals.icons.silverwareForkKnife,
      title: i18n.t("general.recipes"),
      to: `/g/${groupSlug.value}`,
      match: [`/g/${groupSlug.value}/r/`],
    };

    if (loggedIn.value && isOwnGroup.value) {
      return [
        recipes,
        {
          key: "planner",
          icon: $globals.icons.calendarMultiselect,
          title: i18n.t("sidebar.planner"),
          to: "/household/mealplan/planner/view",
          match: ["/household/mealplan"],
        },
        { key: "create", icon: $globals.icons.createAlt, title: i18n.t("general.create") },
        {
          key: "shopping",
          icon: $globals.icons.formatListCheck,
          title: i18n.t("sidebar.shopping"),
          to: "/shopping-lists",
          match: ["/shopping-lists"],
        },
        { key: "more", icon: $globals.icons.dotsHorizontal, title: i18n.t("sidebar.more") },
      ];
    }

    const tabs: TabLink[] = [
      recipes,
      {
        key: "finder",
        icon: $globals.icons.search,
        title: i18n.t("recipe-finder.recipe-finder"),
        to: `/g/${groupSlug.value}/recipes/finder`,
      },
    ];
    if (!loggedIn.value) {
      tabs.push({ key: "login", icon: $globals.icons.user, title: i18n.t("user.login"), to: "/login" });
    }
    tabs.push({ key: "more", icon: $globals.icons.dotsHorizontal, title: i18n.t("sidebar.more") });
    return tabs;
  });
}

/** Account and settings links shared by the sidebar, the avatar menu and the More sheet */
export function useAccountLinks() {
  const i18n = useI18n();
  const { $globals } = useNuxtApp();
  const auth = useSporkAuth();
  const { loggedIn } = useLoggedInState();

  return computed<SideBarLink[]>(() => {
    if (!loggedIn.value) {
      return [];
    }
    const links: SideBarLink[] = [
      { icon: $globals.icons.cog, title: i18n.t("profile.user-settings"), to: "/user/profile", restricted: false },
    ];
    if (auth.user.value?.canOrganize) {
      links.push({ icon: $globals.icons.manageData, title: i18n.t("data-pages.data-management"), to: "/group/data", restricted: false });
    }
    if (auth.user.value?.admin) {
      links.push({ icon: $globals.icons.wrench, title: i18n.t("settings.admin-settings"), to: "/admin/site-settings", restricted: false });
    }
    return links;
  });
}

/** The signed-in user's favorite recipes (the recipe explorer filtered to them) and whether it's open */
export function useFavoritesLink() {
  const auth = useSporkAuth();
  const route = useRoute();

  const link = computed(() => (auth.user.value ? getFavoritesRoute(auth.user.value.groupSlug, auth.user.value.id) : undefined));

  // The router ignores the query when it marks links as active, so the plain explorer would count as favorites
  const active = computed(() => !!link.value
    && route.path === link.value.path
    && route.query.queryFilter === link.value.query.queryFilter);

  return { link, active };
}

/** Light/dark mode, as stored by plugins/dark-mode.client.ts */
export function useThemeToggle() {
  const isDark = useDark();
  function toggle() {
    isDark.value = !isDark.value;
  }
  return { isDark, toggle };
}

/** True when `path` is `to` or inside it (a path prefix followed by "/") */
export function pathMatches(path: string, to: string | undefined, prefixes: string[] = []) {
  if (!to) {
    return false;
  }
  const clean = path.replace(/\/$/, "") || "/";
  return clean === to || prefixes.some(prefix => clean.startsWith(prefix));
}
