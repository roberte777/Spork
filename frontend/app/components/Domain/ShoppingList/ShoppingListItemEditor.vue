<template>
  <div class="sl-editor">
    <div class="sl-editor__fields">
      <InputLabelType
        v-model="listItem.food"
        v-model:item-id="listItem.foodId!"
        :items="foods"
        :label="$t('shopping-list.food')"
        :icon="$globals.icons.foods"
        :autofocus="autoFocus === 'food'"
        create
        @create="createAssignFood"
      />
      <ShoppingListItemDetails
        v-model="listItem"
        :labels="labels"
        :units="units"
        @save="$emit('save')"
      />
    </div>
    <div class="sl-editor__actions">
      <v-btn
        variant="text"
        color="error"
        :prepend-icon="$globals.icons.delete"
        @click="$emit('delete')"
      >
        {{ $t("general.delete") }}
      </v-btn>
      <v-spacer />
      <v-btn
        variant="text"
        @click="$emit('cancel')"
      >
        {{ $t("general.cancel") }}
      </v-btn>
      <v-btn
        color="primary"
        :prepend-icon="$globals.icons.save"
        @click="$emit('save')"
      >
        {{ $t("general.save") }}
      </v-btn>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useShoppingListItemEditor } from "~/composables/shopping-list-page/use-shopping-list-item-editor";
import type { ShoppingListItemOut } from "~/lib/api/types/household";
import type { MultiPurposeLabelOut } from "~/lib/api/types/labels";
import type { IngredientFoodOut, IngredientUnitOut } from "~/lib/api/types/recipe";
import ShoppingListItemDetails from "./ShoppingListItemDetails.vue";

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

// const emit = defineEmits<["save", "cancel", "delete"]>();
defineEmits<{
  (e: "save" | "cancel" | "delete"): void;
}>();

const { createAssignFood } = useShoppingListItemEditor(listItem);

watch(
  () => listItem.value.quantity,
  (newQty) => {
    if (!newQty) {
      listItem.value.quantity = 0;
    }
  },
);

watch(
  () => listItem.value.food,
  (newFood) => {
    listItem.value.label = newFood?.label || null;
    listItem.value.labelId = listItem.value.label?.id || null;
  },
);

const autoFocus = computed(() => (!listItem.value.food && listItem.value.note ? "note" : "food"));
</script>

<style scoped>
.sl-editor {
  padding: 14px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 2px solid color-mix(in srgb, var(--sp-primary) 40%, transparent);
  box-shadow: var(--sp-shadow-md);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-editor__fields {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.sl-editor__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  margin-top: 14px;
}
</style>
