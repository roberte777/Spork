<template>
  <article
    class="mp-entry"
    :class="{
      'mp-entry--note': !meal.recipe,
      'mp-entry--editing': editing,
      'mp-entry--menu-only': !meal.recipe && !editing && !meal.endDate,
    }"
  >
    <span
      v-if="editing"
      class="mp-entry__handle handle"
      :title="$t('meal-plan.drag-to-move', { name })"
      aria-hidden="true"
    >
      <v-icon
        :icon="$globals.icons.arrowUpDown"
        size="20"
      />
    </span>

    <span
      class="mp-entry__thumb"
      aria-hidden="true"
    >
      <img
        v-if="imageUrl && !imageFailed"
        :src="imageUrl"
        alt=""
        loading="lazy"
        @error="imageFailed = true"
      >
      <BaseDoodle
        v-else
        :name="meal.recipe ? 'plate' : 'list'"
        :size="30"
        :tint="meal.recipe ? 'blush' : 'caramel'"
      />
    </span>

    <div class="mp-entry__body">
      <NuxtLink
        v-if="linksToRecipe"
        :to="recipeRoute"
        class="mp-entry__title mp-entry__hit"
      >
        {{ name }}
      </NuxtLink>
      <button
        v-else
        type="button"
        class="mp-entry__title mp-entry__hit"
        @click="emit('edit')"
      >
        {{ name }}
      </button>
      <p
        v-if="note"
        class="mp-entry__note"
      >
        {{ note }}
      </p>
    </div>

    <div class="mp-entry__foot">
      <v-menu
        v-if="editing && meal.entryType"
        location="bottom start"
      >
        <template #activator="{ props: typeMenuProps }">
          <button
            type="button"
            class="mp-entry__type-btn"
            :aria-label="`${$t('meal-plan.meal-type')}: ${$t(`meal-plan.${meal.entryType}`)}`"
            v-bind="typeMenuProps"
          >
            <MealPlanTypeSticker :type="meal.entryType">
              {{ $t(`meal-plan.${meal.entryType}`) }}
              <v-icon
                :icon="$globals.icons.chevronDown"
                size="14"
              />
            </MealPlanTypeSticker>
          </button>
        </template>
        <v-list density="compact">
          <v-list-item
            v-for="option in planTypeOptions"
            :key="option.value"
            :active="option.value === meal.entryType"
            @click="actions.setType(meal, option.value)"
          >
            <v-list-item-title>{{ option.text }}</v-list-item-title>
          </v-list-item>
        </v-list>
      </v-menu>

      <!-- while editing, servings are set in the entry dialog; a changed amount still shows -->
      <MealPlanScaleControl
        v-if="meal.recipe && !editing"
        :meal="meal"
        :actions="actions"
      />
      <span
        v-else-if="meal.recipe && editing && (meal.recipeScale ?? 1) !== 1"
        class="mp-entry__scale"
      >{{ $n(meal.recipeScale ?? 1, { maximumFractionDigits: 2 }) }}×</span>

      <v-btn
        v-if="meal.endDate && !editing"
        size="small"
        variant="tonal"
        color="primary"
        :prepend-icon="$globals.icons.potSteam"
        @click="emit('cook-today')"
      >
        {{ $t("meal-plan.cooking-it-today") }}
      </v-btn>

      <v-menu
        location="bottom end"
        :eager="menuLoaded"
        @update:model-value="menuLoaded = true"
      >
        <template #activator="{ props: menuProps }">
          <v-btn
            class="mp-entry__menu"
            :icon="$globals.icons.dotsHorizontal"
            variant="text"
            size="small"
            :aria-label="$t('meal-plan.entry-options', { name })"
            v-bind="menuProps"
          />
        </template>
        <RecipeContextMenuContent
          v-if="meal.recipe && menuLoaded"
          :slug="meal.recipe.slug"
          :name="meal.recipe.name"
          :recipe-id="meal.recipe.id"
          :recipe-scale="meal.recipeScale ?? 1"
          :use-items="recipeMenuItems"
          :leading-items="leadingItems"
          @mealplan-edit="emit('edit')"
          @mealplan-remove="emit('remove')"
          @mealplan-randomize="emit('randomize')"
        />
        <v-list
          v-else-if="!meal.recipe"
          density="compact"
        >
          <v-list-item
            v-for="item in leadingItems"
            :key="item.event"
            :prepend-icon="item.icon"
            @click="item.event === 'mealplanEdit' ? emit('edit') : emit('remove')"
          >
            <v-list-item-title>{{ item.title }}</v-list-item-title>
          </v-list-item>
        </v-list>
      </v-menu>
    </div>
  </article>
