<template>
  <section @keyup.ctrl.z="undoMerge">
    <!-- Ingredient Link Editor -->
    <BaseDialog
      v-model="dialog"
      :title="$t('recipe.link-references')"
      :icon="$globals.icons.link"
      width="100%"
      max-width="600px"
      max-height="60%"
    >
      <div class="rp-link">
        <blockquote class="rp-link__step">
          {{ activeDialogStepText }}
        </blockquote>

        <h3 class="rp-link__heading">
          {{ $t("recipe.ingredients") }}
        </h3>
        <template v-if="Object.keys(groupedUnusedIngredients).length > 0">
          <p class="rp-link__label">
            {{ $t("recipe.unlinked") }}
          </p>
          <template
            v-for="(ingredients, title) in groupedUnusedIngredients"
            :key="title"
          >
            <p
              v-if="title"
              class="rp-link__group"
            >
              {{ title }}
            </p>
            <v-checkbox-btn
              v-for="ing in ingredients"
              :key="ing.referenceId"
              v-model="activeRefs"
              :value="ing.referenceId"
              color="secondary"
              class="rp-link__option"
            >
              <template #label>
                <RecipeIngredientHtml
                  :ingredient="ing"
                  :scale="scale"
                />
              </template>
            </v-checkbox-btn>
          </template>
        </template>

        <template v-if="Object.keys(groupedUsedIngredients).length > 0">
          <p class="rp-link__label">
            {{ $t("recipe.linked-to-other-step") }}
          </p>
          <template
            v-for="(ingredients, title) in groupedUsedIngredients"
            :key="title"
          >
            <p
              v-if="title"
              class="rp-link__group"
            >
              {{ title }}
            </p>
            <v-checkbox-btn
              v-for="ing in ingredients"
              :key="ing.referenceId"
              v-model="activeRefs"
              :value="ing.referenceId"
              color="secondary"
              class="rp-link__option"
            >
              <template #label>
                <RecipeIngredientHtml
                  :ingredient="ing"
                  :scale="scale"
                />
              </template>
            </v-checkbox-btn>
          </template>
        </template>

        <h3 class="rp-link__heading">
          {{ $t("recipe.notes") }}
        </h3>
        <p
          v-if="linkableNotes.length === 0"
          class="rp-link__empty"
        >
          {{ $t('recipe.no-notes-to-link') }}
        </p>
        <v-checkbox-btn
          v-for="note in linkableNotes"
          :key="note.referenceId"
          v-model="activeNoteReferenceIds"
          :value="note.referenceId"
          color="secondary"
          class="rp-link__option"
        >
          <template #label>
            {{ note.title || $t('recipe.note') }}
          </template>
        </v-checkbox-btn>
      </div>

      <template #card-actions>
        <div class="rp-link__actions">
          <BaseButton
            class="rp-link__cancel"
            cancel
            @click="closeDialog"
          />
          <v-btn
            variant="tonal"
            color="secondary"
            :prepend-icon="$globals.icons.robot"
            @click="autoSetReferences"
          >
            {{ $t("recipe.auto") }}
          </v-btn>
          <v-btn
            v-if="availableDialogNextStep"
            variant="tonal"
            color="primary"
            :append-icon="$globals.icons.forward"
            @click="saveAndOpenNextDialogLinks"
          >
            {{ $t("recipe.nextStep") }}
          </v-btn>
          <BaseButton
            save
            @click="saveDialogLinks"
          />
        </div>
      </template>
    </BaseDialog>

    <header
      v-if="!isCookMode && !isEditForm"
      class="rp-steps__head"
    >
      <div class="rp-steps__titles">
        <span class="sp-eyebrow rp-steps__eyebrow">{{ $t("recipe-page.step-by-step") }}</span>
        <h2 class="rp-steps__title">
          {{ $t("recipe.instructions") }}
        </h2>
      </div>
      <v-btn
        class="rp-steps__cook"
        color="primary"
        variant="tonal"
        :prepend-icon="$globals.icons.chefHat"
        @click="toggleCookMode()"
      >
        {{ $t("recipe-page.cook-mode") }}
      </v-btn>
    </header>
    <v-bottom-sheet
      v-model="linkedNotesSheetOpen"
      max-width="900"
      inset
    >
      <v-card>
        <v-card-title class="d-flex align-center">
          <v-icon size="20" class="mr-2">
            {{ $globals.icons.noteTextOutline }}
          </v-icon>
          {{ $t('recipe.linked-notes-with-count', { count: activeStepLinkedNotes.length }) }}
          <v-spacer />
          <v-btn
            icon
            variant="text"
            density="comfortable"
            :aria-label="$t('general.close')"
            @click="linkedNotesSheetOpen = false"
          >
            <v-icon>{{ $globals.icons.close }}</v-icon>
          </v-btn>
        </v-card-title>
        <v-divider />
        <v-card-text class="pt-4">
          <template
            v-for="(note, noteIndex) in activeStepLinkedNotes"
            :key="note.referenceId ?? note.title"
          >
            <v-divider
              v-if="noteIndex > 0"
              class="my-3"
            />
            <div class="rp-sheet-note__title sp-hand">
              {{ note.title || $t('recipe.note') }}
            </div>
            <SafeMarkdown
              class="rp-sheet-note__text"
              :source="note.text"
            />
          </template>
        </v-card-text>
      </v-card>
    </v-bottom-sheet>
    <VueDraggable
      v-model="instructionList"
      :disabled="!isEditForm"
      handle=".handle"
      :delay="250"
      :delay-on-touch-only="true"
      v-bind="{
        animation: 200,
        group: 'recipe-instructions',
        ghostClass: 'ghost',
      }"
      @start="drag = true"
      @end="onDragEnd"
    >
      <TransitionGroup
        type="transition"
      >
        <div
          v-for="(step, index) in instructionList"
          :key="step.id!"
          class="list-group-item rp-steps__item"
          :style="{ '--i': index }"
        >
          <!-- Section title between steps -->
          <template v-if="step.id && showTitleEditor[step.id]">
            <div
              v-if="isEditForm"
              class="rp-sec rp-sec--edit"
            >
              <v-text-field
                v-model="step.title"
                class="rp-sec__field"
                density="comfortable"
                :label="$t('recipe.section-title')"
                hide-details
                :autofocus="autofocusSectionId === step.id"
                @update:focused="onSectionTitleFocused(step.id, $event)"
              />
            </div>
            <button
              v-else
              type="button"
              class="rp-sec"
              :aria-label="$t('recipe-page.toggle-section', { section: step.title })"
              @click="toggleCollapseSection(index)"
            >
              <span class="rp-sec__title">{{ step.title }}</span>
              <BaseSquiggle
                class="rp-sec__squiggle"
                :width="60"
                :thickness="2.5"
                :animate="false"
              />
            </button>
          </template>

          <!-- Editing a step -->
          <div
            v-if="isEditForm"
            class="rp-step-edit"
          >
            <div class="rp-step-edit__head">
              <span
                class="rp-step-edit__handle handle"
                :title="$t('recipe-page.drag-to-reorder')"
              >
                <v-icon
                  :icon="$globals.icons.arrowUpDown"
                  size="24"
                />
              </span>
              <span
                class="rp-step-edit__num"
                aria-hidden="true"
              >{{ index + 1 }}</span>
              <v-text-field
                v-model="step.summary"
                class="rp-step-edit__summary"
                hide-details
                density="compact"
                :aria-label="$t('recipe-page.step-number', { step: index + 1 })"
                :placeholder="$t('recipe-page.step-number', { step: index + 1 })"
              />
              <BaseButtonGroup
                class="rp-step-edit__actions"
                :large="false"
                :buttons="[
                  {
                    icon: $globals.icons.delete,
                    text: $t('general.delete'),
                    event: 'delete',
                  },
                  {
                    icon: $globals.icons.dotsVertical,
                    text: $t('general.menu'),
                    event: 'open',
                    children: [
                      {
                        text: sectionTitleLabel(step.id),
                        event: 'toggle-section',
                      },
                      {
                        text: $t('recipe.link-references'),
                        event: 'link-references',
                      },
                      {
                        text: $t('recipe.upload-image'),
                        event: 'upload-image',
                      },
                      {
                        icon: previewStates[index] ? $globals.icons.edit : $globals.icons.eye,
                        text: previewStates[index] ? $t('recipe.edit-markdown') : $t('markdown-editor.preview-markdown-button-label'),
                        event: 'preview-step',
                        divider: true,
                      },
                      {
                        text: $t('recipe.merge-above'),
                        event: 'merge-above',
                      },
                      {
                        text: $t('recipe.move-to-top'),
                        event: 'move-to-top',
                      },
                      {
                        text: $t('recipe.move-to-bottom'),
                        event: 'move-to-bottom',
                      },
                      {
                        text: $t('recipe.insert-above'),
                        event: 'insert-above',
                      },
                      {
                        text: $t('recipe.insert-below'),
                        event: 'insert-below',
                      },
                    ],
                  },
                ]"
                @merge-above="mergeAbove(index - 1, index)"
                @move-to-top="moveTo('top', index)"
                @move-to-bottom="moveTo('bottom', index)"
                @insert-above="insert(index)"
                @insert-below="insert(index + 1)"
                @toggle-section="toggleShowTitle(step.id!)"
                @link-references="openReferenceDialog(index)"
                @preview-step="togglePreviewState(index)"
                @upload-image="openImageUpload(index)"
                @delete="instructionList.splice(index, 1)"
              />
            </div>

            <v-progress-linear
              v-if="loadingStates[index]"
              :active="true"
              :indeterminate="true"
              class="mb-2"
            />

            <DropZone
              @drop="(f) => handleImageDrop(index, f)"
              @drop-url="(u) => handleImageUrlDrop(index, u)"
              @drop-unsupported="notifyUnsupportedDrop"
            >
              <div
                class="rp-step-edit__body"
                @click="$emit('click-instruction-field', `${index}.text`)"
              >
                <MarkdownEditor
                  v-model="instructionList[index]['text']"
                  v-model:preview="previewStates[index]"
                  class="mb-2"
                  :display-preview="false"
                  :textarea="{
                    hint: $t('recipe.attach-images-hint'),
                    persistentHint: true,
                  }"
                />
                <ul
                  v-if="step.ingredientReferences && step.ingredientReferences.length"
                  class="rp-step-edit__links"
                  :aria-label="$t('recipe.linked-ingredients')"
                >
                  <template
                    v-for="(linkRef, i) in step.ingredientReferences"
                    :key="linkRef.referenceId ?? i"
                  >
                    <li
                      v-if="linkRef.referenceId && ingredientLookup[linkRef.referenceId]"
                      class="rp-step-edit__link"
                    >
                      <RecipeIngredientHtml
                        :ingredient="ingredientLookup[linkRef.referenceId]"
                        :scale="scale"
                      />
                    </li>
                  </template>
                </ul>
                <ul
                  v-if="step.noteReferences && step.noteReferences.length"
                  class="rp-step-edit__links"
                  :aria-label="$t('recipe.notes')"
                >
                  <li
                    v-for="(noteRef, i) in step.noteReferences"
                    :key="noteRef.referenceId ?? i"
                    class="rp-step-edit__link rp-step-edit__link--note"
                  >
                    <v-icon
                      size="16"
                      :icon="$globals.icons.noteTextOutline"
                    />
                    {{ noteRef.referenceId != null ? (noteLookup[noteRef.referenceId] || $t('recipe.note')) : '' }}
                  </li>
                </ul>
                <CookTime
                  class="rp-step-edit__time"
                  :model-value="step.durationSeconds ?? null"
                  :is-edit-mode="isEditForm"
                  @update:model-value="step.durationSeconds = $event"
                />
              </div>
            </DropZone>
          </div>

          <!-- Reading a step: tap it (or its number) to mark it done -->
          <article
            v-else
            class="rp-step"
            :class="{ 'rp-step--done': isDone(index), 'rp-step--cook': isCookMode }"
            @click="onStepClick($event, index)"
          >
            <button
              type="button"
              class="rp-step__num"
              :aria-pressed="isDone(index) ? 'true' : 'false'"
              :aria-label="isDone(index)
                ? $t('recipe-page.mark-step-not-done', { step: index + 1 })
                : $t('recipe-page.mark-step-done', { step: index + 1 })"
              @click.stop="toggleDisabled(index)"
            >
              <span class="rp-step__digit">{{ index + 1 }}</span>
              <svg
                class="rp-step__tick"
                viewBox="0 0 24 24"
                aria-hidden="true"
                focusable="false"
              >
                <path
                  d="M5.6 12.8 C7.4 14.1 8.7 15.6 10 17.6 C12.4 13.1 15 9.6 18.8 6.6"
                  pathLength="1"
                />
              </svg>
            </button>
            <div class="rp-step__body">
              <div class="rp-step__head">
                <span class="rp-step__eyebrow">{{ $t("recipe-page.step") }}</span>
                <SafeMarkdown
                  v-if="step.summary"
                  class="rp-step__summary"
                  :source="step.summary"
                />
                <span class="rp-step__aside">
                  <span
                    v-if="step.durationSeconds"
                    class="rp-step__time"
                  >
                    <v-icon
                      :icon="$globals.icons.clockOutline"
                      size="16"
                    />
                    <CookTime
                      :model-value="step.durationSeconds ?? null"
                      :is-edit-mode="false"
                    />
                  </span>
                  <v-btn
                    v-if="hasLinkedNotes(step) && !isCookMode"
                    class="rp-step__notes"
                    variant="tonal"
                    color="secondary"
                    size="small"
                    :prepend-icon="$globals.icons.noteTextOutline"
                    @click.stop="openLinkedNotesSheet(step)"
                  >
                    {{ $t('recipe-page.linked-notes', linkedNotesForStep(step).length) }}
                  </v-btn>
                </span>
              </div>

              <div class="rp-step__content">
                <div
                  v-if="isCookMode && hasCookModeLinkedContent(step) && !isDone(index)"
                  class="rp-step__linked"
                >
                  <RecipeIngredients
                    v-if="hasLinkedIngredients(step)"
                    :value="recipe.recipeIngredient.filter((ing) => {
                      if (!step.ingredientReferences) return false
                      return step.ingredientReferences.map((ref) => ref.referenceId).includes(ing.referenceId || '')
                    })"
                    :scale="scale"
                    :is-cook-mode="isCookMode"
                    :storage-key="ingredientStorageKey"
                  />
                  <div
                    v-if="hasLinkedNotes(step)"
                    class="rp-step__linked-notes"
                  >
                    <div
                      v-for="note in linkedNotesForStep(step)"
                      :key="note.referenceId ?? note.title"
                      class="rp-step__linked-note"
                    >
                      <div class="rp-step__linked-note-title sp-hand">
                        {{ note.title || $t('recipe.note') }}
                      </div>
                      <SafeMarkdown :source="note.text" />
                    </div>
                  </div>
                </div>
                <SafeMarkdown
                  class="rp-step__text markdown"
                  :source="step.text"
                />
              </div>
            </div>
          </article>
        </div>
      </TransitionGroup>
    </VueDraggable>
  </section>
