<template>
  <div class="rp-time-input">
    <div
      v-if="label"
      class="rp-time-input__label"
    >
      {{ label }}
    </div>
    <div class="rp-time-input__fields">
      <v-number-input
        v-model="hours"
        :min="0"
        :max="MAX_HOURS"
        :precision="0"
        :suffix="durationUnitLabel('hour')"
        :variant="variant"
        :control-variant="$vuetify.display.xs ? 'stacked' : 'default'"
        :aria-label="label ? `${label}: ${durationUnitLabel('hour')}` : undefined"
        density="compact"
        inset
        class="time-input"
      />
      <v-number-input
        v-model="minutes"
        :min="0"
        :precision="0"
        :suffix="durationUnitLabel('minute')"
        :variant="variant"
        :control-variant="$vuetify.display.xs ? 'stacked' : 'default'"
        :aria-label="label ? `${label}: ${durationUnitLabel('minute')}` : undefined"
        density="compact"
        inset
        class="time-input"
      />
      <!-- Shown after the structured time, e.g. "3 hours" + "plus overnight" -->
      <v-text-field
        v-if="!hideText"
        v-model="text"
        density="compact"
        :variant="variant"
        :aria-label="label"
        :placeholder="$t('recipe-page.time-note-placeholder')"
        class="time-text"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRecipeTime } from "~/composables/recipes";

withDefaults(defineProps<{
  label?: string;
  hideText?: boolean;
  /** Field style; the recipe editor uses the app's filled fields */
  variant?: "underlined" | "filled" | "outlined";
}>(), {
  label: "",
  hideText: false,
  variant: "underlined",
});

const { durationUnitLabel } = useRecipeTime();

const seconds = defineModel<number | null | undefined>("seconds", { required: true });
const text = defineModel<string | null | undefined>("text");

/** Keeps hours, minutes, and any leftover seconds under the database's 2^31 - 1 limit */
const MAX_HOURS = Math.floor((2 ** 31 - 1 - 3599) / 3600);

const hours = ref<number | null>(null);
const minutes = ref<number | null>(null);

function toSeconds(): number | null {
  // Imported times can carry seconds the inputs don't show, which shouldn't be lost on edit
  const leftover = (seconds.value ?? 0) % 60;
  const total = (hours.value ?? 0) * 3600 + (minutes.value ?? 0) * 60 + leftover;
  return total > 0 ? total : null;
}

watch(
  seconds,
  (value) => {
    // Only re-split outside changes, so typing "90" minutes isn't rewritten to 1 hour 30 mid-edit
    if ((value ?? null) === toSeconds()) {
      return;
    }
    hours.value = value ? Math.floor(value / 3600) : null;
    minutes.value = value ? Math.floor((value % 3600) / 60) : null;
  },
  { immediate: true },
);

watch([hours, minutes], () => {
  seconds.value = toSeconds();
});
</script>

<style scoped>
.rp-time-input__label {
  margin-bottom: 4px;
  font-weight: 800;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.rp-time-input__fields {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 0 12px;
}

.time-input {
  flex: 1 1 9em;
  max-width: 12em;
}
.time-text {
  flex: 3 1 12em;
}
</style>
