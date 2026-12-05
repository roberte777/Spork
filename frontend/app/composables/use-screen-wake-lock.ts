import { useWakeLock } from "@vueuse/core";
import { useUserExperiencePreferences } from "~/composables/use-users/preferences";

/**
 * Keeps the screen on while the calling component is mounted, following the user's saved `lockScreen`
 * preference. `keepScreenOn` reads and writes that preference and asks for or lets go of the wake lock to
 * match; the lock is let go when the component unmounts.
 */
export function useScreenWakeLock() {
  const { isSupported, isActive, request, release } = useWakeLock();
  const preferences = useUserExperiencePreferences();

  async function apply() {
    if (!isSupported.value) return;
    try {
      if (preferences.value.lockScreen) {
        await request("screen");
      }
      else if (isActive.value) {
        await release();
      }
    }
    catch (error) {
      // the browser can refuse (battery saver, a hidden tab); the switch stays as the user set it
      console.debug("Wake Lock refused", error);
    }
  }

  const keepScreenOn = computed({
    get: () => preferences.value.lockScreen,
    set: (value: boolean | null) => {
      preferences.value.lockScreen = !!value;
      apply();
    },
  });

  onMounted(apply);
  onUnmounted(() => {
    if (isActive.value) release();
  });

  return { isSupported, keepScreenOn };
}
