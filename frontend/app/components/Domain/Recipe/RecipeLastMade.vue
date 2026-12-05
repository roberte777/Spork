<template>
  <div>
    <div>
      <BaseDialog
        v-model="madeThisDialog"
        bottom-sheet
        :loading="madeThisFormLoading"
        :icon="$globals.icons.chefHat"
        :title="$t('recipe.made-this')"
        :submit-text="$t('recipe.add-to-timeline')"
        can-submit
        disable-submit-on-enter
        @submit="createTimelineEvent"
      >
        <v-card-text class="rp-made-form">
          <v-form ref="domMadeThisForm">
            <v-textarea
              v-model="newTimelineEvent.eventMessage"
              autofocus
              :label="$t('recipe.comment')"
              :hint="$t('recipe.how-did-it-turn-out')"
              persistent-hint
              rows="3"
              auto-grow
            />
            <fieldset
              v-if="childRecipes.length"
              class="rp-made-form__linked"
            >
              <legend class="rp-made-form__legend">
                {{ $t('recipe.include-linked-recipes') }}
              </legend>
              <v-checkbox
                v-for="(childRecipe, i) in childRecipes"
                :key="childRecipe.recipeId + i"
                v-model="childRecipe.checked"
                hide-details
                density="compact"
                :label="childRecipe.name || ''"
                color="secondary"
              />
            </fieldset>
            <div class="rp-made-form__row">
              <v-menu
                v-model="datePickerMenu"
                :close-on-content-click="false"
                transition="scale-transition"
              >
                <template #activator="{ props: activatorProps }">
                  <v-text-field
                    :model-value="$d(newTimelineEventTimestamp)"
                    :label="$t('general.date')"
                    :prepend-inner-icon="$globals.icons.calendar"
                    v-bind="activatorProps"
                    readonly
                    hide-details
                    class="rp-made-form__date"
                  />
                </template>
                <v-date-picker
                  v-model="newTimelineEventTimestamp"
                  hide-header
                  :first-day-of-week="firstDayOfWeek"
                  :local="$i18n.locale"
                  @update:model-value="datePickerMenu = false"
                />
              </v-menu>
              <AppButtonUpload
                v-if="!newTimelineEventImage"
                url="none"
                file-name="image"
                accept="image/*"
                :post="false"
                @uploaded="uploadImage"
              >
                <template #default="{ isSelecting, onButtonClick }">
                  <v-btn
                    variant="tonal"
                    color="secondary"
                    :loading="isSelecting"
                    :prepend-icon="$globals.icons.upload"
                    @click="onButtonClick"
                  >
                    {{ $t("recipe.upload-image") }}
                  </v-btn>
                </template>
              </AppButtonUpload>
              <v-btn
                v-else
                color="error"
                variant="tonal"
                :prepend-icon="$globals.icons.close"
                @click="clearImage"
              >
                {{ $t("recipe.remove-image") }}
              </v-btn>
            </div>
            <ImageCropper
              v-if="newTimelineEventImage && newTimelineEventImagePreviewUrl"
              class="mt-4"
              :img="newTimelineEventImagePreviewUrl"
              cropper-width="100%"
              @save="updateUploadedImage"
            />
          </v-form>
        </v-card-text>
      </BaseDialog>
    </div>
    <button
      v-if="lastMadeReady"
      type="button"
      class="rp-made sp-press"
      :class="{ 'rp-made--never': !lastMade }"
      @click="madeThisDialog = true"
    >
      <span class="rp-made__tile sp-icon-tile sp-icon-tile--caramel">
        <v-icon
          :icon="$globals.icons.calendar"
          size="18"
        />
      </span>
      <span class="rp-made__text">
        <span class="rp-made__label">{{ $t("recipe-page.last-made") }}</span>
        <span class="rp-made__date">{{ lastMade ? $d(new Date(lastMade), { month: "short", day: "numeric", year: "numeric" }) : $t("recipe-page.not-made-yet") }}</span>
      </span>
      <span class="rp-made__action">
        <v-icon
          :icon="$globals.icons.createAlt"
          size="18"
        />
        {{ $t("recipe-page.i-made-this") }}
      </span>
    </button>
  </div>
</template>

