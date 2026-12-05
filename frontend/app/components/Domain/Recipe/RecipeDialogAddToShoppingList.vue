<template>
  <div v-if="dialog">
    <BaseDialog
      v-if="shoppingListDialog && ready"
      v-model="dialog"
      bottom-sheet
      :title="$t('recipe.add-to-list')"
      :icon="$globals.icons.cartCheck"
    >
      <v-card-text class="rp-lists">
        <div class="rp-lists__bar">
          <p class="rp-lists__label">
            {{ $t("recipe-page.shopping-pick-list") }}
          </p>
          <v-checkbox
            v-model="preferences.viewAllLists"
            hide-details
            density="compact"
            :label="$t('general.show-all')"
            @click="setShowAllToggled()"
          />
        </div>
        <BaseEmptyState
          v-if="!filteredShoppingLists.length && !newListForm.show"
          compact
          doodle="tote"
          :message="$t('shopping-list.no-shopping-lists-found')"
        />
        <template v-else>
          <ul class="rp-lists__list">
            <li
              v-for="(list, i) in filteredShoppingLists"
              :key="list.id"
              class="sp-stagger-item"
              :style="{ '--i': i }"
            >
              <button
                type="button"
                class="rp-lists__item sp-press"
                @click="openShoppingListIngredientDialog(list)"
              >
                <span class="sp-icon-tile sp-icon-tile--matcha rp-lists__tile">
                  <v-icon
                    :icon="$globals.icons.cartCheck"
                    size="20"
                  />
                </span>
                <span class="rp-lists__name">{{ list.name }}</span>
                <v-icon
                  :icon="$globals.icons.chevronRight"
                  class="rp-lists__chevron"
                />
              </button>
            </li>
          </ul>
        </template>

        <v-expand-transition>
          <div
            v-if="newListForm.show"
            class="rp-lists__new"
          >
            <v-text-field
              v-model="newListForm.name"
              :label="$t('shopping-list.new-list-name')"
              :loading="newListForm.loading"
              autofocus
              hide-details
              @keyup.enter="createAndOpenList"
            />
            <div class="d-flex justify-end mt-2 ga-2">
              <v-btn
                variant="text"
                @click="resetNewListForm"
              >
                {{ $t("general.cancel") }}
              </v-btn>
              <v-btn
                variant="flat"
                color="primary"
                :disabled="!newListForm.name.trim()"
                :loading="newListForm.loading"
                @click="createAndOpenList"
              >
                {{ $t("general.create") }}
              </v-btn>
            </div>
          </div>
        </v-expand-transition>
      </v-card-text>
      <template #card-actions>
        <v-btn
          variant="text"
          @click="dialog = false"
        >
          {{ $t("general.cancel") }}
        </v-btn>
        <div class="rp-lists__actions">
          <v-btn
            v-if="!newListForm.show"
            variant="tonal"
            color="secondary"
            :prepend-icon="$globals.icons.create"
            @click="newListForm.show = true"
          >
            {{ $t("shopping-list.new-list") }}
          </v-btn>
        </div>
      </template>
    </BaseDialog>
    <BaseDialog
      v-if="shoppingListIngredientDialog"
      v-model="dialog"
      :title="selectedShoppingList?.name || $t('recipe.add-to-list')"
      :icon="$globals.icons.cartCheck"
      width="760"
      :submit-text="$t('recipe.add-to-list')"
      can-submit
      @submit="addRecipesToList()"
    >
      <div class="rp-pick">
        <div class="rp-pick__bar">
          <p class="rp-pick__label">
            {{ $t("recipe-page.shopping-choose-items") }}
          </p>
          <div class="rp-pick__bulk">
            <v-btn
              variant="text"
              size="small"
              :prepend-icon="$globals.icons.checkboxMultipleBlankOutline"
              @click="bulkCheckIngredients(false)"
            >
              {{ $t('shopping-list.uncheck-all-items') }}
            </v-btn>
            <v-btn
              variant="tonal"
              color="secondary"
              size="small"
              :prepend-icon="$globals.icons.checkboxMultipleMarkedOutline"
              @click="bulkCheckIngredients(true)"
            >
              {{ $t('shopping-list.check-all-items') }}
            </v-btn>
          </div>
        </div>
        <section
          v-for="(recipeSection, recipeSectionIndex) in recipeIngredientSections"
          :key="recipeSection.recipeId + recipeSectionIndex"
          class="rp-pick__recipe"
        >
          <header
            v-if="recipeIngredientSections.length > 1"
            class="rp-pick__recipe-head"
          >
            <h3 class="rp-pick__recipe-name">
              {{ recipeSection.recipeName }}
            </h3>
            <p
              v-if="recipeSection.parentRecipe?.name"
              class="rp-pick__note"
            >
              <v-icon
                :icon="$globals.icons.potSteam"
                size="16"
              />
              {{ $t("shopping-list.ingredient-of-recipe", { recipe: recipeSection.parentRecipe.name }) }}
            </p>
            <!-- TODO: make this editable in the dialog and visible on single-recipe lists -->
            <p
              v-if="recipeSection.recipeScale > 1"
              class="rp-pick__note"
            >
              {{ $t("recipe.quantity") }}: {{ recipeSection.recipeScale }}
            </p>
          </header>
          <div
            v-for="(ingredientSection, ingredientSectionIndex) in recipeSection.ingredientSections"
            :key="recipeSection.recipeId + recipeSectionIndex + ingredientSectionIndex"
          >
            <h4
              v-if="ingredientSection.sectionName"
              class="rp-pick__section"
            >
              {{ ingredientSection.sectionName }}
            </h4>
            <ul class="rp-pick__grid">
              <li
                v-for="(ingredientData, i) in ingredientSection.ingredients"
                :key="recipeSection.recipeId + recipeSectionIndex + ingredientSectionIndex + i"
                class="rp-pick__item"
                :class="{ 'rp-pick__item--off': !ingredientData.checked }"
                @click="($event.target as HTMLElement).closest('input, a, button') || (ingredientData.checked = !ingredientData.checked)"
              >
                <RecipePageCheckbox
                  :model-value="ingredientData.checked"
                  :label="stripCheckboxGlyphs(parseIngredientText(ingredientData.ingredient, recipeSection.recipeScale, false))"
                  @update:model-value="ingredientData.checked = $event"
                />
                <div
                  :key="`${ingredientData.ingredient?.quantity || 'no-qty'}-${i}`"
                  class="rp-pick__text"
                >
                  <RecipeIngredientListItem
                    :ingredient="ingredientData.ingredient"
                    :scale="recipeSection.recipeScale"
                  />
                </div>
              </li>
            </ul>
          </div>
        </section>
      </div>
    </BaseDialog>
  </div>
