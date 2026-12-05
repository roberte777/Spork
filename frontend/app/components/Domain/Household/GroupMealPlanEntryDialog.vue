<template>
  <BaseDialog
    v-model="dialog"
    :title="entry ? $t('meal-plan.update-this-meal-plan') : $t('meal-plan.create-a-new-meal-plan')"
    :submit-text="entry ? $t('general.update') : $t('general.create')"
    :icon="$globals.icons.foods"
    :submit-disabled="submitDisabled"
    color="primary"
    width="1000"
    bottom-sheet
    can-submit
    disable-submit-on-enter
    @submit="submit"
  >
    <v-card-text class="mp-entry-dialog">
      <div class="mp-entry-dialog__settings">
        <section class="mp-entry-dialog__section mp-entry-dialog__section--what">
          <h3 class="mp-entry-dialog__heading">
            {{ $t("meal-plan.dialog-what") }}
          </h3>
          <v-btn-toggle
            v-model="entryMode"
            mandatory
            class="w-100"
          >
            <v-btn
              value="recipe"
              class="flex-grow-1"
              :prepend-icon="$globals.icons.silverwareForkKnife"
            >
              {{ $t("general.recipe") }}
            </v-btn>
            <v-btn
              value="note"
              class="flex-grow-1"
              :prepend-icon="$globals.icons.textBox"
            >
              {{ $t("meal-plan.note") }}
            </v-btn>
          </v-btn-toggle>
        </section>

        <section class="mp-entry-dialog__section">
          <h3 class="mp-entry-dialog__heading">
            {{ $t("meal-plan.dialog-meal") }}
          </h3>
          <MealPlanTypePicker v-model="entryType" />
        </section>

        <section
          v-if="isRecipe && recipe"
          class="mp-entry-dialog__section"
        >
          <h3 class="mp-entry-dialog__heading">
            {{ $t("recipe.servings") }}
          </h3>
          <MealPlanServingsStepper
            v-model="recipeScale"
            :recipe-servings="recipeServings"
            :name="recipe.name"
            large
          />
        </section>

        <section class="mp-entry-dialog__section">
          <h3 class="mp-entry-dialog__heading">
            {{ $t("meal-plan.dialog-when") }}
          </h3>
          <div class="mp-entry-dialog__calendar">
            <MealPlanDatePicker v-model="pickerModel" :multiple="pickerMultiple" :entry-type="entryType" />
          </div>

          <!-- the dates are part of the label, so they stay with the switch instead of floating above the next field -->
          <v-switch
            v-if="showWeekOption"
            v-model="isWeekEntry"
            color="primary"
            hide-details
          >
            <template #label>
              <div>
                <div>{{ $t("meal-plan.plan-for-the-whole-week") }}</div>
                <div v-if="isWeekEntry" class="text-caption text-medium-emphasis">
                  {{ $d(weekRange.start, "short") }} - {{ $d(weekRange.end, "short") }}
                </div>
              </div>
            </template>
          </v-switch>
        </section>
      </div>

      <!-- both modes fill the same pane, so the dialog doesn't resize when switching between them -->
      <div class="entry-detail">
        <RecipeSelector
          v-if="isRecipe"
          ref="selector"
          v-model="recipe"
          height="auto"
          :query-filter="ruleQueryFilter"
        >
          <template #filters>
            <v-switch
              v-model="ignoreRules"
              class="ignore-rules-switch flex-grow-0 ms-auto"
              color="primary"
              density="compact"
              hide-details
              :disabled="!applicableRuleFilter"
              :label="$t('meal-plan.ignore-rules')"
            />
          </template>

          <template #no-results>
            <v-alert
              v-if="ruleQueryFilter"
              type="info"
              variant="tonal"
            >
              <div>{{ $t("meal-plan.no-recipes-match-your-rules") }}</div>
              <v-btn
                class="mt-2"
                size="small"
                color="secondary"
                variant="tonal"
                @click="ignoreRules = true"
              >
                {{ $t("meal-plan.ignore-rules") }}
              </v-btn>
            </v-alert>
            <v-alert
              v-else
              type="info"
              variant="tonal"
              :text="$t('search.no-results')"
            />
          </template>
        </RecipeSelector>

        <div v-else class="mp-entry-dialog__note">
          <v-text-field
            v-model="title"
            :label="$t('meal-plan.meal-title')"
            :rules="[validators.required]"
          />
          <v-textarea
            v-model="text"
            :label="$t('meal-plan.meal-note')"
            rows="6"
          />
        </div>
      </div>
    </v-card-text>
  </BaseDialog>
</template>

<script setup lang="ts">
import MealPlanServingsStepper from "~/components/Domain/Mealplan/MealPlanServingsStepper.vue";
import MealPlanTypePicker from "~/components/Domain/Mealplan/MealPlanTypePicker.vue";
import RecipeSelector from "~/components/Domain/Recipe/RecipeSelector.vue";
import { useMealPlanEntryDates } from "~/composables/use-group-mealplan";
import { buildRuleQueryFilter, useMealplanRules } from "~/composables/use-mealplan-rules";
import { useUserMealPlanPreferences } from "~/composables/use-users/preferences";
import { validators } from "~/composables/use-validators";
import type { PlanEntryCreate, PlanEntryType, PlanEntryOut, PlanEntryUpdate } from "~/lib/api/types/meal-plan";
import type { RecipeSummary } from "~/lib/api/types/recipe";

