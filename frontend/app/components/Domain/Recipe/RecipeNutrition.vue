<template>
  <div
    v-if="valueNotNull || edit"
    class="rp-nutri"
    :class="{ 'rp-nutri--edit': edit, 'sp-paper': !edit }"
  >
    <header class="rp-nutri__head">
      <h2 class="rp-nutri__title">
        {{ $t("recipe.nutrition") }}
      </h2>
      <span class="rp-nutri__per">{{ $t("recipe.per-serving") }}</span>
    </header>

    <div
      v-if="edit"
      class="rp-nutri__fields"
    >
      <v-number-input
        v-for="(item, key) in modelValue"
        :key="key"
        :model-value="parseNutritionValue(modelValue[key])"
        :label="labels[key].label"
        :suffix="labels[key].suffix"
        density="compact"
        autocomplete="off"
        hide-details
        inset
        :precision="null"
        :min="0"
        @update:model-value="updateValue(key, $event)"
      />
    </div>

    <dl
      v-if="showViewer"
      class="rp-nutri__rows"
    >
      <div
        v-for="(item, key) in renderedList"
        :key="key"
        class="rp-nutri__row"
        :class="{ 'rp-nutri__row--lead': key === 'calories' }"
      >
        <dt>{{ item.label }}</dt>
        <dd>
          <span class="rp-nutri__value">{{ item.value }}</span>
          <span
            v-if="item.suffix && key !== 'calories'"
            class="rp-nutri__suffix"
          > {{ item.suffix }}</span>
        </dd>
      </div>
    </dl>
  </div>
</template>

<script setup lang="ts">
import { parseNutritionValue, useNutritionLabels } from "~/composables/recipes";
import type { Nutrition } from "~/lib/api/types/recipe";
import type { NutritionLabelType } from "~/composables/recipes/use-recipe-nutrition";

interface Props {
  edit?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  edit: true,
});

const modelValue = defineModel<Nutrition>({ required: true });

const { labels } = useNutritionLabels();
const valueNotNull = computed(() => {
  let key: keyof Nutrition;
  for (key in modelValue.value) {
    if (modelValue.value[key] !== null) {
      return true;
    }
  }
  return false;
});

const showViewer = computed(() => !props.edit && valueNotNull.value);

function updateValue(key: number | string, value: number | null) {
  modelValue.value = { ...modelValue.value, [key]: value?.toString() ?? null };
}

// Build a new list that only contains nutritional information that has a value
const renderedList = computed(() => {
  return Object.entries(labels).reduce((item: NutritionLabelType, [key, label]) => {
    if (modelValue.value[key]?.trim()) {
      item[key] = {
        ...label,
        value: modelValue.value[key],
      };
    }
    return item;
  }, {});
});
</script>

<style scoped>
.rp-nutri:not(.rp-nutri--edit) {
  padding: 18px 22px 16px;
}

.rp-nutri__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 8px;
  border-bottom: 6px solid var(--sp-ink);
}

.rp-nutri__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 650;
  font-size: 1.45rem;
  line-height: 1.15;
}

.rp-nutri__per {
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.rp-nutri__rows {
  margin: 0;
}

.rp-nutri__row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 7px 0;
  border-bottom: 1px solid var(--sp-line);
  font-size: 0.9375rem;
}

.rp-nutri__row:last-child {
  border-bottom: 0;
}

.rp-nutri__row dt {
  font-weight: 700;
}

.rp-nutri__row dd {
  margin: 0;
  text-align: end;
  font-variant-numeric: tabular-nums;
}

.rp-nutri__value {
  font-weight: 800;
}

.rp-nutri__suffix {
  margin-inline-start: 0.3em;
  color: var(--sp-ink-muted);
}

/* Calories lead the label, a size up, with a heavier rule beneath */
.rp-nutri__row--lead {
  padding: 8px 0 10px;
  border-bottom: 3px solid var(--sp-ink);
  font-size: 1.15rem;
}

.rp-nutri__row--lead dt,
.rp-nutri__row--lead .rp-nutri__value {
  font-family: var(--sp-font-display);
  font-weight: 650;
}

.rp-nutri--edit .rp-nutri__head {
  border-bottom-width: 3px;
}

.rp-nutri__fields {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 200px), 1fr));
  gap: 12px;
  margin-top: 14px;
}
</style>