</template>

<script setup lang="ts">
import { VueDraggable } from "vue-draggable-plus";
import { computed, nextTick, onMounted, ref, watch } from "vue";
import type { RecipeStep, RecipeNote, RecipeIngredient, RecipeAsset, RecipeOut } from "~/lib/api/types/recipe";
import { uuid4 } from "~/composables/use-utils";
import { useUserApi, useStaticRoutes } from "~/composables/api";
import { usePageState } from "~/composables/recipe-page/shared-state";
import { useExtractIngredientReferences } from "~/composables/recipe-page/use-extract-ingredient-references";
import DropZone from "~/components/global/DropZone.vue";
import { alert } from "~/composables/use-toast";
import RecipeIngredients from "~/components/Domain/Recipe/RecipeIngredients.vue";
import RecipeIngredientHtml from "~/components/Domain/Recipe/RecipeIngredientHtml.vue";
import { mergeSteps, undoStepMerge, type StepMerge } from "~/lib/recipe/instruction-merge";
import CookTime from "./CookTime.vue";

const instructionList = defineModel<RecipeStep[]>("modelValue", { required: true, default: () => [] });
const assets = defineModel<RecipeAsset[]>("assets", { required: true, default: () => [] });

const props = defineProps({
  recipe: {
    type: Object as () => RecipeOut,
    required: true,
  },
  scale: {
    type: Number,
    default: 1,
  },
  ingredientStorageKey: {
    type: String,
    default: undefined,
  },
});

