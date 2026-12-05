<template>
  <div
    class="mp-type-picker"
    role="radiogroup"
    :aria-label="label || $t('meal-plan.meal-type')"
  >
    <button
      v-for="option in options"
      :key="option.value"
      type="button"
      role="radio"
      class="mp-type-picker__option"
      :class="{ 'mp-type-picker__option--on': option.value === type }"
      :aria-checked="option.value === type"
      @click="type = option.value"
    >
      <MealPlanTypeSticker :type="option.value">
        <v-icon
          v-if="option.value === type"
          :icon="$globals.icons.check"
          size="15"
        />
        {{ option.text }}
      </MealPlanTypeSticker>
    </button>
  </div>
</template>

<script setup lang="ts">
/**
 * Choose a meal type from a row of stickers. The chosen one is raised, ticked and ringed.
 */
import MealPlanTypeSticker from "./MealPlanTypeSticker.vue";
import { usePlanTypeOptions } from "~/composables/use-group-mealplan";
import type { PlanEntryType } from "~/lib/api/types/meal-plan";

defineProps<{
  label?: string;
}>();

const type = defineModel<PlanEntryType>({ required: true });
const options = usePlanTypeOptions();
</script>

<style scoped>
.mp-type-picker {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 6px;
}

.mp-type-picker__option {
  position: relative;
  display: inline-flex;
  min-height: 36px;
  align-items: center;
  padding: 0;
  border: 0;
  border-radius: var(--sp-radius-pill);
  background: transparent;
  font: inherit;
  transition: transform var(--sp-dur-fast) var(--sp-ease-pop);
}

/* a finger-sized target around the sticker */
.mp-type-picker__option::before {
  content: "";
  position: absolute;
  inset: -4px -2px;
}

.mp-type-picker__option:active {
  transform: scale(var(--sp-press-scale));
}

/* full-strength stickers: each type's -ink text on its own tint passes AA in both themes */
.mp-type-picker__option :deep(.sp-sticker) {
  font-size: 0.875rem;
  padding: 0.4em 0.95em;
}

.mp-type-picker__option--on :deep(.sp-sticker) {
  opacity: 1;
  transform: rotate(0deg) scale(1.06);
  box-shadow:
    0 0 0 2px var(--sp-surface),
    0 0 0 4px var(--sp-sticker-ink),
    var(--sp-shadow-sm);
}

.mp-type-picker__option:focus-visible {
  outline: none;
}

.mp-type-picker__option:focus-visible :deep(.sp-sticker) {
  box-shadow: var(--sp-focus-ring);
}
</style>
