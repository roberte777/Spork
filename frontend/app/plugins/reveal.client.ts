import type { Directive } from "vue";

/**
 * v-reveal: fades and rises an element in the first time it scrolls into view.
 *
 *   <RecipeCard v-for="(r, i) in recipes" v-reveal="i" … />
 *
 * The optional value is the element's position in a list; it staggers the entrance (capped in
 * motion.css). Elements already on screen when they mount animate straight away. The animation
 * itself lives in assets/styles/motion.css, so prefers-reduced-motion turns it into a plain fade.
 */
export default defineNuxtPlugin((nuxtApp) => {
  const observer = typeof IntersectionObserver === "undefined"
    ? null
    : new IntersectionObserver((entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            (entry.target as HTMLElement).dataset.reveal = "shown";
            observer?.unobserve(entry.target);
          }
        }
      }, { rootMargin: "0px 0px -8% 0px" });

  const reveal: Directive<HTMLElement, number | undefined> = {
    mounted(el, binding) {
      if (!observer) {
        return;
      }
      if (typeof binding.value === "number") {
        el.style.setProperty("--i", String(binding.value));
      }
      el.dataset.reveal = "pending";
      observer.observe(el);
    },
    unmounted(el) {
      observer?.unobserve(el);
    },
  };

  nuxtApp.vueApp.directive("reveal", reveal);
});
