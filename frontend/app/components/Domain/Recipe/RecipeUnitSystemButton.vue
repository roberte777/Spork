<template>
  <v-menu
    :disabled="!hasConvertibleIngredients"
    location="bottom end"
    offset="8"
  >
    <template #activator="{ props: activatorProps }">
      <v-btn
        class="rp-units"
        variant="text"
        :disabled="!hasConvertibleIngredients"
        :append-icon="$globals.icons.chevronDown"
        :aria-label="`${$t('recipe-page.units')}: ${activeLabel}`"
        v-bind="activatorProps"
      >
        <v-icon
          :icon="$globals.icons.units"
          size="18"
          start
        />
        <span class="rp-units__label">{{ $t("recipe-page.units") }}</span>
        <span class="rp-units__value">{{ activeLabel }}</span>
      </v-btn>
    </template>
    <v-list density="compact">
      <v-list-item
        v-for="option in options"
        :key="option.key"
        :active="option.value === unitSystem"
        color="primary"
        @click="unitSystem = option.value"
      >
        <v-list-item-title>{{ option.text }}</v-list-item-title>
      </v-list-item>
    </v-list>
  </v-menu>
</template>

<script setup lang="ts">
import { canConvertIngredient, useUnitSystem } from "~/composables/recipes";
import type { UnitSystem } from "~/composables/recipes/unit-systems";
import type { RecipeOut } from "~/lib/api/types/recipe";

const props = defineProps<{ recipe: RecipeOut }>();

const i18n = useI18n();
const { unitSystem } = useUnitSystem();

/**
 * Readers call US customary "imperial", so that's what the labels say. The stored value stays
 * `us`, which is what the units actually are, and leaves `imperial` free should a genuine
 * imperial ladder ever be added.
 */
const options = computed<{ key: string; value: UnitSystem | null; text: string }[]>(() => [
  { key: "as-written", value: null, text: i18n.t("recipe.unit-system.as-written") },
  { key: "metric", value: "metric", text: i18n.t("recipe.unit-system.metric-with-hint") },
  { key: "us", value: "us", text: i18n.t("recipe.unit-system.imperial-with-hint") },
]);

const activeLabel = computed(() => {
  switch (unitSystem.value) {
    case "metric":
      return i18n.t("recipe.unit-system.metric");
    case "us":
      return i18n.t("recipe.unit-system.imperial");
    default:
      return i18n.t("recipe.unit-system.as-written");
  }
});

// Disabled when nothing on the recipe carries the standardization data conversion needs, so the
// control stays in place — the reader can see units are a thing here — but never does nothing
// when used.
const hasConvertibleIngredients = computed(() =>
  props.recipe.recipeIngredient.some(canConvertIngredient),
);
</script>

<style scoped>
.rp-units.v-btn {
  height: 40px;
  padding: 0 12px;
  color: var(--sp-ink);
  font-weight: 700;
  font-size: 0.9375rem;
}

.rp-units__label {
  margin-inline-end: 6px;
  font-weight: 600;
  color: var(--sp-ink-muted);
}

.rp-units__value {
  font-weight: 800;
}

/* Phones: the ruler icon says "units" well enough; keeps the row on one line */
@media (max-width: 599.98px) {
  .rp-units__label {
    display: none;
  }

  .rp-units.v-btn {
    padding: 0 6px 0 8px;
  }

  .rp-units.v-btn :deep(.v-btn__append) {
    margin-inline-start: 2px;
  }
}
</style>