</template>

<script setup lang="ts">
import { toRefs } from "@vueuse/core";
import { useUserApi } from "~/composables/api";
import { useIngredientTextParser } from "~/composables/recipes";
import { useNewShoppingListForm } from "~/composables/shopping-list-page/use-add-to-shopping-list-dialog";
import { alert } from "~/composables/use-toast";
import { useShoppingListPreferences } from "~/composables/use-users/preferences";
import type { RecipeIngredient, ShoppingListAddRecipeParamsBulk, ShoppingListSummary } from "~/lib/api/types/household";
import type { RecipeOut, RecipeDraft, RecipeSummary } from "~/lib/api/types/recipe";
import RecipeIngredientListItem from "./RecipeIngredientListItem.vue";
import RecipePageCheckbox from "./RecipePage/RecipePageParts/RecipePageCheckbox.vue";
import { stripCheckboxGlyphs } from "~/lib/recipe/ingredient-text";

/** Ingredients are fetched on demand when the caller only has a summary. */
export type RecipeWithScale = RecipeSummary & {
  recipeIngredient?: RecipeOut["recipeIngredient"];
  scale: number;
};

export interface ShoppingListIngredient {
  checked: boolean;
  ingredient: RecipeIngredient;
}

export interface ShoppingListIngredientSection {
  sectionName: string;
  ingredients: ShoppingListIngredient[];
}

