<template>
  <MealPlanServingsStepper
    v-model="scale"
    :recipe-servings="recipeServings"
    :name="meal.recipe?.name ?? ''"
  />
</template>

<script setup lang="ts">
import MealPlanServingsStepper from "./MealPlanServingsStepper.vue";
import type { useMealplans } from "~/composables/use-group-mealplan";
import { useMealPlanScale } from "~/composables/use-mealplan-scale";
import type { PlanEntryOut } from "~/lib/api/types/meal-plan";

const props = defineProps<{
  meal: PlanEntryOut;
  actions: ReturnType<typeof useMealplans>["actions"];
}>();

const { scale, recipeServings } = useMealPlanScale(
  () => props.meal,
  payload => props.actions.updateOne(payload),
);
</script>
