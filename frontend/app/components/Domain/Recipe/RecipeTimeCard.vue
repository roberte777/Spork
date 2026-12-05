<template>
  <!-- Print: one plain line of text, nothing to tint or shadow -->
  <p
    v-if="small"
    class="recipe-times-plain"
  >
    <template
      v-for="(stat, i) in stats"
      :key="stat.key"
    >
      <span
        v-if="i > 0"
        aria-hidden="true"
      > · </span>
      <span class="recipe-times-plain__item"><strong>{{ stat.name }}</strong> {{ stat.value }}</span>
    </template>
  </p>
  <ul
    v-else-if="stats.length || $slots.default"
    class="recipe-stats"
  >
    <li
      v-for="(stat, i) in stats"
      :key="stat.key"
      class="recipe-stat"
      :style="{ '--i': i }"
    >
      <div class="recipe-stat__inner">
        <span
          class="recipe-stat__tile sp-icon-tile"
          :class="stat.tint"
        >
          <v-icon
            :icon="stat.icon"
            size="20"
          />
        </span>
        <span class="recipe-stat__text">
          <span class="recipe-stat__label">{{ stat.name }}</span>
          <span class="recipe-stat__value">{{ stat.value }}</span>
        </span>
      </div>
    </li>
    <slot />
  </ul>
</template>

<script setup lang="ts">
import { useRecipeTime } from "~/composables/recipes";

interface Props {
  prepTime?: string | null;
  totalTime?: string | null;
  performTime?: string | null;
  prepTimeSeconds?: number | null;
  totalTimeSeconds?: number | null;
  performTimeSeconds?: number | null;
  color?: string;
  /** Compact text-only version (used by the print view) */
  small?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  prepTime: null,
  totalTime: null,
  performTime: null,
  prepTimeSeconds: null,
  totalTimeSeconds: null,
  performTimeSeconds: null,
  color: "accent custom-transparent",
  small: false,
});

const i18n = useI18n();
const { $globals } = useNuxtApp();
const { recipeTimeDisplay } = useRecipeTime();

const totalTime = computed(() => recipeTimeDisplay(props.totalTimeSeconds, props.totalTime));
const prepTime = computed(() => recipeTimeDisplay(props.prepTimeSeconds, props.prepTime));
const performTime = computed(() => recipeTimeDisplay(props.performTimeSeconds, props.performTime));

/** Prep, cook, then total: the order things happen in */
const stats = computed(() => {
  const out: { key: string; name: string; value: string; icon: string; tint: string }[] = [];
  if (prepTime.value) {
    out.push({ key: "prep", name: i18n.t("recipe.prep-time"), value: prepTime.value, icon: $globals.icons.knife, tint: "sp-icon-tile--matcha" });
  }
  if (performTime.value) {
    out.push({ key: "cook", name: i18n.t("recipe.perform-time"), value: performTime.value, icon: $globals.icons.potSteam, tint: "sp-icon-tile--caramel" });
  }
  if (totalTime.value) {
    out.push({ key: "total", name: i18n.t("recipe.total-time"), value: totalTime.value, icon: $globals.icons.clockOutline, tint: "" });
  }
  return out;
});
</script>

<!-- Not scoped: RecipeYield renders a tile into the default slot with the same classes -->
<style>
.recipe-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(104px, 1fr));
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

/* Each tile sizes its own layout: icon above the text when narrow, beside it when there's room */
.recipe-stat {
  container: recipe-stat / inline-size;
  min-width: 0;
  padding: 12px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-xs);
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
  animation-delay: calc(var(--i, 0) * 60ms + 120ms);
}

.recipe-stat__inner {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.recipe-stat__tile.sp-icon-tile {
  width: 34px;
  height: 34px;
  border-radius: 12px;
}

.recipe-stat__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.recipe-stat__label {
  font-size: 0.8125rem;
  font-weight: 700;
  line-height: 1.3;
  color: var(--sp-ink-muted);
}

.recipe-stat__value {
  font-size: 1rem;
  font-weight: 800;
  line-height: 1.3;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

@container recipe-stat (min-width: 136px) {
  .recipe-stat__inner {
    flex-direction: row;
    align-items: center;
    gap: 12px;
  }
}

.recipe-times-plain {
  margin: 0;
  font-size: 14px;
}

.recipe-times-plain__item {
  white-space: nowrap;
}

@media print {
  .recipe-stat {
    border-color: #ccc;
    background: none;
  }

  .recipe-stat__tile {
    display: none !important;
  }
}
</style>