const emit = defineEmits(["click-instruction-field", "update:assets"]);

const i18n = useI18n();
const { isCookMode, toggleCookMode, isEditForm } = usePageState(props.recipe.slug);
const { extractIngredientReferences } = useExtractIngredientReferences();

const dialog = ref(false);
const disabledSteps = ref<number[]>([]);
const unusedIngredients = ref<RecipeIngredient[]>([]);
const usedIngredients = ref<RecipeIngredient[]>([]);

const showTitleEditor = ref<{ [key: string]: boolean }>({});
// set when a section is opened from the toolbar, cleared once its field takes focus, so that
// scrolling an already-open section back into view does not pull focus again
const autofocusSectionId = ref<string | null>(null);

// ===============================================================
// UI State Helpers

function hasSectionTitle(title: string | undefined) {
  return !(title === null || title === "" || title === undefined);
}

watch(instructionList, (v) => {
  disabledSteps.value = [];

  v.forEach((element: RecipeStep) => {
    // Only derive visibility for steps we have not seen yet. This watcher is deep, so it also
    // fires while the user is typing a section title, and re-deriving would close the editor
    // the moment they cleared the text they had just entered.
    if (element.id !== undefined && !(element.id in showTitleEditor.value)) {
      showTitleEditor.value[element.id] = hasSectionTitle(element.title!);
    }
  });
}, { deep: true });