</template>

<script setup lang="ts">
/**
 * One planned meal as a compact row: thumbnail, name, servings and a menu. Tapping a recipe opens
 * it; tapping a note (or anything while editing) opens the entry for editing. While editing, the
 * row gets a drag handle and its meal type becomes a menu.
 */
import MealPlanScaleControl from "./MealPlanScaleControl.vue";
import MealPlanTypeSticker from "./MealPlanTypeSticker.vue";
import { useStaticRoutes } from "~/composables/api";
import type { useMealplans } from "~/composables/use-group-mealplan";
import { usePlanTypeOptions } from "~/composables/use-group-mealplan";
import type { PlanEntryOut } from "~/lib/api/types/meal-plan";

const props = withDefaults(defineProps<{
  meal: PlanEntryOut;
  actions: ReturnType<typeof useMealplans>["actions"];
  editing?: boolean;
}>(), {
  editing: false,
});

const emit = defineEmits<{
  "edit": [];
  "remove": [];
  "randomize": [];
  "cook-today": [];
}>();

const RecipeContextMenuContent = defineAsyncComponent(
  () => import("~/components/Domain/Recipe/RecipeContextMenu/RecipeContextMenuContent.vue"),
);

const i18n = useI18n();
const { $globals } = useNuxtApp();
const auth = useSporkAuth();
const route = useRoute();
const { recipeTinyImage } = useStaticRoutes();
const planTypeOptions = usePlanTypeOptions();

const imageFailed = ref(false);
const menuLoaded = ref(false);

const name = computed(() => props.meal.recipe?.name || props.meal.title || "");
const note = computed(() => props.meal.text || "");

const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");
const recipeRoute = computed(() => props.meal.recipe ? `/g/${groupSlug.value}/r/${props.meal.recipe.slug}` : "");
const linksToRecipe = computed(() => !!props.meal.recipe && !props.editing);

const imageUrl = computed(() => props.meal.recipe?.image
  ? recipeTinyImage(props.meal.recipe.id, props.meal.recipe.image)
  : "");

watch(imageUrl, () => {
  imageFailed.value = false;
});

const recipeMenuItems = {
  delete: false,
  edit: false,
  download: true,
  downloadPdf: true,
  duplicate: false,
  mealplanner: true,
  shoppingList: true,
  print: false,
  printPreferences: false,
  share: true,
  recipeActions: true,
};

const leadingItems = computed(() => [
  {
    title: i18n.t("meal-plan.edit-meal-plan"),
    icon: $globals.icons.calendarEdit,
    color: undefined,
    event: "mealplanEdit",
    isPublic: false,
  },
  ...(props.editing && props.meal.recipe && props.meal.entryType
    ? [{
        title: i18n.t("meal-plan.swap-random"),
        icon: $globals.icons.diceMultiple,
        color: undefined,
        event: "mealplanRandomize",
        isPublic: false,
      }]
    : []),
  {
    title: i18n.t("meal-plan.remove-from-plan"),
    icon: $globals.icons.calendarRemove,
    color: undefined,
    event: "mealplanRemove",
    isPublic: false,
  },
]);
</script>

<style scoped>
.mp-entry {
  position: relative;
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr);
  grid-template-areas:
    "thumb body"
    "thumb foot";
  column-gap: 12px;
  row-gap: 6px;
  padding: 8px;
  margin: 0 -8px;
  border-radius: var(--sp-radius-md);
  transition:
    background-color var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur-fast) var(--sp-ease-pop);
}

