<template>
  <div
    class="sl-quick"
    :class="{ 'sl-quick--open': showDetails }"
  >
    <v-combobox
      ref="inputRef"
      v-model="selected"
      v-model:search="search"
      class="sl-quick__field"
      :items="search ? filteredFoods : []"
      :item-title="foodName"
      return-object
      :custom-filter="() => true"
      :menu-props="{ location: menuDirection }"
      :label="$t('shopping-list.add-item')"
      :prepend-inner-icon="$globals.icons.createAlt"
      menu-icon=""
      variant="solo"
      rounded
      clearable
      hide-details
      hide-no-data
      autocapitalize="none"
      @update:model-value="onSelect"
      @keyup.enter="submit()"
    >
      <template #append-inner>
        <v-btn
          v-if="search?.trim()"
          class="sl-quick__add"
          color="primary"
          variant="flat"
          size="small"
          :icon="$globals.icons.check"
          :aria-label="$t('shopping-list.add-item-label', { item: search.trim() })"
          @click.stop="submit()"
        />
        <v-btn
          class="sl-quick__toggle"
          variant="text"
          size="small"
          :aria-label="showDetails ? $t('shopping-list.fewer-options') : $t('shopping-list.more-options')"
          :aria-expanded="showDetails"
          @click.stop="toggleDetails"
        >
          <span class="sl-quick__toggle-text">{{ $t("shopping-list.details") }}</span>
          <v-icon
            :icon="$globals.icons.chevronDown"
            class="sl-quick__chevron"
            size="20"
          />
        </v-btn>
      </template>
    </v-combobox>

    <div
      v-if="showDetails"
      class="sl-quick__details"
    >
      <ShoppingListItemDetails
        v-model="listItem"
        :labels="labels"
        :units="units"
        @save="submit()"
      />
      <div class="sl-quick__actions">
        <BaseButton
          v-if="search?.trim() && !pickedFood && !resolveFood(search, foods)"
          size="small"
          color="secondary"
          variant="tonal"
          :icon="$globals.icons.foods"
          :text="$t('shopping-list.save-as-new-food', { text: search.trim() })"
          @click="createFoodAndSubmit"
        />
        <v-spacer />
        <BaseButton
          save
          @click="submit()"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useFoodName, useFoodPlurality } from "~/composables/recipes/use-recipe-ingredients";
import { resolveFood, useShoppingListItemEditor } from "~/composables/shopping-list-page/use-shopping-list-item-editor";
import { useSearch } from "~/composables/use-search";
import type { IngredientFoodOut, ShoppingListItemOut } from "~/lib/api/types/household";
import type { MultiPurposeLabelOut } from "~/lib/api/types/labels";
import type { IngredientUnitOut } from "~/lib/api/types/recipe";
import ShoppingListItemDetails from "./ShoppingListItemDetails.vue";

const listItem = defineModel<ShoppingListItemOut>({ required: true });
const showDetails = defineModel<boolean>("details", { default: false });

const props = defineProps({
  foods: {
    type: Array as () => IngredientFoodOut[],
    required: true,
  },
  labels: {
    type: Array as () => MultiPurposeLabelOut[],
    required: true,
  },
  units: {
    type: Array as () => IngredientUnitOut[],
    required: true,
  },
});

const emit = defineEmits<{ (e: "save"): void }>();

const { createAssignFood } = useShoppingListItemEditor(listItem);

const { smAndDown } = useDisplay();
const menuDirection = computed(() => smAndDown.value ? "top" : "bottom");

const inputRef = ref<{ focus: () => void } | null>(null);
const selected = ref<IngredientFoodOut | string | null>(null);

function toggleDetails() {
  showDetails.value = !showDetails.value;
}
const { search, filtered: filteredFoods } = useSearch(computed(() => props.foods));

// Show suggestions the way the list will display the new item (no quantity or unit)
const { shouldPluralizeFood } = useFoodPlurality();
const usePlural = computed(() => shouldPluralizeFood({ quantity: 0 }));
function foodName(food: IngredientFoodOut | string) {
  return typeof food === "string" ? food : useFoodName(food, usePlural.value);
}

// Picking a suggestion is an explicit choice of that food; typing only updates the model with a string
const pickedFood = computed(() => selected.value && typeof selected.value === "object" ? selected.value : undefined);

// With the options open, picking a food only fills it in so the other fields can still be set before saving
function onSelect() {
  if (pickedFood.value && !showDetails.value) {
    submit();
  }
}

// Free text is a food only on an exact match; anything else is kept verbatim as a note,
// combined with anything typed in the note field
function submit(createdFood?: IngredientFoodOut) {
  const text = search.value?.trim() || "";
  const food = createdFood ?? pickedFood.value ?? resolveFood(text, props.foods);
  const note = food ? listItem.value.note : [text, listItem.value.note].filter(Boolean).join(", ");
  if (!food && !note) {
    return;
  }

  listItem.value.food = food ?? null;
  listItem.value.foodId = food?.id ?? null;
  if (food && !listItem.value.labelId) {
    listItem.value.label = food.label;
    listItem.value.labelId = food.labelId;
  }
  listItem.value.note = note;
  listItem.value.quantity ||= 0;
  emit("save");

  selected.value = null;
  search.value = "";
  inputRef.value?.focus();
}

async function createFoodAndSubmit() {
  await createAssignFood(search.value.trim());
  if (listItem.value.foodId) {
    submit(listItem.value.food as IngredientFoodOut);
  }
}
</script>

<style scoped>
.sl-quick {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.sl-quick__field :deep(.v-field) {
  --v-field-padding-start: 10px;
  min-height: 56px;
  font-size: 1.0625rem;
}

.sl-quick__field :deep(.v-field__prepend-inner > .v-icon) {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  opacity: 1;
}

.sl-quick__field :deep(.v-field__append-inner) {
  gap: 2px;
  align-items: center;
  padding-top: 0;
}

.sl-quick__add.v-btn {
  width: 36px;
  height: 36px;
  animation: sp-pop-in var(--sp-dur) var(--sp-ease-out);
}

.sl-quick__toggle.v-btn {
  min-width: 40px;
  padding: 0 8px;
  color: var(--sp-ink-muted);
}

.sl-quick__toggle-text {
  margin-inline-end: 2px;
}

.sl-quick__chevron {
  transition: transform var(--sp-dur) var(--sp-ease-pop);
}

.sl-quick--open .sl-quick__chevron {
  transform: rotate(180deg);
}

.sl-quick__details {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  animation: sp-rise-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-quick__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

@media (max-width: 959.98px) {
  .sl-quick__toggle-text {
    display: none;
  }
}
</style>
