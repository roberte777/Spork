<template>
  <div
    v-if="wakeIsSupported && withHint"
    class="d-print-none sp-wake"
    :class="{ 'sp-wake--compact': compact }"
  >
    <span
      class="sp-icon-tile sp-icon-tile--caramel sp-wake__tile"
      aria-hidden="true"
    >
      <v-icon
        :icon="$globals.icons.weatherSunny"
        size="20"
      />
    </span>
    <span class="sp-wake__text">
      <label
        :for="inputId"
        class="sp-wake__label"
      >{{ $t("recipe-page.keep-screen-on") }}</label>
      <span
        :id="hintId"
        class="sp-wake__hint"
      >{{ $t("recipe-page.keep-screen-on-hint") }}</span>
    </span>
    <v-switch
      :id="inputId"
      v-model="wakeLock"
      class="sp-wake__switch"
      color="primary"
      inset
      hide-details
      :aria-describedby="hintId"
    />
  </div>
  <div
    v-else-if="wakeIsSupported"
    class="d-print-none d-flex px-2"
    :class="$vuetify.display.smAndDown ? 'justify-center' : 'justify-end'"
  >
    <v-switch
      v-model="wakeLock"
      color="primary"
      :label="$t('recipe.screen-awake')"
    />
  </div>
</template>

<script setup lang="ts">
import { useWakeLock } from "@vueuse/core";
import { useUserExperiencePreferences } from "~/composables/use-users/preferences";

withDefaults(defineProps<{
  /** A labelled row that says in plain words what the switch does (recipe page, cook mode) */
  withHint?: boolean;
  /** With withHint: just the label and the switch, for a tight header */
  compact?: boolean;
}>(), {
  withHint: false,
  compact: false,
});

const inputId = useId();
const hintId = useId();

const { isSupported: wakeIsSupported, isActive, request, release } = useWakeLock();
const userExperiencePreferences = useUserExperiencePreferences();

function handleLock() {
  if (userExperiencePreferences.value.lockScreen) {
    lockScreen();
  }
  else {
    unlockScreen();
  }
}

const wakeLock = computed({
  get: () => userExperiencePreferences.value.lockScreen,
  set: () => {
    userExperiencePreferences.value.lockScreen = !userExperiencePreferences.value.lockScreen;
    handleLock();
  },
});
async function lockScreen() {
  if (wakeIsSupported) {
    console.debug("Wake Lock Requested");
    try {
      await request("screen");
    }
    catch (error) {
      // the browser can refuse (battery saver, a hidden tab); the switch stays as the user set it
      console.debug("Wake Lock refused", error);
    }
  }
}
async function unlockScreen() {
  if (wakeIsSupported || isActive.value) {
    console.debug("Wake Lock Released");
    await release();
  }
}
onMounted(() => handleLock());
onUnmounted(() => unlockScreen());
</script>

<style scoped>
.sp-wake {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 14px 12px 12px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
}

.sp-wake__tile.sp-icon-tile {
  width: 38px;
  height: 38px;
  border-radius: 13px;
}

.sp-wake__text {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.sp-wake__label {
  font-weight: 800;
  font-size: 0.9375rem;
  line-height: 1.3;
  cursor: pointer;
}

.sp-wake__hint {
  font-size: 0.8125rem;
  line-height: 1.35;
  color: var(--sp-ink-muted);
}

.sp-wake__switch {
  flex: none;
}

.sp-wake--compact {
  gap: 6px;
  padding: 0 4px 0 10px;
  border: 0;
  background: none;
}

.sp-wake--compact .sp-wake__tile,
.sp-wake--compact .sp-wake__hint {
  display: none;
}

.sp-wake--compact .sp-wake__label {
  font-size: 0.8125rem;
  white-space: nowrap;
}
</style>