interface Props {
  entry?: PlanEntryOut | null;
  date?: Date | null;
  /** Set when creating an entry for a week rather than a specific day */
  endDate?: Date | null;
  /** Whether a new entry starts as a recipe or a note */
  initialMode?: "recipe" | "note";
}
const props = withDefaults(defineProps<Props>(), {
  entry: null,
  date: null,
  endDate: null,
  initialMode: "recipe",
});

const emit = defineEmits<{
  create: [payload: PlanEntryCreate];
  update: [payload: PlanEntryUpdate];
}>();

const dialog = defineModel<boolean>({ required: true });

const { rules } = useMealplanRules();

const selector = ref<InstanceType<typeof RecipeSelector> | null>(null);

const entryMode = ref<"recipe" | "note">("recipe");
const { selectedDate, isWeekEntry, weekRange, entryDates, entryDatesPayload, pickerModel, pickerMultiple }
  = useMealPlanEntryDates();
const entryType = ref<PlanEntryType>("dinner");
const recipe = ref<RecipeSummary | null>(null);
const recipeScale = ref(1);
const title = ref("");
const text = ref("");
const ignoreRules = ref(false);

const isRecipe = computed(() => entryMode.value === "recipe");

const mealPlanPreferences = useUserMealPlanPreferences();
const showWeekOption = computed(() => mealPlanPreferences.value.mode === "weeks" || isWeekEntry.value);

const applicableRuleFilter = computed(() => buildRuleQueryFilter(
  rules.value,
  entryDates.value.date,
  entryType.value,
  entryDates.value.endDate,
));
const ruleQueryFilter = computed(() => ignoreRules.value ? null : applicableRuleFilter.value);

const recipeServings = computed(() => recipe.value?.recipeServings || recipe.value?.recipeYieldQuantity || 1);

// a scale is only meaningful for the recipe it was chosen for
watch(() => recipe.value?.id, () => {
  recipeScale.value = 1;
}, { flush: "sync" });

const submitDisabled = computed(() => isRecipe.value ? !recipe.value : !title.value.trim());

function parseEntryDate(date: string) {
  const [year, month, day] = date.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function initialize() {
  entryMode.value = props.entry ? (props.entry.recipeId ? "recipe" : "note") : props.initialMode;
  selectedDate.value = props.entry ? parseEntryDate(props.entry.date) : props.date ?? new Date();
  isWeekEntry.value = props.entry ? !!props.entry.endDate : !!props.endDate;
  entryType.value = props.entry?.entryType ?? "dinner";
  recipe.value = props.entry?.recipe ?? null;
  recipeScale.value = props.entry?.recipeScale ?? 1;
  title.value = props.entry?.title ?? "";
  text.value = props.entry?.text ?? "";
  ignoreRules.value = false;
  selector.value?.reset();
}

function submit() {
  const payload = {
    ...entryDatesPayload.value,
    entryType: entryType.value,
    title: isRecipe.value ? "" : title.value,
    text: isRecipe.value ? "" : text.value,
    recipeId: isRecipe.value ? recipe.value?.id : null,
    recipeScale: isRecipe.value ? recipeScale.value : 1,
  };

  if (props.entry) {
    emit("update", {
      ...payload,
      id: props.entry.id,
      groupId: props.entry.groupId,
      userId: props.entry.userId,
    });
  }
  else {
    emit("create", payload);
  }
}

watch(dialog, (isOpen) => {
  if (isOpen) {
    initialize();
  }
});
</script>

<style scoped>
.mp-entry-dialog {
  display: grid;
  grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
  gap: 8px 28px;
  padding-top: 4px;
}

.mp-entry-dialog__settings {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-width: 0;
}

.mp-entry-dialog__heading {
  margin: 0 0 8px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.05rem;
}

.mp-entry-dialog__calendar {
  border-radius: var(--sp-radius-lg);
  background: var(--sp-foam);
  padding: 4px;
}

.mp-entry-dialog__calendar :deep(.v-picker) {
  background: transparent;
}

.mp-entry-dialog__calendar :deep(.v-date-picker) {
  width: 100%;
}

.entry-detail {
  position: relative;
  min-width: 0;
  min-height: clamp(320px, 45vh, 520px);
}

/*
  Take the pane out of flow so a long result list scrolls inside it instead of growing the
  dialog, while it still stretches to the height of the settings column beside it.
*/
.entry-detail > * {
  position: absolute;
  inset: 0;
  overflow-y: auto;
}

.mp-entry-dialog__note {
  padding-top: 4px;
}

/* v-switch reserves a taller control than the filter buttons next to it */
.ignore-rules-switch {
  --v-input-control-height: 28px;
  align-self: flex-start;
}

/* One column on phones and narrow tablets: recipe or note, the recipe list, then the rest */
@media (max-width: 959.98px) {
  .mp-entry-dialog {
    grid-template-columns: minmax(0, 1fr);
    gap: 18px;
  }

  .mp-entry-dialog__settings {
    display: contents;
  }

  .mp-entry-dialog__section {
    order: 3;
  }

  .mp-entry-dialog__section--what {
    order: 1;
  }

  .entry-detail {
    order: 2;
    min-height: min(48vh, 400px);
  }
}
</style>
