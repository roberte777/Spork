<template>
  <div class="sl-dock-wrap d-print-none">
    <div
      ref="target"
      class="sl-dock"
      :class="{ 'sl-dock--open': showDetails }"
    >
      <ShoppingListQuickAdd
        v-model="listItem"
        v-model:details="showDetails"
        :foods="foods"
        :labels="labels"
        :units="units"
        @save="$emit('save')"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * The add-item field docked at the bottom of the screen on phones, just above the tab bar, so it's
 * always within reach of a thumb. "Details" opens the fuller editor above the field.
 */
import { onClickOutside } from "@vueuse/core";
import ShoppingListQuickAdd from "./ShoppingListQuickAdd.vue";
import type { ShoppingListItemOut } from "~/lib/api/types/household";
import type { MultiPurposeLabelOut } from "~/lib/api/types/labels";
import type { IngredientFoodOut, IngredientUnitOut } from "~/lib/api/types/recipe";

// modelValue as reactive v-model
const listItem = defineModel<ShoppingListItemOut>({ required: true });

defineProps({
  labels: {
    type: Array as () => MultiPurposeLabelOut[],
    required: true,
  },
  units: {
    type: Array as () => IngredientUnitOut[],
    required: true,
  },
  foods: {
    type: Array as () => IngredientFoodOut[],
    required: true,
  },
});

defineEmits<{
  (e: "save"): void;
}>();

// The dock only grows when "more options" is open; otherwise it's just the add field
const showDetails = ref(false);

const target = ref();
// Autocomplete menus are teleported outside the dock, so selecting an item
// would otherwise register as an outside click and collapse the form
onClickOutside(target, () => showDetails.value = false, { ignore: [".v-overlay-container"] });
</script>

<style scoped>
/*
 * A solid strip of page background behind the dock and the tab bar (with a short fade at its top edge),
 * so list rows scrolling underneath never show between or behind them. It ignores taps; the dock takes
 * them.
 */
.sl-dock-wrap {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 5;
  padding: 22px max(10px, calc(50% - 260px)) calc(var(--sp-bottom-inset) - 8px);
  background: linear-gradient(to bottom, transparent, var(--sp-bg) 22px);
  pointer-events: none;
}

.sl-dock {
  max-height: calc(100dvh - var(--sp-bottom-inset) - var(--sp-topbar-height) - 16px);
  overflow-y: auto;
  padding: 6px;
  border-radius: 30px;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-md);
  pointer-events: auto;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) 120ms both;
}

.sl-dock--open {
  border-radius: var(--sp-radius-xl);
  padding: 10px;
}

/* The fuller editor sits above the field, closer to the middle of the screen */
.sl-dock--open :deep(.sl-quick) {
  flex-direction: column-reverse;
}

.sl-dock :deep(.sl-quick__field .v-field) {
  box-shadow: none;
  background: var(--sp-foam);
}
</style>
