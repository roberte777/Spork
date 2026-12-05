<template>
  <div
    class="rp-ing-edit"
    :class="{ 'rp-ing-edit--card': enableDragHandle || enableContextMenu }"
  >
    <v-text-field
      v-if="titleVisible"
      v-model="model.title"
      density="comfortable"
      hide-details
      class="rp-ing-edit__title"
      :label="$t('recipe.section-title')"
      @click="$emit('clickIngredientField', 'title')"
    />
    <RecipeIngredientEditorLayout :header="enableDragHandle || enableContextMenu">
      <template v-if="enableDragHandle" #dragHandle>
        <span
          class="rp-ing-edit__handle handle"
          :title="$t('recipe-page.drag-to-reorder')"
        >
          <v-icon
            :icon="$globals.icons.arrowUpDown"
            size="24"
          />
        </span>
      </template>
      <template v-if="enableContextMenu" #contextMenu>
        <BaseButtonGroup
          hover
          :large="false"
          class="ml-auto"
          :buttons="btns"
          @toggle-section="toggleTitle"
          @toggle-subrecipe="toggleIsRecipe"
          @toggle-substitutions="toggleSubstitutions"
          @insert-above="$emit('insert-above')"
          @insert-below="$emit('insert-below')"
          @delete="$emit('delete')"
        />
      </template>
      <template #form>
        <div class="flex-grow-1">
          <div class="rp-ing-edit__fields" :class="$vuetify.display.mdAndDown ? 'rp-ing-edit__fields--stacked' : ''">
            <v-number-input
              v-model="model.quantity"
              variant="filled"
              :precision="null"
              :min="0"
              hide-details
              inset
              density="compact"
              :style="$vuetify.display.mdAndDown ? '' : 'flex: 3 0 50px;'"
              :placeholder="$t('recipe.quantity')"
              :aria-label="$t('recipe.quantity')"
              :autofocus="autofocusQuantity"
              @keypress="quantityFilter"
              @update:focused="onQuantityFocused"
            />
            <v-autocomplete
              ref="unitAutocomplete"
              v-model="model.unit"
              v-model:search="unitSearch"
              auto-select-first
              hide-details
              density="compact"
              :style="$vuetify.display.mdAndDown ? '' : 'flex: 4 0 50px;'"
              variant="filled"
              return-object
              :items="filteredUnits"
              :custom-filter="() => true"
              item-title="name"
              :placeholder="$t('recipe.choose-unit')"
              :aria-label="$t('recipe.choose-unit')"
              clearable
              :menu-props="{ attach: props.menuAttachTarget, maxHeight: '250px' }"
              @keyup.enter="handleUnitEnter"
            >
              <template v-if="unitError" #prepend-inner>
                <v-tooltip location="bottom">
                  <template #activator="{ props: unitTooltipProps }">
                    <v-icon
                      v-bind="unitTooltipProps"
                      class="opacity-100"
                      color="primary"
                    >
                      {{ $globals.icons.alert }}
                    </v-icon>
                  </template>
                  <span v-if="unitErrorTooltip">
                    {{ unitErrorTooltip }}
                  </span>
                </v-tooltip>
              </template>
              <template #no-data>
                <div class="caption text-center pb-2">
                  {{ $t("recipe.press-enter-to-create") }}
                </div>
              </template>
              <template #append-item>
                <div v-if="showCreateUnit" class="px-2">
                  <BaseButton
                    block
                    size="small"
                    @click="createAssignUnit()"
                  />
                </div>
              </template>
            </v-autocomplete>

            <!-- Foods Input -->
            <v-autocomplete
              v-if="!state.isRecipe"
              ref="foodAutocomplete"
              v-model="model.food"
              v-model:search="foodSearch"
              auto-select-first
              hide-details
              density="compact"
              :style="$vuetify.display.mdAndDown ? '' : 'flex: 7 0 50px;'"
              variant="filled"
              return-object
              :items="filteredFoods"
              :custom-filter="() => true"
              item-title="name"
              :placeholder="$t('recipe.choose-food')"
              :aria-label="$t('recipe.choose-food')"
              clearable
              :menu-props="{ attach: props.menuAttachTarget, maxHeight: '250px' }"
              @keyup.enter="handleFoodEnter"
            >
              <template v-if="foodError" #prepend-inner>
                <v-tooltip location="bottom">
                  <template #activator="{ props: foodTooltipProps }">
                    <v-icon
                      v-bind="foodTooltipProps"
                      class="opacity-100"
                      color="primary"
                    >
                      {{ $globals.icons.alert }}
                    </v-icon>
                  </template>
                  <span v-if="foodErrorTooltip">
                    {{ foodErrorTooltip }}
                  </span>
                </v-tooltip>
              </template>
              <template #no-data>
                <div class="caption text-center pb-2">
                  {{ $t("recipe.press-enter-to-create") }}
                </div>
              </template>
              <template #append-item>
                <div v-if="showCreateFood" class="px-2">
                  <BaseButton
                    block
                    size="small"
                    @click="createAssignFood()"
                  />
                </div>
              </template>
            </v-autocomplete>
            <!-- Recipe Input -->
            <v-autocomplete
              v-if="state.isRecipe"
              ref="search.query"
              v-model="model.referencedRecipe"
              v-model:search="search.query.value"
              auto-select-first
              hide-details
              density="compact"
              :style="$vuetify.display.mdAndDown ? '' : 'flex: 7 0 50px;'"
              variant="filled"
              return-object
              :items="search.data.value || []"
              item-title="name"
              :placeholder="$t('search.type-to-search')"
              clearable
              :label="!model.referencedRecipe ? $t('recipe.choose-recipe') : ''"
              @click="search.trigger()"
              @focus="search.trigger()"
            />
            <v-text-field
              v-model="model.note"
              hide-details
              density="compact"
              :style="$vuetify.display.mdAndDown ? '' : 'flex: 7 0 50px;'"
              variant="filled"
              :placeholder="$t('recipe.notes')"
              :aria-label="$t('recipe.notes')"
              @click="$emit('clickIngredientField', 'note')"
            />
          </div>
        </div>
      </template>
    </RecipeIngredientEditorLayout>
    <div class="rp-ing-edit__subs" :class="{ 'rp-ing-edit__subs--indented': !$vuetify.display.mdAndDown && enableDragHandle }">
      <!-- shown whenever the ingredient carries substitutions, so the toggle can't hide saved data -->
      <div v-if="substitutionsVisible" class="py-2">
        <div class="rp-ing-edit__subs-label">
          <v-icon
            :icon="$globals.icons.swapHorizontal"
            size="18"
          />
          {{ $t("recipe.substitutions") }}
        </div>
        <RecipeIngredientSubstitutionEditor
          :substitutions="model.substitutions || []"
          :foods="allFoods"
          :menu-attach-target="props.menuAttachTarget"
          @add="addSubstitution"
          @delete="deleteSubstitution"
        />
      </div>
      <slot name="before-divider" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useNuxtApp } from "#app";
