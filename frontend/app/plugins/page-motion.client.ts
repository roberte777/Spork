/**
 * Page entrances: when a page finishes rendering after navigation, its content fades and rises a
 * few px. Done with the Web Animations API on the page's own root elements (inside <v-main>), so
 * nothing is remounted or delayed and pages don't need a single root element, as a <Transition>
 * would require. Under prefers-reduced-motion it's a plain, shorter fade.
 */
export default defineNuxtPlugin((nuxtApp) => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  nuxtApp.hook("page:finish", () => {
    const main = document.querySelector<HTMLElement>(".v-main");
    if (!main || typeof main.animate !== "function") {
      return;
    }
    const frames = reduceMotion.matches
      ? [{ opacity: 0 }, { opacity: 1 }]
      : [{ opacity: 0, transform: "translateY(10px)" }, { opacity: 1, transform: "none" }];

    for (const el of Array.from(main.children)) {
      (el as HTMLElement).animate(frames, {
        duration: reduceMotion.matches ? 200 : 460,
        easing: "cubic-bezier(0.22, 1, 0.36, 1)",
      });
    }
  });
});
