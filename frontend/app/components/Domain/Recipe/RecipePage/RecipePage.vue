<template>
  <div
    class="rp"
    :class="{ 'rp--cook': isCookMode, 'rp--edit': isEditMode }"
  >
    <BaseDialog
      v-model="discardDialog"
      bottom-sheet
      :title="$t('general.discard-changes')"
      color="warning"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="confirmDiscard"
      @cancel="cancelDiscard"
    >
      <v-card-text>
        {{ $t("general.discard-changes-description") }}
      </v-card-text>
    </BaseDialog>
    <RecipePageParseDialog
      :model-value="isParsing"
      :ingredients="recipe.recipeIngredient"
      :width="$vuetify.display.smAndDown ? '100%' : '80%'"
      @update:model-value="toggleIsParsing"
      @save="saveParsedIngredients"
    />

    <div
      v-show="!isCookMode"
      key="recipe-page"
      class="rp-page"
    >
      <div class="d-print-none">
        <RecipePageHeader
          :recipe="recipe"
          :recipe-scale="scale"
          :landscape="landscape"
          @save="saveRecipe"
          @delete="deleteRecipe"
          @close="closeEditor"
        />

        <!--
          Most of the page is rendered by the parts below. Some of them keep state for both edit and
          view mode, which is why some have explicit v-if statements and others read the shared page
          state themselves.

          The recipe object is shared down the tree and _is_ mutated by child components. That goes
          against the usual Vue data flow, but it saves a great deal of prop plumbing.
        -->
        <RecipeJsonEditor
          v-if="isEditJSON"
          v-model="recipe"
          class="rp-json sp-paper"
          mode="text"
          :main-menu-bar="false"
        />

        <!-- Edit mode: one calm form, in paper cards -->
        <div
          v-else-if="isEditForm"
          class="rp-edit"
        >
          <RecipePageEditSection
            :icon="$globals.icons.textBox"
            :title="$t('recipe-page.edit-basics')"
            :hint="$t('recipe-page.edit-basics-hint')"
          >
            <RecipePageInfoEditor v-model="recipe" />
          </RecipePageEditSection>

          <RecipePageEditSection
            :icon="$globals.icons.fileImage"
            :title="$t('recipe-page.edit-photo')"
            :hint="$t('recipe-page.edit-photo-hint')"
            tint="caramel"
          >
            <RecipePageEditorToolbar v-model="recipe" />
          </RecipePageEditSection>

          <RecipePageEditSection
            :icon="$globals.icons.foods"
            :title="$t('recipe.ingredients')"
            :hint="$t('recipe-page.edit-ingredients-hint')"
            tint="matcha"
          >
            <RecipePageIngredientEditor v-model="recipe" />
          </RecipePageEditSection>

          <RecipePageEditSection
            :icon="$globals.icons.formatListCheck"
            :title="$t('recipe.instructions')"
            :hint="$t('recipe-page.edit-instructions-hint')"
            tint="lavender"
          >
            <v-form
              ref="instructionForm"
              @submit.prevent
            >
              <RecipePageInstructions
                v-model="recipe.recipeInstructions"
                v-model:assets="recipe.assets"
                :recipe="displayedRecipe"
                :scale="scale"
                :ingredient-storage-key="ingredientStorageKey"
              />
            </v-form>
            <div class="rp-edit__add">
              <RecipeDialogBulkAdd @bulk-data="addStep" />
              <v-btn
                color="secondary"
                variant="tonal"
                :prepend-icon="$globals.icons.createAlt"
                @click="addStep()"
              >
                {{ $t("recipe-page.add-step") }}
              </v-btn>
            </div>
          </RecipePageEditSection>

          <RecipePageEditSection
            :icon="$globals.icons.tags"
            :title="$t('recipe-page.edit-organize')"
            :hint="$t('recipe-page.edit-organize-hint')"
            tint="matcha"
          >
            <RecipePageOrganizers v-model="recipe" />
          </RecipePageEditSection>

          <RecipePageEditSection
            :icon="$globals.icons.noteTextOutline"
            :title="$t('recipe.notes')"
            :hint="$t('recipe-page.edit-notes-hint')"
            tint="caramel"
          >
            <RecipeNotes
              v-model="recipe.notes"
              edit
            />
          </RecipePageEditSection>

          <RecipePageEditSection
            :icon="$globals.icons.link"
            :title="$t('recipe-page.edit-source')"
            tint="foam"
          >
            <RecipePageFooter v-model="recipe" />
          </RecipePageEditSection>
        </div>

        <!-- View mode -->
        <div
          v-else
          class="rp-view"
        >
          <div
            class="rp-columns"
            :class="{ 'rp-columns--single': singleColumn }"
          >
            <aside
              v-if="hasSide"
              ref="sideEl"
              class="rp-columns__side"
              :class="{ 'rp-columns__side--sticky': stickySide }"
            >
              <RecipePageIngredientToolsView
                :recipe="displayedRecipe"
                :scale="scale"
                :ingredient-storage-key="ingredientStorageKey"
                class="rp-columns__card"
              >
                <template #controls>
                  <RecipePageScale
                    v-model="scale"
                    :recipe="recipe"
                  />
                </template>
              </RecipePageIngredientToolsView>
            </aside>
            <div class="rp-columns__main">
              <RecipePageInstructions
                v-model="recipe.recipeInstructions"
                v-model:assets="recipe.assets"
                :recipe="displayedRecipe"
                :scale="scale"
                :ingredient-storage-key="ingredientStorageKey"
              />
              <WakelockSwitch
                v-if="!isCookMode"
                class="rp-wake"
                with-hint
              />
              <RecipeNotes
                v-model="recipe.notes"
                :edit="false"
              />
            </div>
          </div>
          <RecipePageOrganizers
            v-model="recipe"
            @item-selected="chipClicked"
          />
          <RecipePageFooter v-model="recipe" />
        </div>
      </div>
      <RecipePageComments
        v-if="!disableComments && !isEditForm && !isCookMode"
        v-model="recipe"
        class="d-print-none"
      />
      <RecipePrintContainer
        :recipe="displayedRecipe"
        :scale="scale"
      />
    </div>

    <!-- Cook mode: big type, ingredients and steps side by side, the screen kept awake on request -->
    <div
      v-show="isCookMode"
      key="cookmode"
      class="rp-cook d-print-none"
    >
      <header
        class="rp-cook__bar"
        :class="{ 'rp-cook__bar--compact': cookBarCompact }"
      >
        <div class="rp-cook__title">
          <span class="sp-eyebrow">{{ $t("recipe-page.cook-mode-eyebrow") }}</span>
          <h1 class="rp-cook__name">
            {{ recipe.name }}
          </h1>
        </div>
        <WakelockSwitch
          v-if="isCookMode"
          class="rp-cook__wake"
          with-hint
          :compact="cookBarCompact"
        />
        <v-btn
          class="rp-cook__exit"
          color="primary"
          variant="flat"
          size="large"
          :prepend-icon="$globals.icons.close"
          :aria-label="$t('recipe-page.exit-cook-mode')"
          @click="toggleCookMode()"
        >
          <span class="rp-cook__exit-label">{{ $t("recipe-page.exit-cook-mode") }}</span>
        </v-btn>
      </header>

      <div
        v-if="!hasLinkedIngredients"
        class="rp-cook__panes"
      >
        <aside class="rp-cook__side">
          <RecipePageIngredientToolsView
            :recipe="displayedRecipe"
            :scale="scale"
            :is-cook-mode="isCookMode"
            :ingredient-storage-key="ingredientStorageKey"
          >
            <template #controls>
              <RecipePageScale
                v-model="scale"
                :recipe="recipe"
              />
            </template>
          </RecipePageIngredientToolsView>
        </aside>
        <section class="rp-cook__main">
          <RecipePageInstructions
            v-model="recipe.recipeInstructions"
            v-model:assets="recipe.assets"
            :recipe="displayedRecipe"
            :scale="scale"
            :ingredient-storage-key="ingredientStorageKey"
          />
        </section>
      </div>
      <div
        v-else
        class="rp-cook__linked"
      >
        <div class="rp-cook__scale">
          <RecipePageScale
            v-model="scale"
            :recipe="recipe"
          />
        </div>
        <RecipePageInstructions
          v-model="recipe.recipeInstructions"
          v-model:assets="recipe.assets"
          :recipe="displayedRecipe"
          :scale="scale"
          :ingredient-storage-key="ingredientStorageKey"
        />

        <section
          v-if="notLinkedIngredients.length > 0"
          class="rp-cook__extra sp-paper"
        >
          <h2 class="rp-cook__extra-title">
            {{ $t("recipe.not-linked-ingredients") }}
          </h2>
          <RecipeIngredients
            :value="notLinkedIngredients"
            :scale="scale"
            :is-cook-mode="isCookMode"
            :storage-key="ingredientStorageKey"
          />
        </section>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { VForm } from "~/types/auto-forms";