const showCookMode = ref(false);

onMounted(() => {
  instructionList.value.forEach((element: RecipeStep) => {
    if (element.id !== undefined) {
      showTitleEditor.value[element.id!] = hasSectionTitle(element.title!);
    }

    if (showCookMode.value === false && element.ingredientReferences && element.ingredientReferences.length > 0) {
      showCookMode.value = true;
    }

    showTitleEditor.value = { ...showTitleEditor.value };
  });

  if (assets.value === undefined) {
    emit("update:assets", []);
  }
});

function toggleDisabled(stepIndex: number) {
  if (isEditForm.value) {
    return;
  }
  if (disabledSteps.value.includes(stepIndex)) {
    const index = disabledSteps.value.indexOf(stepIndex);
    if (index !== -1) {
      disabledSteps.value.splice(index, 1);
    }
  }
  else {
    disabledSteps.value.push(stepIndex);
  }
}

function isDone(stepIndex: number) {
  return disabledSteps.value.includes(stepIndex) && !isEditForm.value;
}

/**
 * A tap on the step's card marks it done, unless it lands on a link, a button, selected text,
 * or the step's own ingredient list (cook mode), where a tap ticks the ingredient instead
 */
function onStepClick(event: MouseEvent, stepIndex: number) {
  const target = event.target as HTMLElement | null;
  if (target?.closest("a, button, input, textarea, .v-overlay, .rp-ings")) {
    return;
  }
  if (window.getSelection()?.toString()) {
    return;
  }
  toggleDisabled(stepIndex);
}

function sectionTitleLabel(id?: string) {
  return id && showTitleEditor.value[id]
    ? i18n.t("recipe.clear-section")
    : i18n.t("recipe.add-section");
}

function onSectionTitleFocused(id: string | undefined, focused: boolean) {
  if (focused && id && autofocusSectionId.value === id) {
    autofocusSectionId.value = null;
  }
}

function toggleShowTitle(id?: string) {
  if (!id) {
    return;
  }

  const showing = showTitleEditor.value[id];
  if (showing) {
    // the button clears the section rather than just hiding it, so drop the title with it
    const step = instructionList.value.find(element => element.id === id);
    if (step) {
      step.title = "";
    }
  }
  else {
    // the field is rendered by the line below, so ask for focus and let it claim it on mount
    autofocusSectionId.value = id;
  }

  showTitleEditor.value[id] = !showing;

  const temp = { ...showTitleEditor.value };
  showTitleEditor.value = temp;
}

