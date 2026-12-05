import type { MaybeRefOrGetter } from "vue";

/**
 * Immersive mode: a page that wants the whole phone screen (cook mode, the recipe editor) asks the
 * app shell to hide the mobile tab bar. The shell reads `immersive`; pages pass a condition.
 *
 *   const { immersive } = useImmersiveMode();                 // the shell
 *   useImmersiveMode(() => isCookMode.value);                 // a page
 *
 * Each caller holds its own claim, so two pages can't switch the bar back on for each other, and a
 * claim is dropped when the component that made it unmounts (leaving the route).
 */
const claims = ref(new Set<symbol>());

const immersive = computed(() => claims.value.size > 0);

function setClaim(claim: symbol, active: boolean) {
  if (active === claims.value.has(claim)) {
    return;
  }
  const next = new Set(claims.value);
  if (active) {
    next.add(claim);
  }
  else {
    next.delete(claim);
  }
  claims.value = next;
}

export function useImmersiveMode(active?: MaybeRefOrGetter<boolean>) {
  // only the browser has a tab bar to hide; on the server the shared state would leak across requests
  if (active !== undefined && typeof window !== "undefined") {
    const claim = Symbol("immersive");
    watch(() => toValue(active), value => setClaim(claim, !!value), { immediate: true });
    onScopeDispose(() => setClaim(claim, false));
  }

  return { immersive: readonly(immersive) };
}