import { invoke, until, useElementSize, useWindowScroll, useWindowSize } from "@vueuse/core";
import type { RouteLocationNormalized } from "vue-router";
import RecipeIngredients from "../RecipeIngredients.vue";
import RecipePageEditorToolbar from "./RecipePageParts/RecipePageEditorToolbar.vue";
import RecipePageEditSection from "./RecipePageParts/RecipePageEditSection.vue";
import RecipePageFooter from "./RecipePageParts/RecipePageFooter.vue";
import RecipePageHeader from "./RecipePageParts/RecipePageHeader.vue";
import RecipePageIngredientEditor from "./RecipePageParts/RecipePageIngredientEditor.vue";
import RecipePageIngredientToolsView from "./RecipePageParts/RecipePageIngredientToolsView.vue";
import RecipePageInstructions from "./RecipePageParts/RecipePageInstructions.vue";
import RecipePageOrganizers from "./RecipePageParts/RecipePageOrganizers.vue";
import RecipePageParseDialog from "./RecipePageParts/RecipeParseDialog/RecipePageParseDialog.vue";
import RecipePageScale from "./RecipePageParts/RecipePageScale.vue";
import RecipePageInfoEditor from "./RecipePageParts/RecipePageInfoEditor.vue";
import RecipePageComments from "./RecipePageParts/RecipePageComments.vue";
import RecipePrintContainer from "~/components/Domain/Recipe/RecipePrintContainer.vue";
import {
  clearPageState,
  PageMode,
  usePageState,
} from "~/composables/recipe-page/shared-state";
import { useCookModeQuery, type BooleanString } from "~/composables/recipe-page/use-cook-mode-query";
import type { NoUndefinedField } from "~/lib/api/types/non-generated";
import type { RecipeOut, CategoryOut, RecipeIngredient, RecipeStep, TagOut, ToolOut } from "~/lib/api/types/recipe";
import { useRouteQuery } from "~/composables/use-router";
import { useUserApi } from "~/composables/api";
import { uuid4, deepCopy } from "~/composables/use-utils";
import RecipeDialogBulkAdd from "~/components/Domain/Recipe/RecipeDialogBulkAdd.vue";
import RecipeNotes from "~/components/Domain/Recipe/RecipeNotes.vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useNavigationWarning } from "~/composables/use-navigation-warning";
import { useUnitConversion, useUnitSystem } from "~/composables/recipes";
import { useHouseholdSelf } from "~/composables/use-households";
import { useImmersiveMode } from "~/composables/use-immersive-mode";