function onDragEnd() {
  drag.value = false;
}

// ===============================================================
// Reference Linker
const activeLinkerIndex = ref(0);
const activeRefs = ref<string[]>([]);
const activeNoteReferenceIds = ref<string[]>([]);
const activeText = ref("");
const linkedNotesSheetOpen = ref(false);
const activeStepLinkedNotes = ref<RecipeNote[]>([]);

const availableDialogNextStep = computed(() => activeLinkerIndex.value < instructionList.value.length - 1);
const activeDialogStepText = computed(() => activeText.value);
const linkableNotes = computed(() => {
  return (props.recipe.notes ?? []).filter((note): note is RecipeNote & { referenceId: string } => note.referenceId != null);
});

function openReferenceDialog(idx: number) {
  activeLinkerIndex.value = idx;
  const step = instructionList.value[idx];

  if (!step) {
    activeRefs.value = [];
    activeNoteReferenceIds.value = [];
    return;
  }

  activeText.value = step.text;
  setUsedIngredients();
  activeRefs.value = (step.ingredientReferences ?? []).map(ref => ref.referenceId ?? "");
  activeNoteReferenceIds.value = (step.noteReferences ?? [])
    .map(ref => ref.referenceId)
    .filter((ref): ref is string => ref != null);
  dialog.value = true;
}

function updateCookModeVisibility() {
  showCookMode.value = false;
  instructionList.value.forEach((element) => {
    if (showCookMode.value === false && element.ingredientReferences && element.ingredientReferences.length > 0) {
      showCookMode.value = true;
    }
  });
}

function saveDialogLinks() {
  const step = instructionList.value[activeLinkerIndex.value];

  if (!step) {
    dialog.value = false;
    return;
  }

  step.ingredientReferences = activeRefs.value.map((referenceId) => {
    return { referenceId };
  });

  step.noteReferences = activeNoteReferenceIds.value.map((referenceId) => {
    return { referenceId };
  });

  updateCookModeVisibility();
  dialog.value = false;
}

function saveAndOpenNextDialogLinks() {
  const currentStepIndex = activeLinkerIndex.value;

  if (!availableDialogNextStep.value) {
    return;
  }

  saveDialogLinks();
  nextTick(() => openReferenceDialog(currentStepIndex + 1));
}

function closeDialog() {
  dialog.value = false;
}

function setUsedIngredients() {
  const usedRefs: { [key: string]: boolean } = {};

  instructionList.value.forEach((element, idx) => {
    if (idx === activeLinkerIndex.value) return;
    element.ingredientReferences?.forEach((ref) => {
      if (ref.referenceId) usedRefs[ref.referenceId] = true;
    });
  });

  usedIngredients.value = props.recipe.recipeIngredient.filter(ing => !!ing.referenceId && ing.referenceId in usedRefs);

  unusedIngredients.value = props.recipe.recipeIngredient.filter(ing => !!ing.referenceId && !(ing.referenceId in usedRefs));
}

watch(activeRefs, () => setUsedIngredients());

function autoSetReferences() {
  extractIngredientReferences(
    props.recipe.recipeIngredient,
    activeRefs.value,
    activeText.value,
  ).forEach(ingredient => activeRefs.value.push(ingredient));
}

const noteLookup = computed(() => {
  const results: { [key: string]: string } = {};
  return (props.recipe.notes ?? []).reduce((prev, note) => {
    if (note.referenceId != null) {
      prev[note.referenceId] = note.title;
    }
    return prev;
  }, results);
});

const notesByReferenceId = computed(() => {
  const results: { [key: string]: RecipeNote } = {};
  return (props.recipe.notes ?? []).reduce((prev, note) => {
    if (note.referenceId != null) {
      prev[note.referenceId] = note;
    }
    return prev;
  }, results);
});

function linkedNotesForStep(step: RecipeStep): RecipeNote[] {
  return (step.noteReferences ?? [])
    .map(ref => ref.referenceId ? notesByReferenceId.value[ref.referenceId] : undefined)
    .filter((note): note is RecipeNote => note !== undefined);
}

function openLinkedNotesSheet(step: RecipeStep) {
  activeStepLinkedNotes.value = linkedNotesForStep(step);
  linkedNotesSheetOpen.value = activeStepLinkedNotes.value.length > 0;
}

function hasLinkedIngredients(step: RecipeStep): boolean {
  return !!step.ingredientReferences && step.ingredientReferences.length > 0;
}

function hasLinkedNotes(step: RecipeStep): boolean {
  return linkedNotesForStep(step).length > 0;
}

function hasCookModeLinkedContent(step: RecipeStep): boolean {
  return hasLinkedIngredients(step) || hasLinkedNotes(step);
}

const ingredientLookup = computed(() => {
  const results: { [key: string]: RecipeIngredient } = {};
  return props.recipe.recipeIngredient.reduce((prev, ing) => {
    if (ing.referenceId === undefined) {
      return prev;
    }
    prev[ing.referenceId] = ing;
    return prev;
  }, results);
});