import { computed, nextTick, reactive, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { usePublicExploreApi, useUserApi } from "~/composables/api";
import { useRecipeSearch } from "~/composables/recipes/use-recipe-search";
import { useFoodData, useFoodStore, useUnitData, useUnitStore } from "~/composables/store";
import { useSearch } from "~/composables/use-search";
import RecipeIngredientSubstitutionEditor from "~/components/Domain/Recipe/RecipeIngredientSubstitutionEditor.vue";
import type { RecipeIngredient } from "~/lib/api/types/recipe";

// defineModel replaces modelValue prop
const model = defineModel<RecipeIngredient>({ required: true });

const props = defineProps({
  menuAttachTarget: {
    type: String,
    default: "body",
  },
  isRecipe: {
    type: Boolean,
    default: false,
  },
  unitError: {
    type: Boolean,
    default: false,
  },
  unitErrorTooltip: {
    type: String,
    default: "",
  },
  foodError: {
    type: Boolean,
    default: false,
  },
  foodErrorTooltip: {
    type: String,
    default: "",
  },
  enableContextMenu: {
    type: Boolean,
    default: false,
  },
  enableDragHandle: {
    type: Boolean,
    default: false,
  },
  deleteDisabled: {
    type: Boolean,
    default: false,
  },
  autofocus: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "clickIngredientField",
  "insert-above",
  "insert-below",
  "delete",
]);

const i18n = useI18n();
const { $globals } = useNuxtApp();

const state = reactive({
  showTitle: false,
  showSubstitutions: false,
  isRecipe: props.isRecipe,
});

// an ingredient that arrives with a title or substitutions shows them without being toggled on,
// so what the menu entries act on is this, not the flag on its own -- otherwise the first press
// is a no-op and the second one is the destructive half of a toggle nobody saw move
const titleVisible = computed(() => !!model.value.title || state.showTitle);
const substitutionsVisible = computed(() => !!model.value.substitutions?.length || state.showSubstitutions);

const contextMenuOptions = computed(() => {
  // these entries clear what they hide, so they name the action instead of saying "toggle"
  const options = [
    {
      text: titleVisible.value
        ? i18n.t("recipe.clear-section")
        : i18n.t("recipe.add-section"),
      event: "toggle-section",
    },
    {
      text: i18n.t("recipe.toggle-recipe"),
      event: "toggle-subrecipe",
    },
    {
      text: substitutionsVisible.value
        ? i18n.t("recipe.clear-substitutions")
        : i18n.t("recipe.add-substitutions"),
      event: "toggle-substitutions",
    },
    {
      text: i18n.t("recipe.insert-above"),
      event: "insert-above",
    },
    {
      text: i18n.t("recipe.insert-below"),
      event: "insert-below",
    },
  ];

  return options;
});

const btns = computed(() => {
  const out = [
    {
      icon: $globals.icons.dotsVertical,
      text: i18n.t("general.menu"),
      event: "open",
      children: contextMenuOptions.value,
    },
  ];

  // If delete event is being listened for, show delete button
  // $attrs is not available in <script setup>, so always show if parent listens
  out.unshift({
    icon: $globals.icons.delete,
    text: i18n.t("general.delete"),
    event: "delete",
    children: undefined,
    disabled: props.deleteDisabled,
  });
  return out;
});

// Foods
const foodStore = useFoodStore();
const foodData = useFoodData();
const foodAutocomplete = ref<HTMLInputElement>();
const { search: foodSearch, filtered: filteredFoods } = useSearch(foodStore.store);

// the substitution pickers offer every food; unlike the main field they can't create one,
// since a substitute the user has to invent is what the note is for
const allFoods = computed(() => foodStore.store.value);

const showCreateFood = computed(() =>
  !!foodSearch.value
  && !filteredFoods.value.some((f: any) => (f.name ?? "").toLowerCase() === foodSearch.value.toLowerCase()),
);

async function createAssignFood() {
  foodData.data.name = foodSearch.value;
  model.value.food = await foodStore.actions.createOne(foodData.data) || undefined;
  foodData.reset();
  foodAutocomplete.value?.blur();
}

// Recipes
const route = useRoute();
const auth = useSporkAuth();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const { isOwnGroup } = useLoggedInState();
const api = isOwnGroup.value ? useUserApi() : usePublicExploreApi(groupSlug.value).explore;
const search = useRecipeSearch(api);
const loading = ref(false);
const selectedIndex = ref(-1);
// Reset or Grab Recipes on Change
watch(loading, (val) => {
  if (!val) {
    search.query.value = "";
    selectedIndex.value = -1;
    search.data.value = [];
  }
});

// Units
const unitStore = useUnitStore();
const unitsData = useUnitData();
const unitAutocomplete = ref<HTMLInputElement>();
const { search: unitSearch, filtered: filteredUnits } = useSearch(unitStore.store);

const showCreateUnit = computed(() =>
  !!unitSearch.value
  && !filteredUnits.value.some((u: any) => (u.name ?? "").toLowerCase() === unitSearch.value.toLowerCase()),
);

async function createAssignUnit() {
  unitsData.data.name = unitSearch.value;
  model.value.unit = await unitStore.actions.createOne(unitsData.data) || undefined;
  unitsData.reset();
  unitAutocomplete.value?.blur();
}

function toggleTitle() {
  if (titleVisible.value) {
    model.value.title = "";
    state.showTitle = false;
  }
  else {
    state.showTitle = true;
  }
}

function addSubstitution() {
  model.value.substitutions = [...(model.value.substitutions || []), { substituteFoodId: null, note: "" }];
  state.showSubstitutions = true;
}

function deleteSubstitution(index: number) {
  model.value.substitutions?.splice(index, 1);
  // removing the last row leaves the section open; the user is still working in it
  state.showSubstitutions = true;
}

function toggleSubstitutions() {
  if (substitutionsVisible.value) {
    model.value.substitutions = [];
    state.showSubstitutions = false;
  }
  else {
    addSubstitution();
  }
}

function toggleIsRecipe() {
  if (state.isRecipe) {
    model.value.referencedRecipe = undefined;
  }
  else {
    model.value.unit = undefined;
    model.value.food = undefined;
  }
  state.isRecipe = !state.isRecipe;
}

function handleUnitEnter() {
  if (
    model.value.unit === undefined
    || model.value.unit === null
    || !model.value.unit.name.includes(unitSearch.value)
  ) {
    createAssignUnit();
  }
}

function handleFoodEnter() {
  if (
    model.value.food === undefined
    || model.value.food === null
    || !model.value.food.name.includes(foodSearch.value)
  ) {
    createAssignFood();
  }
}

// only the autofocus should select the quantity; later focuses (clicks, tabbing) keep normal caret behaviour
const autofocusQuantity = ref(props.autofocus);

function onQuantityFocused(focused: boolean) {
  if (!focused || !autofocusQuantity.value) {
    return;
  }
  autofocusQuantity.value = false;

  // a programmatic focus leaves the caret after the placeholder 0, so typing "2" gives "02";
  // select it instead, after vuetify has reformatted the text on focus
  const input = document.activeElement;
  if (input instanceof HTMLInputElement) {
    nextTick(() => input.select());
  }
}

function quantityFilter(e: KeyboardEvent) {
  if (e.key === "-" || e.key === "+" || e.key === "e") {
    e.preventDefault();
  }
}
</script>

<style scoped>
.rp-ing-edit--card {
  margin-bottom: 10px;
  padding: 6px 8px 8px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  border: 1px solid var(--sp-line);
}

.rp-ing-edit--card :deep(.v-field--variant-filled) {
  background: var(--sp-surface);
}

.rp-ing-edit__title {
  margin: 6px 4px 8px;
  max-width: 520px;
}

.rp-ing-edit__title :deep(input) {
  font-family: var(--sp-font-display);
  font-weight: 600;
  font-size: 1.1rem;
}

.rp-ing-edit__handle {
  display: grid;
  place-items: center;
  flex: none;
  width: 36px;
  height: 44px;
  border-radius: var(--sp-radius-sm);
  color: var(--sp-ink-muted);
  touch-action: none;
}

@media (hover: hover) {
  .rp-ing-edit__handle:hover {
    background: color-mix(in srgb, var(--sp-ink) 6%, transparent);
    color: var(--sp-ink);
  }
}

.rp-ing-edit__fields {
  display: flex;
  gap: 8px;
  padding: 4px 0;
}

/* Narrow screens: amount and unit share a row, food and note get their own */
.rp-ing-edit__fields--stacked {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr);
}

.rp-ing-edit__fields--stacked > :nth-child(n + 3) {
  grid-column: 1 / -1;
}

.rp-ing-edit__subs {
  padding: 0 8px;
}

.rp-ing-edit__subs-label {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
  font-weight: 800;
  font-size: 0.875rem;
  color: var(--sp-secondary-ink);
}

.rp-ing-edit__subs--indented {
  margin-left: 40px;
}
</style>