const recipe = defineModel<RecipeOut>({ required: true });

const display = useDisplay();
const auth = useSporkAuth();
const route = useRoute();
const { isOwnGroup } = useLoggedInState();

const { household } = useHouseholdSelf();

const disableComments = computed(() =>
  household.value?.preferences?.recipeDisableComments
  || recipe.value?.settings?.disableComments
  || false,
);

const groupSlug = computed(() => (route.params.groupSlug as string) || auth.user?.value?.groupSlug || "");
const ingredientStorageKey = computed(() => `recipe-ingredients:${recipe.value.id || recipe.value.slug}:checked`);

const router = useRouter();
const api = useUserApi();
const { pageMode, setMode, isEditForm, isEditJSON, isCookMode, isEditMode, isParsing, toggleCookMode, toggleIsParsing }
  = usePageState(recipe.value.slug);
const { deactivateNavigationWarning } = useNavigationWarning();
const scale = ref(1);

const { unitSystem } = useUnitSystem();
const { convertIngredient } = useUnitConversion();

/**
 * The recipe as the reader asked to see it — the recipe itself unless they've opted into a unit
 * system. Cook mode, print and the ingredient list all read this, so they convert together.
 *
 * Returns `recipe` by identity whenever nothing is being converted, and always does so in edit
 * mode. That is load-bearing rather than cosmetic: `recipe` is a defineModel the editors below
 * mutate in place, so handing them a derived copy would silently drop edits. Conversion is
 * display-only and never reaches anything that saves.
 */
const displayedRecipe = computed<RecipeOut>(() => {
  if (isEditMode.value || !unitSystem.value) {
    return recipe.value;
  }

  return {
    ...recipe.value,
    recipeIngredient: recipe.value.recipeIngredient.map(
      ingredient => convertIngredient(ingredient, unitSystem.value!, scale.value),
    ),
  };
});