// Map each ingredient's referenceId to its section title
const ingredientSectionTitles = computed(() => {
  const titleMap: { [key: string]: string } = {};
  let currentTitle = "";

  // Go through all ingredients in order
  props.recipe.recipeIngredient.forEach((ingredient) => {
    if (ingredient.referenceId === undefined) {
      return;
    }

    // If this ingredient has a title, update the current title
    if (ingredient.title) {
      currentTitle = ingredient.title;
    }

    // Assign the current title to this ingredient
    titleMap[ingredient.referenceId] = currentTitle;
  });

  return titleMap;
});

const groupedUnusedIngredients = computed((): Record<string, RecipeIngredient[]> => {
  const groups: Record<string, RecipeIngredient[]> = {};

  // Group ingredients by section title
  unusedIngredients.value.forEach((ingredient) => {
    if (ingredient.referenceId === undefined) {
      return;
    }

    // Use the section title from the mapping, or fallback to the ingredient's own title
    const title = ingredientSectionTitles.value[ingredient.referenceId] || ingredient.title || "";
    (groups[title] ||= []).push(ingredient);
  });

  return groups;
});

const groupedUsedIngredients = computed((): Record<string, RecipeIngredient[]> => {
  const groups: Record<string, RecipeIngredient[]> = {};
  usedIngredients.value.forEach((ingredient) => {
    if (ingredient.referenceId === undefined) {
      return;
    }

    // Use the section title from the mapping, or fallback to the ingredient's own title
    const title = ingredientSectionTitles.value[ingredient.referenceId] || ingredient.title || "";
    (groups[title] ||= []).push(ingredient);
  });

  return groups;
});

// ===============================================================
// Instruction Merger
const mergeHistory = ref<StepMerge[]>([]);

function mergeAbove(target: number, source: number) {
  const merge = mergeSteps(instructionList.value, target, source);
  if (merge) {
    mergeHistory.value.push(merge);
  }
}

function undoMerge(event: KeyboardEvent) {
  if (!(event.ctrlKey && event.code === "KeyZ")) {
    return;
  }

  const lastMerge = mergeHistory.value.pop();
  if (lastMerge) {
    undoStepMerge(instructionList.value, lastMerge);
  }
}

function moveTo(dest: string, source: number) {
  if (dest === "top") {
    instructionList.value.unshift(instructionList.value.splice(source, 1)[0]);
  }
  else {
    instructionList.value.push(instructionList.value.splice(source, 1)[0]);
  }
}

function insert(dest: number) {
  instructionList.value.splice(dest, 0, { id: uuid4(), text: "", title: "", ingredientReferences: [], noteReferences: [] });
}

const previewStates = ref<boolean[]>([]);

function togglePreviewState(index: number) {
  const temp = [...previewStates.value];
  temp[index] = !temp[index];
  previewStates.value = temp;
}

function toggleCollapseSection(index: number) {
  const sectionSteps: number[] = [];

  for (let i = index; i < instructionList.value.length; i++) {
    if (!(i === index) && hasSectionTitle(instructionList.value[i].title!)) {
      break;
    }
    else {
      sectionSteps.push(i);
    }
  }

  const allCollapsed = sectionSteps.every(idx => disabledSteps.value.includes(idx));

  if (allCollapsed) {
    disabledSteps.value = disabledSteps.value.filter(idx => !sectionSteps.includes(idx));
  }
  else {
    disabledSteps.value = [...disabledSteps.value, ...sectionSteps];
  }
}

const drag = ref(false);

// ===============================================================
// Image Uploader
const api = useUserApi();
const { recipeAssetPath } = useStaticRoutes();

const loadingStates = ref<{ [key: number]: boolean }>({});

async function handleImageDrop(index: number, files: File[]) {
  if (!files) {
    return;
  }

  // Check if the file is an image
  const file = files[0];
  if (!file || !file.type.startsWith("image/")) {
    return;
  }

  loadingStates.value[index] = true;

  const { data } = await api.recipes.createAsset(props.recipe.slug, {
    name: file.name,
    icon: "mdi-file-image",
    file,
    extension: file.name.split(".").pop() || "",
  });

  loadingStates.value[index] = false;

  if (!data) {
    return; // TODO: Handle error
  }

  embedAsset(index, data);
}

/**
 * Images dragged out of another browser tab carry a URL instead of a file, so the server
 * fetches the image on our behalf.
 */
async function handleImageUrlDrop(index: number, url: string) {
  loadingStates.value[index] = true;

  const { data } = await api.recipes.createAssetFromUrl(props.recipe.slug, url);

  loadingStates.value[index] = false;

  if (!data) {
    alert.error(i18n.t("recipe.failed-to-attach-image"));
    return;
  }

  embedAsset(index, data);
}

/**
 * Some pages render images from blob: urls, which resolve only inside the origin that made
 * them. Nothing can read those bytes from here, so point the user at what does work.
 */
function notifyUnsupportedDrop() {
  alert.error(i18n.t("recipe.image-drop-unsupported"));
}

function embedAsset(index: number, asset: RecipeAsset) {
  emit("update:assets", [...(assets.value ?? []), asset]);
  const assetUrl = recipeAssetPath(props.recipe.id, asset.fileName as string);
  const text = `<img src="${assetUrl}" height="100%" width="100%"/>`;
  instructionList.value[index].text += text;
}