export interface ShoppingListRecipeIngredientSection {
  recipeId: string;
  recipeName: string;
  recipeScale: number;
  ingredientSections: ShoppingListIngredientSection[];
  parentRecipe?: Pick<RecipeDraft, "name">;
}

interface Props {
  recipes?: RecipeWithScale[];
  shoppingLists?: ShoppingListSummary[];
}
const props = withDefaults(defineProps<Props>(), {
  recipes: undefined,
  shoppingLists: () => [],
});

const emit = defineEmits<{
  "list-created": [list: ShoppingListSummary];
}>();

const dialog = defineModel<boolean>({ default: false });

const i18n = useI18n();
const auth = useSporkAuth();
const api = useUserApi();
const preferences = useShoppingListPreferences();
const { parseIngredientText } = useIngredientTextParser();
const router = useRouter();
const { form: newListForm, reset: resetNewListForm, create: createShoppingList } = useNewShoppingListForm();
const ready = ref(false);

// Capture values at initialization to avoid reactive updates
const currentHouseholdSlug = ref("");
const filteredShoppingLists = ref<ShoppingListSummary[]>([]);

const state = reactive({
  shoppingListDialog: false,
  shoppingListIngredientDialog: false,
  shoppingListShowAllToggled: false,
});

const { shoppingListDialog, shoppingListIngredientDialog, shoppingListShowAllToggled: _shoppingListShowAllToggled } = toRefs(state);

const recipeIngredientSections = ref<ShoppingListRecipeIngredientSection[]>([]);
const selectedShoppingList = ref<ShoppingListSummary | null>(null);

watch([dialog, () => preferences.value.viewAllLists], () => {
  if (dialog.value) {
    currentHouseholdSlug.value = auth.user.value?.householdSlug || "";
    filteredShoppingLists.value = props.shoppingLists.filter(
      list => preferences.value.viewAllLists || list.userId === auth.user.value?.id,
    );

    if (filteredShoppingLists.value.length === 1 && !state.shoppingListShowAllToggled) {
      selectedShoppingList.value = filteredShoppingLists.value[0];
      openShoppingListIngredientDialog(selectedShoppingList.value);
    }
    else {
      state.shoppingListDialog = true;
      ready.value = true;
    }
  }
  else if (!dialog.value) {
    initState();
  }
});

function buildIngredientSections(ingredients: ShoppingListIngredient[]): ShoppingListIngredientSection[] {
  let currentTitle = "";
  const onHandIngs: ShoppingListIngredient[] = [];
  const sections = ingredients.reduce((acc, ing) => {
    if (ing.ingredient.title) {
      currentTitle = ing.ingredient.title;
    }

    if (!acc.length || currentTitle !== acc[acc.length - 1].sectionName) {
      if (acc.length) {
        acc[acc.length - 1].ingredients.push(...onHandIngs);
        onHandIngs.length = 0;
      }
      acc.push({ sectionName: currentTitle, ingredients: [] });
    }

    const householdsWithFood = ing.ingredient?.food?.householdsWithIngredientFood || [];
    if (householdsWithFood.includes(currentHouseholdSlug.value)) {
      onHandIngs.push(ing);
      return acc;
    }

    acc[acc.length - 1].ingredients.push(ing);
    return acc;
  }, [] as ShoppingListIngredientSection[]);

  if (sections.length) {
    sections[sections.length - 1].ingredients.push(...onHandIngs);
  }
  return sections;
}