const notLinkedIngredients = computed(() => {
  return displayedRecipe.value.recipeIngredient.filter((ingredient) => {
    return !recipe.value.recipeInstructions.some(step =>
      step.ingredientReferences?.map(ref => ref.referenceId).includes(ingredient.referenceId),
    );
  });
});

/** =============================================================
 * Cooking and editing take the whole phone screen: the shell hides its tab bar. Once the cook
 * header has scrolled a little it folds to one row (name, screen switch, exit) on phones.
 */
useImmersiveMode(() => isCookMode.value || isEditMode.value);

const { y: scrollY } = useWindowScroll();
const scrolledPastCookHeader = ref(false);
// a gap between the two thresholds keeps the header from flickering as it changes height
watch(scrollY, (y) => {
  if (y > 80) {
    scrolledPastCookHeader.value = true;
  }
  else if (y < 24) {
    scrolledPastCookHeader.value = false;
  }
});
const cookBarCompact = computed(() => isCookMode.value && scrolledPastCookHeader.value && !display.mdAndUp.value);

/** =============================================================
 * The ingredient card stays in view while the steps scroll, but only when it fits on screen:
 * a taller card would hide its own end (and the tools beneath) until the page ran out.
 */
const sideEl = ref<HTMLElement | null>(null);

// Ingredients beside the steps only when there are both; otherwise one column, not an empty one
const hasSide = computed(() => displayedRecipe.value.recipeIngredient.length > 0 || (displayedRecipe.value.tools?.length ?? 0) > 0);
const singleColumn = computed(() => !hasSide.value || recipe.value.recipeInstructions.length === 0);
const { height: sideHeight } = useElementSize(sideEl);
const { height: windowHeight } = useWindowSize();
const stickySide = computed(() => !singleColumn.value && sideHeight.value > 0 && sideHeight.value < windowHeight.value - 104);

/** =============================================================
 * Recipe Snapshot on Mount
 * this is used to determine if the recipe has been changed since the last save
 * and prompts the user to save if they have unsaved changes.
 */
const originalRecipe = ref<RecipeOut | null>(null);
const discardDialog = ref(false);
const pendingRoute = ref<RouteLocationNormalized | null>(null);

invoke(async () => {
  await until(recipe.value).not.toBeNull();
  originalRecipe.value = deepCopy(recipe.value);
});

function hasUnsavedChanges(): boolean {
  if (originalRecipe.value === null) {
    return false;
  }
  return JSON.stringify(recipe.value) !== JSON.stringify(originalRecipe.value);
}

function restoreOriginalRecipe() {
  if (originalRecipe.value) {
    recipe.value = deepCopy(originalRecipe.value);
  }
}

function closeEditor() {
  if (hasUnsavedChanges()) {
    pendingRoute.value = null;
    discardDialog.value = true;
  }
  else {
    setMode(PageMode.VIEW);
  }
}

function confirmDiscard() {
  restoreOriginalRecipe();
  discardDialog.value = false;

  if (pendingRoute.value) {
    const destination = pendingRoute.value;
    pendingRoute.value = null;
    router.push(destination);
  }
  else {
    setMode(PageMode.VIEW);
  }
}

function cancelDiscard() {
  discardDialog.value = false;
  pendingRoute.value = null;
}

onBeforeRouteLeave((to) => {
  if (isEditMode.value && hasUnsavedChanges()) {
    pendingRoute.value = to;
    discardDialog.value = true;
    return false;
  }
});

onUnmounted(() => {
  deactivateNavigationWarning();
  clearPageState(recipe.value.slug);
});
const hasLinkedIngredients = computed(() => {
  return recipe.value.recipeInstructions.some(
    step => step.ingredientReferences && step.ingredientReferences.length > 0,
  );
});
/** =============================================================
 * Set State onMounted
 */

const paramsEdit = useRouteQuery<BooleanString>("edit", "");
const paramsParse = useRouteQuery<BooleanString>("parse", "");
const paramsCook = useRouteQuery<BooleanString>("cook", "");
const paramsScale = useRouteQuery<string>("scale", "");
const { hydrateCookMode } = useCookModeQuery({
  cookQuery: paramsCook,
  isEditMode,
  pageMode,
  setMode,
});

onMounted(() => {
  if (paramsEdit.value === "true" && isOwnGroup.value) {
    setMode(PageMode.EDIT);
  }

  if (paramsParse.value === "true" && isOwnGroup.value) {
    toggleIsParsing(true);
  }

  // e.g. set when opened from a meal plan entry, so the recipe starts at the entry's scale
  const initialScale = parseFloat(paramsScale.value);
  if (initialScale > 0 && isFinite(initialScale)) {
    scale.value = initialScale;
  }

  hydrateCookMode();
});