/* a note has nothing but its menu in the footer, so the menu sits beside the text instead */
.mp-entry--menu-only {
  grid-template-columns: 52px minmax(0, 1fr) auto;
  grid-template-areas: "thumb body foot";
}

.mp-entry--menu-only .mp-entry__foot {
  align-self: center;
}

/* in a narrow day card the servings and menu get their own full-width line under the picture */
@container mp-day (max-width: 225px) {
  .mp-entry:not(.mp-entry--menu-only, .mp-entry--editing) {
    grid-template-areas:
      "thumb body"
      "foot foot";
  }
}

.mp-entry--editing {
  grid-template-columns: 22px 52px minmax(0, 1fr);
  grid-template-areas:
    "handle thumb body"
    "handle thumb foot";
  column-gap: 8px;
  margin-inline-start: -6px;
}

@media (hover: hover) {
  .mp-entry:hover {
    background: var(--sp-foam);
  }

  .mp-entry:hover .mp-entry__thumb img {
    transform: scale(1.06);
  }
}

.mp-entry:has(.mp-entry__hit:active) {
  transform: scale(0.985);
}

.mp-entry:has(.mp-entry__hit:focus-visible) {
  box-shadow: var(--sp-focus-ring);
}

.mp-entry__handle {
  grid-area: handle;
  align-self: start;
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 22px;
  height: 52px;
  border-radius: 10px;
  background: var(--sp-foam);
  color: var(--sp-ink-muted);
  cursor: grab;
  touch-action: none;
  transition:
    background-color var(--sp-dur-fast) var(--sp-ease-out),
    color var(--sp-dur-fast) var(--sp-ease-out);
}

/* a bigger target for fingers than the visible grip */
.mp-entry__handle::before {
  content: "";
  position: absolute;
  inset: -4px -8px;
}

@media (hover: hover) {
  .mp-entry__handle:hover {
    background: var(--sp-primary-soft);
    color: var(--sp-primary-ink);
  }
}

.mp-entry__scale {
  padding: 2px 8px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-size: 0.8125rem;
  font-weight: 800;
}

.mp-entry__thumb {
  grid-area: thumb;
  align-self: start;
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 14px;
  overflow: hidden;
  background: var(--sp-foam);
  color: var(--sp-ink);
  box-shadow: inset 0 0 0 1px var(--sp-line);
}

.mp-entry__thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform var(--sp-dur-slow) var(--sp-ease-out);
}

.mp-entry--note .mp-entry__thumb {
  background: var(--sp-caramel-soft);
  transform: rotate(-3deg);
  box-shadow: none;
}

.mp-entry__body {
  grid-area: body;
  min-width: 0;
  align-self: center;
}

.mp-entry__title {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1rem;
  line-height: 1.25;
  letter-spacing: -0.005em;
  color: var(--sp-ink);
  text-align: start;
  text-decoration: none;
  overflow-wrap: anywhere;
  padding: 0;
  border: 0;
  background: none;
}

/* the title's hit area covers the whole row; the controls in the footer sit above it */
.mp-entry__hit {
  outline: none;
}

.mp-entry__hit::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  cursor: pointer;
}

.mp-entry__note {
  margin-top: 2px;
  font-size: 0.875rem;
  line-height: 1.4;
  color: var(--sp-ink-muted);
  overflow-wrap: anywhere;
}

.mp-entry__foot {
  grid-area: foot;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 4px;
  min-width: 0;
}

.mp-entry__foot > * {
  position: relative;
  z-index: 1;
}

.mp-entry__menu.v-btn {
  width: 32px;
  height: 32px;
  margin-inline-start: auto;
  margin-block: -4px;
  color: var(--sp-ink-muted);
}

.mp-entry__type-btn {
  display: inline-flex;
  padding: 0;
  border: 0;
  border-radius: var(--sp-radius-pill);
  background: transparent;
  font: inherit;
}

.mp-entry__type-btn:focus-visible {
  outline: none;
}

.mp-entry__type-btn:focus-visible .sp-sticker {
  box-shadow: var(--sp-focus-ring);
}
</style>