async function consolidateRecipesIntoSections(recipes: RecipeWithScale[]) {
  const recipeSectionMap = new Map<string, ShoppingListRecipeIngredientSection>();

  function addSubRecipeToMap(ing: RecipeIngredient, parentQuantity: number, parentScale: number, parentRecipe: Pick<RecipeDraft, "name">) {
    const subRecipe = ing.referencedRecipe!;
    const key = subRecipe.id || subRecipe.slug || "";
    const ownIngs: ShoppingListIngredient[] = [];
    const subRefIngs: RecipeIngredient[] = [];

    for (const subIng of subRecipe.recipeIngredient ?? []) {
      if (subIng.referencedRecipe) {
        subRefIngs.push(subIng);
      }
      else {
        const householdsWithFood = subIng.food?.householdsWithIngredientFood || [];
        ownIngs.push({
          checked: !householdsWithFood.includes(currentHouseholdSlug.value),
          ingredient: subIng,
        });
      }
    }

    recipeSectionMap.set(key, {
      recipeId: subRecipe.id || "",
      recipeName: subRecipe.name || "",
      recipeScale: parentQuantity * parentScale,
      ingredientSections: buildIngredientSections(ownIngs),
      parentRecipe,
    });

    subRefIngs.forEach(subIng => addSubRecipeToMap(subIng, (ing.quantity || 1) * (subIng.quantity || 1), parentScale, subRecipe));
  }

  for (const recipe of recipes) {
    if (!recipe.slug) {
      continue;
    }

    if (recipeSectionMap.has(recipe.slug)) {
      const existingSection = recipeSectionMap.get(recipe.slug);
      if (existingSection) {
        existingSection.recipeScale += recipe.scale;
      }
      continue;
    }

    let recipeData: RecipeOut | RecipeWithScale = recipe;
    if (!(recipe.id && recipe.name && recipe.recipeIngredient)) {
      const { data } = await api.recipes.getOne(recipe.slug);
      if (!data) {
        continue;
      }
      recipeData = data;
    }

    const recipeIngredient = recipeData.recipeIngredient ?? [];
    if (!recipeIngredient.length) {
      continue;
    }

    const ownIngs: ShoppingListIngredient[] = [];
    const subRefIngs: RecipeIngredient[] = [];
    recipeIngredient.forEach((ing) => {
      if (ing.referencedRecipe) {
        subRefIngs.push(ing);
      }
      else {
        const householdsWithFood = ing.food?.householdsWithIngredientFood || [];
        ownIngs.push({
          checked: !householdsWithFood.includes(currentHouseholdSlug.value),
          ingredient: ing,
        });
      }
    });

    recipeSectionMap.set(recipe.slug, {
      recipeId: recipeData.id,
      recipeName: recipeData.name,
      recipeScale: recipe.scale,
      ingredientSections: buildIngredientSections(ownIngs),
    });

    subRefIngs.forEach(ing => addSubRecipeToMap(ing, ing.quantity || 1, recipe.scale, recipeData));
  }

  recipeIngredientSections.value = Array.from(recipeSectionMap.values());
}

async function createAndOpenList() {
  const list = await createShoppingList();
  if (!list) {
    return;
  }

  filteredShoppingLists.value.push(list);
  // the parent owns `shoppingLists`, which this dialog re-filters from every time it's opened
  emit("list-created", list);

  await openShoppingListIngredientDialog(list);
}

function initState() {
  state.shoppingListDialog = false;
  state.shoppingListIngredientDialog = false;
  state.shoppingListShowAllToggled = false;
  recipeIngredientSections.value = [];
  selectedShoppingList.value = null;
  resetNewListForm();
}

initState();

async function openShoppingListIngredientDialog(list: ShoppingListSummary) {
  if (!props.recipes?.length) {
    return;
  }

  selectedShoppingList.value = list;
  await consolidateRecipesIntoSections(props.recipes);
  state.shoppingListDialog = false;
  state.shoppingListIngredientDialog = true;
}

function setShowAllToggled() {
  state.shoppingListShowAllToggled = true;
}

function bulkCheckIngredients(value = true) {
  recipeIngredientSections.value.forEach((recipeSection) => {
    recipeSection.ingredientSections.forEach((ingSection) => {
      ingSection.ingredients.forEach((ing) => {
        ing.checked = value;
      });
    });
  });
}