function openImageUpload(index: number) {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = "image/*";
  input.onchange = async () => {
    if (input.files) {
      await handleImageDrop(index, Array.from(input.files));
      input.remove();
    }
  };
  input.click();
}
</script>

<style scoped>
/* ---- Heading ---- */
.rp-steps__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px 16px;
  margin-bottom: 18px;
}

.rp-steps__titles {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.rp-steps__eyebrow {
  font-size: 1.3rem;
}

.rp-steps__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.75rem;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.rp-steps__cook.v-btn {
  height: 44px;
  padding-inline: 18px 20px;
  font-weight: 800;
}

.rp-steps__item {
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
  animation-delay: calc(min(var(--i, 0), 8) * 50ms + 120ms);
}

/* ---- Section titles between steps ---- */
.rp-sec {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  width: 100%;
  margin: 26px 0 12px;
  padding: 0;
  border: 0;
  background: none;
  color: var(--sp-ink);
  text-align: start;
  cursor: pointer;
}

.list-group-item:first-child .rp-sec {
  margin-top: 4px;
}

.rp-sec__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.4rem;
  line-height: 1.2;
  letter-spacing: -0.01em;
}

.rp-sec__squiggle {
  color: var(--sp-primary);
}

.rp-sec--edit {
  cursor: default;
}

.rp-sec__field {
  width: 100%;
  max-width: 520px;
}

.rp-sec__field :deep(input) {
  font-family: var(--sp-font-display);
  font-weight: 600;
  font-size: 1.2rem;
}

/* ---- Reading: one card per step ---- */
.rp-step {
  position: relative;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 16px;
  margin-bottom: 14px;
  padding: 18px 22px 20px 16px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
  cursor: pointer;
  transition:
    opacity var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .rp-step:not(.rp-step--done):hover {
    transform: translateY(-2px);
    box-shadow: var(--sp-shadow-md);
  }
}

.rp-step__num {
  position: relative;
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border: 0;
  border-radius: 50%;
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  cursor: pointer;
  transform: rotate(-4deg);
  transition:
    transform var(--sp-dur) var(--sp-ease-pop),
    background-color var(--sp-dur) var(--sp-ease-out);
}

.rp-step__num:active {
  transform: rotate(-4deg) scale(var(--sp-press-scale));
}

.rp-step__digit {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 650;
  font-size: 1.75rem;
  line-height: 1;
  letter-spacing: -0.03em;
  transition:
    opacity var(--sp-dur-fast) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-pop);
}

.rp-step__tick {
  position: absolute;
  inset: 13px;
  overflow: visible;
  opacity: 0;
}

.rp-step__tick path {
  fill: none;
  stroke: rgb(var(--v-theme-on-secondary));
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
}

.rp-step__body {
  min-width: 0;
  padding-top: 2px;
}

.rp-step__head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 12px;
  min-height: 26px;
}

.rp-step__eyebrow {
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.3rem;
  line-height: 1;
  color: var(--sp-primary);
  transform: rotate(-2deg);
}

.rp-step__summary {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
  line-height: 1.3;
}

.rp-step__aside {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-left: auto;
}

.rp-step__time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-caramel-soft);
  color: color-mix(in srgb, var(--sp-accent) var(--sp-ink-mix), var(--sp-ink));
  font-weight: 800;
  font-size: 0.875rem;
}

.rp-step__time :deep(.text-body-2) {
  font-size: inherit;
  line-height: 1.5;
}

.rp-step__notes.v-btn {
  font-weight: 800;
}

.rp-step__content {
  margin-top: 6px;
}

.rp-step__text {
  max-width: 68ch;
  font-size: 1.09rem;
  line-height: 1.7;
  color: var(--sp-ink);
}

.rp-step__text :deep(p + p) {
  margin-top: 0.8em;
}

.rp-step__text :deep(ul),
.rp-step__text :deep(ol) {
  padding-left: 1.4em;
  margin: 0.5em 0;
}

.rp-step__text :deep(ul > li) {
  display: list-item;
  list-style-type: disc;
}

.rp-step__text :deep(ol > li) {
  display: list-item;
}

.rp-step__text :deep(img) {
  max-width: 100%;
  height: auto;
  margin-top: 10px;
  border-radius: var(--sp-radius-md);
}

/* Done: the step steps back, its number becomes a drawn tick, its text folds to one line */
.rp-step--done {
  opacity: 0.62;
  box-shadow: none;
  background: color-mix(in srgb, var(--sp-surface) 55%, transparent);
}

.rp-step--done .rp-step__num {
  background: var(--sp-secondary);
  transform: rotate(3deg) scale(0.92);
}

.rp-step--done .rp-step__digit {
  opacity: 0;
  transform: scale(0.4);
}

.rp-step--done .rp-step__tick {
  opacity: 1;
}

.rp-step--done .rp-step__tick path {
  animation: sp-draw 360ms var(--sp-ease-out) 80ms both;
}

