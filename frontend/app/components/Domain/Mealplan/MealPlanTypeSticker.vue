<template>
  <span
    class="sp-sticker mp-type-sticker"
    :class="tint === 'blush' ? '' : `sp-sticker--${tint}`"
  >
    <slot>{{ $t(`meal-plan.${type}`) }}</slot>
  </span>
</template>

<script setup lang="ts">
/**
 * A meal type as a pastel sticker ("Breakfast" on caramel, "Lunch" on matcha…). Each type keeps
 * the same colour everywhere in the planner.
 */
import { getMealTypeTint } from "~/composables/use-group-mealplan";
import type { PlanEntryType } from "~/lib/api/types/meal-plan";

const props = defineProps<{
  type: PlanEntryType;
}>();

const tint = computed(() => getMealTypeTint(props.type));
</script>

<style scoped>
.mp-type-sticker {
  font-size: 0.8125rem;
  padding: 0.2em 0.75em;
  white-space: nowrap;
}
</style>