// Entering or leaving cook mode starts the reader at the top of the new layout
watch(isCookMode, () => {
  if (import.meta.client) {
    window.scrollTo({ top: 0 });
  }
});

// When set, the isEditMode watcher skips its URL cleanup because saveRecipe
// is navigating to a new slug that naturally omits ?edit=true.
const isNavigatingAfterRename = ref(false);

watch(isEditMode, (newVal) => {
  if (!newVal) {
    if (isNavigatingAfterRename.value) {
      isNavigatingAfterRename.value = false;
      return;
    }
    paramsEdit.value = undefined;
  }
});

watch(isParsing, () => {
  if (!isParsing.value && paramsParse.value) {
    paramsParse.value = undefined;
  }
});

/** =============================================================
 * Recipe Save Delete
 */

const instructionForm = ref<VForm | null>(null);

async function saveRecipe() {
  if (isEditForm.value) {
    const { valid } = (await instructionForm.value?.validate()) ?? { valid: false };
    if (!valid) return;
  }
  const { data, error } = await api.recipes.updateOne(route.params.slug as string, recipe.value);
  if (!error) {
    if (data?.slug && data.slug !== route.params.slug) {
      isNavigatingAfterRename.value = true;
    }
    setMode(PageMode.VIEW);
  }
  if (data) {
    recipe.value = data;
    originalRecipe.value = deepCopy(recipe.value);
    if (data.slug !== route.params.slug) {
      router.replace(`/g/${groupSlug.value}/r/` + data.slug);
    }
  }
}

async function saveParsedIngredients(ingredients: NoUndefinedField<RecipeIngredient[]>) {
  const returnToEdit = isEditMode.value;
  recipe.value.recipeIngredient = ingredients;
  await saveRecipe();
  toggleIsParsing(false);
  if (returnToEdit) {
    setMode(PageMode.EDIT);
  }
}

async function deleteRecipe() {
  const { data } = await api.recipes.deleteOne(recipe.value.slug);
  if (data?.slug) {
    router.push(`/g/${groupSlug.value}`);
  }
}

/** =============================================================
 * View Preferences
 */
const landscape = computed(() => {
  const preferLandscape = recipe.value.settings?.landscapeView;
  const smallScreen = !display.smAndUp.value;

  if (preferLandscape) {
    return true;
  }
  else if (smallScreen) {
    return true;
  }

  return false;
});

/** =============================================================
 * Bulk Step Editor
 * TODO: Move to RecipePageInstructions component
 */

function addStep(steps: Array<string> | null = null) {
  if (!recipe.value.recipeInstructions) {
    return;
  }

  // New steps use the API's nullable fields, not the populated-view helper type.
  const instructions: RecipeStep[] = recipe.value.recipeInstructions;

  if (steps) {
    const cleanedSteps = steps.map((step) => {
      return { id: uuid4(), text: step, title: "", summary: "", ingredientReferences: [], noteReferences: [], durationSeconds: null };
    });

    instructions.push(...cleanedSteps);
  }
  else {
    instructions.push({
      id: uuid4(),
      text: "",
      title: "",
      summary: "",
      ingredientReferences: [],
      noteReferences: [],
      durationSeconds: null,
    });
  }
}

/** =============================================================
 * RecipeChip Clicked
 */

function chipClicked(item: TagOut | CategoryOut | ToolOut, itemType: string) {
  if (!item.id) {
    return;
  }
  router.push(`/g/${groupSlug.value}?${itemType}=${item.id}`);
}
</script>

<style scoped>
/*
 * The recipe page sizes itself to the space it has (the sidebar can be open or closed), so the
 * two-column layouts below switch on the page's own width rather than the viewport's.
 */
.rp {
  container: rp / inline-size;
}

.rp-page {
  max-width: 1180px;
  margin-inline: auto;
  padding: 8px var(--sp-gutter) calc(var(--sp-bottom-inset) + 40px);
}

.rp--edit .rp-page {
  /* room for the floating editor bar */
  padding-bottom: calc(var(--sp-bottom-inset) + 112px);
}

/* ---- View ---- */
.rp-columns {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 28px;
  margin-top: 36px;
}

/* A lone ingredient card doesn't need the page's full width */
.rp-columns--single .rp-columns__side {
  max-width: 720px;
}

