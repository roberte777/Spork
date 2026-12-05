<template>
  <div
    v-if="isSupported"
    class="sl-wake d-print-none"
  >
    <span
      class="sp-icon-tile sp-icon-tile--caramel sl-wake__tile"
      aria-hidden="true"
    >
      <v-icon
        :icon="$globals.icons.weatherSunny"
        size="20"
      />
    </span>
    <label
      :for="inputId"
      class="sl-wake__label"
    >{{ $t("shopping-list.keep-screen-on") }}</label>
    <v-switch
      :id="inputId"
      v-model="wakeLock"
      class="sl-wake__switch"
      color="primary"
      inset
      hide-details
    />
  </div>
</template>

<script setup lang="ts">
/**
 * "Keep my screen on while I shop": the same screen wake lock as the recipe page (and the same saved
 * preference), worded for the shopping list.
 */
import { useWakeLock } from "@vueuse/core";
import { useUserExperiencePreferences } from "~/composables/use-users/preferences";

const inputId = useId();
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

const wakeLock = computed({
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
</script>

<style scoped>
.sl-wake {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 8px 10px 8px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
}

.sl-wake__tile.sp-icon-tile {
  width: 34px;
  height: 34px;
  border-radius: 50%;
}

.sl-wake__label {
  font-weight: 700;
  font-size: 0.9375rem;
  cursor: pointer;
}

.sl-wake__switch {
  flex: none;
}
</style>
