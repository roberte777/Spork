import type { ComponentPublicInstance } from "vue";
import type { RouteLocationNormalizedLoaded } from "vue-router";

/**
 * Page entrances: when a page finishes rendering after navigation, its content fades in. Done with
 * the Web Animations API on the page's own root elements, so nothing is remounted or delayed and
 * pages don't need a single root element, as a <Transition> would require.
 *
 * Only the page that changed animates. Nested <NuxtPage>s mean a route renders a stack of pages
 * (admin shell > site settings, planner > view), so the stack is compared with the last one and the
 * outermost page that differs fades in, along with everything inside it. Switching tabs inside a
 * page fades the tab's content but leaves the header and tabs around it alone.
 *
 * Only opacity is animated: a transform would make each page root the containing block of its
 * position: fixed children (action bars, close buttons) and they would jump while it ran.
 */
export default defineNuxtPlugin((nuxtApp) => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const router = useRouter();

  /** One key per page in the stack: its route record's path with its own params filled in */
  function pageKeys(route: RouteLocationNormalizedLoaded) {
    return route.matched.map(record =>
      record.path.replace(/:(\w+)(\([^)]*\))?[?+*]?/g, (_, name: string) => String(route.params[name] ?? "")),
    );
  }

  /** The DOM elements a page component rendered at its root (several for a multi-root page) */
  function rootElements(instance: ComponentPublicInstance | null | undefined): HTMLElement[] {
    const tree = instance?.$.subTree;
    const start = tree?.el as Node | null | undefined;
    if (!start) {
      return [];
    }
    const end = tree?.anchor as Node | null | undefined;
    if (!end || end === start) {
      return start instanceof HTMLElement ? [start] : [];
    }
    const elements: HTMLElement[] = [];
    for (let node: Node | null = start; node && node !== end; node = node.nextSibling) {
      if (node instanceof HTMLElement) {
        elements.push(node);
      }
    }
    return elements;
  }

  let lastKeys: string[] = [];

  // Every <NuxtPage> in the stack fires page:finish; the first call after a navigation sees the
  // change and the rest find nothing new.
  nuxtApp.hook("page:finish", () => {
    const route = router.currentRoute.value;
    const keys = pageKeys(route);
    const changed = keys.findIndex((key, i) => key !== lastKeys[i]);
    lastKeys = keys;
    if (changed === -1) {
      return;
    }

    let elements = rootElements(route.matched[changed]?.instances.default);
    if (!elements.length && changed === 0) {
      // A top-level page whose roots can't be found: everything in <v-main> is that page
      const main = document.querySelector<HTMLElement>(".v-main");
      elements = main ? (Array.from(main.children) as HTMLElement[]) : [];
    }

    for (const el of elements) {
      if (typeof el.animate === "function") {
        el.animate([{ opacity: 0 }, { opacity: 1 }], {
          duration: reduceMotion.matches ? 200 : 460,
          easing: "cubic-bezier(0.22, 1, 0.36, 1)",
        });
      }
    }
  });
});
