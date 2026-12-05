<template>
  <article class="sp-suggest">
    <RecipeCardMobile
      is-flat
      :name="recipe.name"
      :description="recipe.description || ''"
      :slug="recipe.slug"
      :rating="recipe.rating ?? 0"
      :image="recipe.image ?? undefined"
      :tags="recipe.tags"
      :recipe-id="recipe.id"
      :total-time-seconds="recipe.totalTimeSeconds"
      :total-time="recipe.totalTime"
    />
    <template v-for="(organizer, idx) in missingOrganizers">
      <div
        v-if="organizer.show"
        :key="idx"
        class="sp-suggest__row"
      >
        <span class="sp-suggest__label">{{ $t("recipe-finder.missing") }}</span>
        <button
          v-for="item in organizer.items"
          :key="item.item.id"
          type="button"
          class="sp-sticker sp-suggest__item"
          :class="[organizer.type === 'food' ? 'sp-sticker--caramel' : 'sp-sticker--lavender', { 'sp-suggest__item--on': item.selected }]"
          :aria-pressed="item.selected ? 'true' : 'false'"
          :disabled="disableCheckbox"
          :aria-label="$t('recipe-finder.i-have-this', { name: organizer.getLabel(item.item) })"
          :title="$t('recipe-finder.i-have-this', { name: organizer.getLabel(item.item) })"
          @click="handleCheckbox(item)"
        >
          <v-icon
            :icon="item.selected ? $globals.icons.check : $globals.icons.createAlt"
            size="15"
          />
          {{ organizer.getLabel(item.item) }}
        </button>
      </div>
    </template>
    <!-- foods the recipe calls for that the user doesn't have, and what covers them. no
         checkbox: the point is that nothing needs adding to the search -->
    <div
      v-if="substitutedFoods?.length"
      class="sp-suggest__row"
    >
      <span class="sp-suggest__label">{{ $t("recipe-finder.substituting") }}</span>
      <span
        v-for="(substituted, idx) in substitutedFoods"
        :key="idx"
        class="sp-sticker sp-sticker--matcha"
      >
        <v-icon
          :icon="$globals.icons.swapHorizontal"
          size="15"
        />
        {{ $t("recipe-finder.substitute-for-food", {
          substitute: foodLabel(substituted.substituteFood),
          food: foodLabel(substituted.food),
        }) }}
      </span>
    </div>
  </article>
</template>

<script setup lang="ts">
import RecipeCardMobile from "./RecipeCardMobile.vue";
import type {
  IngredientFoodOut,
  IngredientFoodSummary,
  RecipeSuggestionSubstitutedFood,
  RecipeSummary,
  ToolOut,
} from "~/lib/api/types/recipe";

interface Organizer {
  type: "food" | "tool";
  item: IngredientFoodOut | ToolOut;
  selected: boolean;
}

interface Props {
  recipe: RecipeSummary;
  missingFoods?: IngredientFoodOut[] | null;
  missingTools?: ToolOut[] | null;
  substitutedFoods?: RecipeSuggestionSubstitutedFood[] | null;
  disableCheckbox?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  missingFoods: null,
  missingTools: null,
  substitutedFoods: null,
  disableCheckbox: false,
});

// same label rule the missing-food chips use
function foodLabel(food: IngredientFoodOut | IngredientFoodSummary) {
  return food.pluralName || food.name;
}

const emit = defineEmits<{
  "add-food": [food: IngredientFoodOut];
  "remove-food": [food: IngredientFoodOut];
  "add-tool": [tool: ToolOut];
  "remove-tool": [tool: ToolOut];
}>();

const { $globals } = useNuxtApp();
const missingOrganizers = computed(() => [
  {
    type: "food",
    show: props.missingFoods?.length,
    icon: $globals.icons.foods,
    items: props.missingFoods
      ? props.missingFoods.map((food) => {
          return reactive({ type: "food", item: food, selected: false } as Organizer);
        })
      : [],
    getLabel: (item: IngredientFoodOut) => item.pluralName || item.name,
  },
  {
    type: "tool",
    show: props.missingTools?.length,
    icon: $globals.icons.tools,
    items: props.missingTools
      ? props.missingTools.map((tool) => {
          return reactive({ type: "tool", item: tool, selected: false } as Organizer);
        })
      : [],
    getLabel: (item: ToolOut) => item.name,
  },
]);

function handleCheckbox(organizer: Organizer) {
  if (props.disableCheckbox) {
    return;
  }

  organizer.selected = !organizer.selected;
  if (organizer.selected) {
    if (organizer.type === "food") {
      emit("add-food", organizer.item as IngredientFoodOut);
    }
    else {
      emit("add-tool", organizer.item as ToolOut);
    }
  }
  else {
    if (organizer.type === "food") {
      emit("remove-food", organizer.item as IngredientFoodOut);
    }
    else {
      emit("remove-tool", organizer.item as ToolOut);
    }
  }
}
</script>

<style scoped>
.sp-suggest {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 8px 10px 12px 8px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
}

.sp-suggest__row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 6px;
  margin-left: 6px;
  padding-top: 10px;
  border-top: 2px dashed var(--sp-line);
}

.sp-suggest__label {
  margin-right: 4px;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.3rem;
  line-height: 1;
  color: var(--sp-ink-muted);
}

.sp-suggest__item {
  min-height: 32px;
  border: 0;
  cursor: pointer;
}

.sp-suggest__item:disabled {
  cursor: progress;
  opacity: 0.7;
}

/* Ticked: "I have this" */
.sp-suggest__item--on {
  --sp-sticker-bg: var(--sp-secondary-soft);
  --sp-sticker-ink: var(--sp-secondary-ink);
}
</style>