async function addRecipesToList() {
  if (!selectedShoppingList.value) {
    return;
  }

  const recipeData: ShoppingListAddRecipeParamsBulk[] = [];
  recipeIngredientSections.value.forEach((section) => {
    const ingredients: RecipeIngredient[] = [];
    section.ingredientSections.forEach((ingSection) => {
      ingSection.ingredients.forEach((ing) => {
        if (ing.checked) {
          ingredients.push(ing.ingredient);
        }
      });
    });

    if (!ingredients.length) {
      return;
    }

    recipeData.push(
      {
        recipeId: section.recipeId,
        recipeIncrementQuantity: section.recipeScale,
        recipeIngredients: ingredients,
      },
    );
  });
  const listId = selectedShoppingList.value.id;
  const { error } = await api.shopping.lists.addRecipes(listId, recipeData);
  // eslint-disable-next-line @typescript-eslint/no-unused-expressions
  error
    ? alert.error(i18n.t("recipe.failed-to-add-recipes-to-list"))
    : alert.success(i18n.t("recipe.successfully-added-to-list"), null, {
        action: {
          message: i18n.t("general.view"),
          onClick: () => router.push(`/shopping-lists/${listId ?? ""}`),
        },
      });

  state.shoppingListDialog = false;
  state.shoppingListIngredientDialog = false;
  dialog.value = false;
}
</script>

<style scoped>
/* ---- Pick a list ---- */
.rp-lists__label,
.rp-pick__label {
  margin: 0 0 8px;
  font-weight: 800;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

.rp-lists__bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.rp-lists__bar .rp-lists__label {
  margin: 0;
}

.rp-lists__bar .v-checkbox {
  flex: none;
}

.rp-lists__list {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.rp-lists__item {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  min-height: 60px;
  padding: 8px 12px 8px 10px;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  box-shadow: var(--sp-shadow-xs);
  color: var(--sp-ink);
  font: inherit;
  text-align: start;
  cursor: pointer;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    box-shadow var(--sp-dur) var(--sp-ease-out),
    border-color var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .rp-lists__item:hover {
    border-color: var(--sp-line-strong);
    box-shadow: var(--sp-shadow-sm);
  }
}

.rp-lists__tile.sp-icon-tile {
  width: 38px;
  height: 38px;
  border-radius: 13px;
}

.rp-lists__name {
  flex: 1;
  min-width: 0;
  font-weight: 800;
  font-size: 1rem;
}

.rp-lists__chevron {
  color: var(--sp-ink-muted);
}

.rp-lists__new {
  margin-top: 14px;
}

.rp-lists__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 4px 12px;
  margin-left: auto;
}

/* ---- Choose the ingredients ---- */
.rp-pick {
  max-height: 70vh;
  overflow-y: auto;
  padding: 4px 20px 12px;
}

.rp-pick__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}

.rp-pick__bar .rp-pick__label {
  margin: 0;
}

.rp-pick__bulk {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.rp-pick__recipe + .rp-pick__recipe {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 2px dashed var(--sp-line);
}

.rp-pick__recipe-name {
  margin: 0;
  font-size: 1.25rem;
}

.rp-pick__note {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 2px 0 0;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.rp-pick__section {
  margin: 12px 0 2px;
  font-family: var(--sp-font-display);
  font-weight: 600;
  font-size: 1.05rem;
}

.rp-pick__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr));
  gap: 0 20px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.rp-pick__item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  min-height: 48px;
  padding: 10px 2px;
  border-bottom: 1px dashed var(--sp-line);
  cursor: pointer;
}

.rp-pick__item .rp-check {
  margin-top: 1px;
}

.rp-pick__text {
  flex: 1;
  min-width: 0;
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.rp-pick__text :deep(.ingredient-item) {
  font-weight: 500;
}

.rp-pick__item--off .rp-pick__text {
  opacity: 0.55;
}
</style>
