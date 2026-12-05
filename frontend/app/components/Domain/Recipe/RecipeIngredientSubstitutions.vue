<template>
  <v-menu
    v-if="hasSubstitutions"
    location="bottom start"
    max-width="360"
  >
    <template #activator="{ props: menuProps }">
      <!-- click, not hover alone: this is read in a kitchen, on a phone, where nothing hovers -->
      <v-btn
        v-bind="menuProps"
        icon
        variant="plain"
        :aria-label="$t('recipe.substitutions')"
        @click.stop
      >
        <v-icon>
          {{ $globals.icons.swapHorizontal }}
        </v-icon>
      </v-btn>
    </template>
    <v-card class="ingredient-substitutions">
      <header class="subs__head">
        <span class="sp-icon-tile sp-icon-tile--matcha subs__tile">
          <v-icon
            :icon="$globals.icons.swapHorizontal"
            size="18"
          />
        </span>
        <div class="subs__titles">
          <span class="subs__eyebrow sp-hand">{{ $t("recipe-page.substitutes") }}</span>
          <p
            v-if="foodName"
            class="subs__title"
          >
            {{ $t("recipe-page.substitutes-for", { food: foodName }) }}
          </p>
        </div>
      </header>
      <div
        v-for="section in sections"
        :key="section.key"
        class="subs__section"
        :class="{ 'food-substitutions': section.dimmed }"
      >
        <h3 class="substitution-header">
          {{ section.title }}
        </h3>
        <ul class="subs__list">
          <li
            v-for="substitution, i in section.items"
            :key="i"
            class="substitution"
          >
            <template v-if="substitution.substituteFood">
              <span class="substitution-primary">{{ substitutionFoodName(substitution, pluralFood) }}</span>
              <SafeMarkdown v-if="substitution.note" class="substitution-note" :source="substitution.note" />
            </template>
            <!-- with no food the note is the substitution itself, so it reads like one, the way
                 an ingredient with a note and no food renders bold rather than dimmed -->
            <SafeMarkdown v-else-if="substitution.note" class="substitution-primary" :source="substitution.note" />
          </li>
        </ul>
      </div>
    </v-card>
  </v-menu>
</template>

<script setup lang="ts">
import { substitutionFoodName, useFoodPlurality, useIngredientSubstitutions } from "~/composables/recipes";
import type { IngredientFoodSubstitution, RecipeIngredient } from "~/lib/api/types/recipe";

interface Props {
  ingredient: RecipeIngredient;
  scale?: number;
}

const props = withDefaults(defineProps<Props>(), {
  scale: 1,
});

const i18n = useI18n();
const foodName = computed(() => props.ingredient.food?.name || "");
const { recipeSubstitutions, foodSubstitutions, hasSubstitutions } = useIngredientSubstitutions(() => props.ingredient);

// a substitute stands in for the food at this line's quantity and unit, so it takes the same
// plural form the food itself does -- both sections alike, since they sit under the one line
const { shouldPluralizeFood } = useFoodPlurality();
const pluralFood = computed(() => shouldPluralizeFood(props.ingredient, props.scale));

interface SubstitutionSection {
  key: string;
  title: string;
  items: IngredientFoodSubstitution[];
  dimmed: boolean;
}

// what this recipe says comes first and at full strength; what the food suggests everywhere
// sits behind it, and says so, which is what makes the first heading need no qualifier
const sections = computed<SubstitutionSection[]>(() => [
  {
    key: "recipe",
    title: i18n.t("recipe.substitutions"),
    items: recipeSubstitutions.value,
    dimmed: false,
  },
  {
    key: "food",
    title: i18n.t("recipe.commonly-substituted-with"),
    items: foodSubstitutions.value,
    dimmed: true,
  },
].filter(section => section.items.length));
</script>

<style scoped>
.ingredient-substitutions {
  min-width: 240px;
  padding: 14px 16px 16px;
  font-size: 0.9375rem;
}

.subs__head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.subs__tile.sp-icon-tile {
  width: 34px;
  height: 34px;
  border-radius: 12px;
}

.subs__titles {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.subs__eyebrow {
  font-size: 1.25rem;
  line-height: 1;
  color: var(--sp-secondary-ink);
}

.subs__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.05rem;
  line-height: 1.25;
}

.subs__section + .subs__section {
  margin-top: 12px;
}

.substitution-header {
  margin: 0 0 4px;
  padding-bottom: 4px;
  border-bottom: 2px dashed var(--sp-line);
  font-family: var(--sp-font-body);
  font-weight: 800;
  font-size: 0.8125rem;
  letter-spacing: 0.01em;
  color: var(--sp-ink-muted);
}

.subs__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.substitution {
  position: relative;
  padding: 6px 0 6px 16px;
  line-height: 1.4;
}

/* a small matcha dot in front of each option */
.substitution::before {
  content: "";
  position: absolute;
  left: 2px;
  top: 0.95em;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--sp-secondary);
}

.substitution-primary {
  font-weight: 700;
}

.substitution-note {
  display: block;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.substitution-primary :deep(p),
.substitution-note :deep(p) {
  display: inline;
  margin: 0;
}

/* what the food suggests everywhere sits behind what this recipe says */
.food-substitutions .substitution::before {
  background: var(--sp-line-strong);
}

.food-substitutions .substitution-primary {
  font-weight: 600;
}
</style>