.rp-step--done .rp-step__text {
  display: -webkit-box;
  -webkit-line-clamp: 1;
  line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.rp-step--done .rp-step__text :deep(img) {
  display: none;
}

/* Linked ingredients and notes, shown beside a step in cook mode */
.rp-step__linked {
  display: grid;
  gap: 12px;
  margin: 4px 0 14px;
  padding: 10px 14px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.rp-step__linked-note-title {
  font-size: 1.35rem;
}

/* Cook mode: everything a size up */
.rp-step--cook {
  gap: 20px;
  padding: 22px 26px 24px 20px;
}

.rp-step--cook .rp-step__num {
  width: 64px;
  height: 64px;
}

.rp-step--cook .rp-step__digit {
  font-size: 2.15rem;
}

.rp-step--cook .rp-step__tick {
  inset: 16px;
}

.rp-step--cook .rp-step__text {
  font-size: 1.3rem;
  line-height: 1.65;
}

@container rp (min-width: 860px) {
  .rp-step--cook .rp-step__content:has(.rp-step__linked) {
    display: grid;
    grid-template-columns: minmax(240px, 2fr) minmax(0, 3fr);
    gap: 24px;
    align-items: start;
  }

  .rp-step--cook .rp-step__linked {
    margin: 0;
  }
}

/* Phones: the number sits beside the eyebrow and the text gets the card's full width */
@media (max-width: 599.98px) {
  .rp-step {
    grid-template-columns: auto minmax(0, 1fr);
    gap: 0 12px;
    padding: 14px 16px 16px;
  }

  .rp-step__body {
    display: contents;
  }

  .rp-step__head {
    align-self: center;
  }

  .rp-step__content {
    grid-column: 1 / -1;
    margin-top: 10px;
  }

  .rp-step__num {
    width: 44px;
    height: 44px;
  }

  .rp-step__digit {
    font-size: 1.45rem;
  }

  .rp-step__tick {
    inset: 11px;
  }

  .rp-step__text {
    font-size: 1.03rem;
    line-height: 1.65;
  }

  .rp-step--cook .rp-step__num {
    width: 52px;
    height: 52px;
  }

  .rp-step--cook .rp-step__text {
    font-size: 1.18rem;
  }
}

/* ---- Editing a step ---- */
.rp-step-edit {
  margin-bottom: 12px;
  padding: 10px 12px 14px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  border: 1px solid var(--sp-line);
}

.rp-step-edit__head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.rp-step-edit__handle {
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
  .rp-step-edit__handle:hover {
    background: color-mix(in srgb, var(--sp-ink) 6%, transparent);
    color: var(--sp-ink);
  }
}

.rp-step-edit__num {
  display: grid;
  place-items: center;
  flex: none;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  font-family: var(--sp-font-display);
  font-weight: 650;
  font-size: 1.1rem;
}

.rp-step-edit__summary {
  flex: 1;
  min-width: 0;
}

.rp-step-edit__summary :deep(.v-field) {
  background: var(--sp-surface);
}

.rp-step-edit__summary :deep(input) {
  font-family: var(--sp-font-display);
  font-weight: 600;
  font-size: 1.05rem;
}

.rp-step-edit__actions {
  flex: none;
}

.rp-step-edit__body {
  margin-top: 10px;
}

.rp-step-edit__body :deep(.v-field) {
  background: var(--sp-surface);
}

.rp-step-edit__links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 6px 0 10px;
  padding: 0;
  list-style: none;
}

.rp-step-edit__link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-secondary-soft);
  color: var(--sp-secondary-ink);
  font-weight: 700;
  font-size: 0.875rem;
}

.rp-step-edit__link--note {
  background: var(--sp-caramel-soft);
  color: var(--sp-ink);
}

.rp-step-edit__link :deep(.ingredient-link-label) {
  font-size: inherit;
}

.rp-step-edit__time {
  max-width: 260px;
}

@media (max-width: 599.98px) {
  .rp-step-edit {
    padding: 8px 8px 12px;
  }

  .rp-step-edit__num {
    display: none;
  }
}

/* ---- Link ingredients dialog ---- */
.rp-link {
  padding: 4px 20px 8px;
}

.rp-link__step {
  margin: 0 0 8px;
  padding: 12px 16px;
  max-height: 32dvh;
  overflow-y: auto;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  border-left: 4px solid var(--sp-primary);
  font-size: 0.9375rem;
  line-height: 1.55;
}

.rp-link__heading {
  margin: 18px 0 4px;
  font-size: 1.15rem;
}

.rp-link__label {
  margin: 10px 0 2px;
  font-weight: 800;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.rp-link__group {
  margin: 8px 0 0 8px;
  font-family: var(--sp-font-display);
  font-weight: 600;
}

.rp-link__option {
  margin-left: 4px;
}

.rp-link__empty {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.rp-link__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  width: 100%;
}

.rp-link__cancel {
  margin-right: auto;
}

/* ---- Linked notes sheet ---- */
.rp-sheet-note__title {
  font-size: 1.45rem;
}

.rp-sheet-note__text {
  font-size: 1rem;
  line-height: 1.6;
}

/* ---- Drag and drop ---- */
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

.v-text-field :deep(input) {
  font-size: 1.05rem;
}

/* The step duration field keeps the body size */
.rp-step-edit__time :deep(input) {
  font-size: 1rem;
}
</style>