<script setup lang="ts">
import { whenever } from "@vueuse/core";
import { formatISO } from "date-fns";
import { useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import { useHouseholdSelf } from "~/composables/use-households";
import type { RecipeOut, RecipeTimelineEventIn, RecipeTimelineEventOut } from "~/lib/api/types/recipe";
import type { VForm } from "~/types/auto-forms";

const props = defineProps<{ recipe: RecipeOut }>();
const emit = defineEmits<{
  eventCreated: [event: RecipeTimelineEventOut];
}>();

const madeThisDialog = ref(false);
const userApi = useUserApi();
const { household } = useHouseholdSelf();
const i18n = useI18n();
const auth = useSporkAuth();
const domMadeThisForm = ref<VForm>();
const newTimelineEvent = ref<RecipeTimelineEventIn>({
  subject: "",
  eventType: "comment",
  eventMessage: "",
  timestamp: undefined,
  recipeId: props.recipe.id,
});
const newTimelineEventImage = ref<Blob | File>();
const newTimelineEventImageName = ref<string>("");
const newTimelineEventImagePreviewUrl = ref<string>();
const newTimelineEventTimestamp = ref<Date>(new Date());
const newTimelineEventTimestampString = computed(() => {
  return formatISO(newTimelineEventTimestamp.value, { representation: "date" });
});

const lastMade = ref<string>();
const lastMadeReady = ref(false);
onMounted(async () => {
  if (auth.user?.value?.householdSlug) {
    const { data } = await userApi.households.getCurrentUserHouseholdRecipe(props.recipe.slug);
    lastMade.value = data?.lastMade;
  }

  lastMadeReady.value = true;
});

type ChildRecipe = NonNullable<RecipeOut["recipeIngredient"][number]["referencedRecipe"]> & { checked: boolean; recipeId: string };

// Linked recipes the user can also mark as made. A ref (not a computed) so the checkboxes can
// change `checked` and see it.
const childRecipes = ref<ChildRecipe[]>([]);
watch(
  () => props.recipe.recipeIngredient,
  (ingredients) => {
    childRecipes.value = (ingredients ?? []).flatMap(ingredient => ingredient.referencedRecipe
      ? [{ ...ingredient.referencedRecipe, checked: false, recipeId: ingredient.referencedRecipe.id || "" }]
      : []);
  },
  { immediate: true },
);

whenever(
  () => madeThisDialog.value,
  () => {
    // Set timestamp to now
    newTimelineEventTimestamp.value = new Date();
  },
);

const firstDayOfWeek = computed(() => {
  return household.value?.preferences?.firstDayOfWeek || 0;
});

function clearImage() {
  newTimelineEventImage.value = undefined;
  newTimelineEventImageName.value = "";
  newTimelineEventImagePreviewUrl.value = undefined;
}

function uploadImage(fileObject: File) {
  newTimelineEventImage.value = fileObject;
  newTimelineEventImageName.value = fileObject.name;
  newTimelineEventImagePreviewUrl.value = URL.createObjectURL(fileObject);
}

function updateUploadedImage(fileObject: Blob) {
  newTimelineEventImage.value = fileObject;
  newTimelineEventImagePreviewUrl.value = URL.createObjectURL(fileObject);
}

const datePickerMenu = ref(false);
const madeThisFormLoading = ref(false);

function resetMadeThisForm() {
  madeThisFormLoading.value = false;

  newTimelineEvent.value.eventMessage = "";
  newTimelineEvent.value.timestamp = undefined;
  clearImage();
  madeThisDialog.value = false;
  domMadeThisForm.value?.reset();
}

async function createTimelineEvent() {
  if (!newTimelineEventTimestampString.value) {
    return;
  }

  madeThisFormLoading.value = true;

  newTimelineEvent.value.recipeId = props.recipe.id;
  // Note: auth.user is now a ref
  newTimelineEvent.value.subject = i18n.t("recipe.user-made-this", { user: auth.user.value?.fullName });

  // the user only selects the date, so we set the time to end of day local time
  // we choose the end of day so it always comes after "new recipe" events
  newTimelineEvent.value.timestamp = new Date(newTimelineEventTimestampString.value + "T23:59:59").toISOString();

  let newEvent: RecipeTimelineEventOut | null = null;
  try {
    const eventResponse = await userApi.recipes.createTimelineEvent(newTimelineEvent.value);
    newEvent = eventResponse.data;
    if (!newEvent) {
      throw new Error("No event created");
    }
  }
  catch (error) {
    console.error("Failed to create timeline event:", error);
    alert.error(i18n.t("recipe.failed-to-add-to-timeline"));
    resetMadeThisForm();
    return;
  }

  // we also update the recipe's last made value
  if (!lastMade.value || newTimelineEvent.value.timestamp > lastMade.value) {
    try {
      lastMade.value = newTimelineEvent.value.timestamp;
      await userApi.recipes.updateLastMade(props.recipe.slug, newTimelineEvent.value.timestamp);
    }
    catch (error) {
      console.error("Failed to update last made date:", error);
      alert.error(i18n.t("recipe.failed-to-update-recipe"));
    }
  }

  for (const childRecipe of childRecipes.value) {
    if (!childRecipe.checked) {
      continue;
    }

    const childTimelineEvent = {
      ...newTimelineEvent.value,
      recipeId: childRecipe.recipeId,
      eventMessage: i18n.t("recipe.made-for-recipe", { recipe: childRecipe.name }),
      image: undefined,
    };
    try {
      await userApi.recipes.createTimelineEvent(childTimelineEvent);
    }
    catch (error) {
      console.error(`Failed to create timeline event for child recipe ${childRecipe.slug}:`, error);
    }

    if (newTimelineEvent.value.timestamp) {
      try {
        const { data } = await userApi.households.getCurrentUserHouseholdRecipe(childRecipe.slug || "");
        if (!data?.lastMade || newTimelineEvent.value.timestamp > data.lastMade) {
          await userApi.recipes.updateLastMade(childRecipe.slug || "", newTimelineEvent.value.timestamp);
        }
      }
      catch (error) {
        console.error(`Failed to update last made date for child recipe ${childRecipe.slug}:`, error);
      }
    }
  }

  // update the image, if provided
  let imageError = false;
  if (newTimelineEventImage.value) {
    try {
      const imageResponse = await userApi.recipes.updateTimelineEventImage(
        newEvent.id,
        newTimelineEventImage.value,
        newTimelineEventImageName.value,
      );
      if (imageResponse.data) {
        newEvent.image = imageResponse.data.image;
      }
    }
    catch (error) {
      imageError = true;
      console.error("Failed to upload image for timeline event:", error);
    }
  }
  if (imageError) {
    alert.error(i18n.t("recipe.added-to-timeline-but-failed-to-add-image"));
  }
  else {
    alert.success(i18n.t("recipe.added-to-timeline"));
  }

  resetMadeThisForm();
  emit("eventCreated", newEvent);
}
</script>

<style scoped>
.rp-made {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  max-width: 100%;
  min-height: 52px;
  padding: 6px 6px 6px 8px;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  box-shadow: var(--sp-shadow-xs);
  color: var(--sp-ink);
  font: inherit;
  text-align: start;
  cursor: pointer;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .rp-made:hover {
    box-shadow: var(--sp-shadow-sm);
  }

  .rp-made:hover .rp-made__action {
    background: var(--sp-primary);
    color: rgb(var(--v-theme-on-primary));
  }
}

.rp-made__tile.sp-icon-tile {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  transform: none;
}

.rp-made__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.25;
}

.rp-made__label {
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.rp-made__date {
  font-weight: 800;
  font-size: 0.9375rem;
}

.rp-made--never .rp-made__date {
  font-weight: 600;
  color: var(--sp-ink-muted);
}

.rp-made__action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex: none;
  height: 40px;
  padding: 0 16px 0 12px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  font-weight: 800;
  font-size: 0.9375rem;
  white-space: nowrap;
  transition:
    background-color var(--sp-dur) var(--sp-ease-out),
    color var(--sp-dur) var(--sp-ease-out);
}

.rp-made-form__linked {
  margin-top: 16px;
  padding: 10px 14px 6px;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-md);
}

.rp-made-form__legend {
  padding: 0 6px;
  font-weight: 700;
  font-size: 0.9375rem;
}

.rp-made-form__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-top: 20px;
}

.rp-made-form__date {
  flex: 1 1 180px;
  max-width: 240px;
}
</style>