@container rp (min-width: 860px) {
  .rp-columns:not(.rp-columns--single) {
    grid-template-columns: minmax(300px, 5fr) minmax(0, 7fr);
    gap: 32px;
    align-items: start;
  }

  /* The ingredient list stays in view while the steps scroll (set from script when it fits) */
  .rp-columns__side--sticky {
    position: sticky;
    top: calc(var(--sp-topbar-height) + 16px);
  }
}

.rp-wake {
  margin-top: 20px;
}

/* ---- Edit ---- */
.rp-edit {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-top: 20px;
}

.rp-edit__add {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 12px;
}

.rp-json {
  margin-top: 20px;
  padding: 12px;
  overflow: hidden;
}

/* ---- Cook mode ---- */
.rp-cook {
  max-width: 1320px;
  margin-inline: auto;
  padding: 0 var(--sp-gutter) calc(var(--sp-bottom-inset) + 32px);
}

/* Stays at the top while cooking, so exit and the screen switch are always one tap away */
.rp-cook__bar {
  position: sticky;
  top: var(--sp-topbar-height);
  z-index: 3;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 24px;
  margin: 0 calc(-1 * var(--sp-gutter));
  padding: 14px var(--sp-gutter);
  background: var(--sp-glass);
  backdrop-filter: blur(14px) saturate(1.2);
  -webkit-backdrop-filter: blur(14px) saturate(1.2);
  border-bottom: 1px solid var(--sp-line);
}

.rp-cook__title {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1 1 260px;
}

.rp-cook__title .sp-eyebrow {
  font-size: 1.25rem;
}

.rp-cook__name {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.5rem, 1.1rem + 1.4vw, 2.1rem);
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.rp-cook__wake {
  flex: 1 1 280px;
  max-width: 420px;
}

.rp-cook__exit {
  flex: none;
}

/* Phones: name and exit on one line, the screen switch beneath */
@container rp (max-width: 599.98px) {
  .rp-cook__bar {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 12px;
  }

  .rp-cook__wake {
    grid-column: 1 / -1;
    grid-row: 2;
    max-width: none;
  }

  .rp-cook__exit.v-btn {
    align-self: start;
    height: 44px;
    padding-inline: 14px 16px;
  }

  /* Scrolled: one row of name, switch and a round exit button */
  .rp-cook__bar--compact {
    grid-template-columns: minmax(0, 1fr) auto auto;
    align-items: center;
    gap: 8px;
    padding-block: 8px;
  }

  .rp-cook__bar--compact .sp-eyebrow {
    display: none;
  }

  .rp-cook__bar--compact .rp-cook__name {
    font-size: 1.2rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .rp-cook__bar--compact .rp-cook__wake {
    grid-column: auto;
    grid-row: auto;
  }

  .rp-cook__bar--compact .rp-cook__exit.v-btn {
    align-self: center;
    width: 44px;
    min-width: 44px;
    padding: 0;
  }

  .rp-cook__bar--compact .rp-cook__exit.v-btn :deep(.v-btn__prepend) {
    margin: 0;
  }

  .rp-cook__bar--compact .rp-cook__exit-label {
    display: none;
  }
}

.rp-cook__panes {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 24px;
  padding-top: 20px;
}

@container rp (min-width: 860px) {
  .rp-cook__panes {
    grid-template-columns: minmax(320px, 5fr) minmax(0, 7fr);
    gap: 32px;
    align-items: start;
  }

  /* Ingredients and steps scroll separately, so both stay in view */
  .rp-cook__side {
    position: sticky;
    top: calc(var(--sp-topbar-height) + 112px);
    max-height: calc(100dvh - var(--sp-topbar-height) - 132px);
    overflow-y: auto;
    overscroll-behavior: contain;
    scrollbar-width: thin;
    border-radius: var(--sp-radius-lg);
  }
}

.rp-cook__linked {
  padding-top: 16px;
}

.rp-cook__scale {
  margin-bottom: 8px;
}

.rp-cook__extra {
  margin-top: 28px;
  padding: 20px 22px;
}

.rp-cook__extra-title {
  margin: 0 0 8px;
  font-size: 1.5rem;
}
</style>

<style lang="css">
.flip-list-move {
  transition: transform 0.5s;
}

.no-move {
  transition: transform 0s;
}

.ghost {
  opacity: 0.5;
}

.list-group {
  min-height: 38px;
}

.list-group-item i {
  cursor: pointer;
}
</style>
