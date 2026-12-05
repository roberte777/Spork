import type { RouteLocationNormalizedLoaded } from "vue-router";

/**
 * Page entrances: when a page finishes rendering after navigation, its content fades in. Done with
 * the Web Animations API on the page's own root elements (inside <v-main>), so nothing is remounted
 * or delayed and pages don't need a single root element, as a <Transition> would require.
 *
 * Only opacity is animated: a transform would make each page root the containing block of its
 * position: fixed children (action bars, close buttons) and they would jump while it ran.
 */
export default defineNuxtPlugin((nuxtApp) => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const router = useRouter();

  // Nested <NuxtPage>s fire page:finish too. Switching tabs inside a page (planner view/edit, data
  // management, admin) shouldn't replay the whole page's entrance, so only a change to the
  // top-level page counts: its route record with its own params filled in.
  let lastPageKey: string | undefined;
  function topLevelPageKey(route: RouteLocationNormalizedLoaded) {
    const top = route.matched[0];
    if (!top) {
      return route.path;
    }
    return top.path.replace(/:(\w+)(\([^)]*\))?[?+*]?/g, (_, name: string) => String(route.params[name] ?? ""));
  }

  nuxtApp.hook("page:finish", () => {
    const key = topLevelPageKey(router.currentRoute.value);
    if (key === lastPageKey) {
      return;
    }
    lastPageKey = key;

    const main = document.querySelector<HTMLElement>(".v-main");
    if (!main || typeof main.animate !== "function") {
      return;
    }
    for (const el of Array.from(main.children)) {
      (el as HTMLElement).animate([{ opacity: 0 }, { opacity: 1 }], {
        duration: reduceMotion.matches ? 200 : 460,
        easing: "cubic-bezier(0.22, 1, 0.36, 1)",
      });
    }
  });
});
