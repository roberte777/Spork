<template>
  <!-- Editing: one card per note, inside the editor's Notes section -->
  <div
    v-if="edit"
    class="rp-notes-edit"
  >
    <div
      v-for="(note, index) in model"
      :id="'note' + index"
      :key="note.referenceId ?? 'note' + index"
      class="rp-note-edit"
    >
      <div class="rp-note-edit__head">
        <v-text-field
          v-model="model[index]['title']"
          :label="$t('recipe.title')"
          hide-details
          density="comfortable"
        />
        <v-btn
          icon
          variant="text"
          color="error"
          :aria-label="$t('recipe-page.delete-note')"
          @click="removeByIndex(index)"
        >
          <v-icon :icon="$globals.icons.delete" />
        </v-btn>
      </div>
      <v-textarea
        v-model="model[index]['text']"
        class="mt-3"
        auto-grow
        rows="2"
        hide-details
        :label="$t('recipe.note')"
      />
    </div>

    <div class="rp-notes-edit__add">
      <v-btn
        color="secondary"
        variant="tonal"
        :prepend-icon="$globals.icons.createAlt"
        @click="addNote"
      >
        {{ $t("recipe-page.add-note") }}
      </v-btn>
    </div>
  </div>

  <!-- Reading: sticky notes -->
  <section
    v-else-if="model.length > 0"
    class="rp-notes"
  >
    <span class="sp-eyebrow rp-notes__eyebrow">{{ $t("recipe-page.good-to-know") }}</span>
    <h2 class="rp-notes__title">
      {{ $t("recipe.notes") }}
    </h2>
    <div class="rp-notes__grid">
      <div
        v-for="(note, index) in model"
        :id="'note' + index"
        :key="note.referenceId ?? 'note' + index"
        v-reveal="index"
        class="rp-note-wrap"
      >
        <article class="rp-note">
          <span
            class="rp-note__tape"
            aria-hidden="true"
          />
          <h3
            v-if="note.title"
            class="rp-note__title"
          >
            {{ note.title }}
          </h3>
          <SafeMarkdown
            class="rp-note__text"
            :source="note.text"
          />
        </article>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { uuid4 } from "~/composables/use-utils";
import type { RecipeNote } from "~/lib/api/types/recipe";

const model = defineModel<RecipeNote[]>({ default: () => [] });

defineProps({
  edit: {
    type: Boolean,
    default: true,
  },
});

function addNote() {
  model.value = [...model.value, { title: "", text: "", referenceId: uuid4() }];
}

function removeByIndex(index: number) {
  const newNotes = [...model.value];
  newNotes.splice(index, 1);
  model.value = newNotes;
}
</script>

<style scoped>
/* ---- Sticky notes ---- */
.rp-notes {
  margin-top: 40px;
}

.rp-notes__eyebrow {
  font-size: 1.3rem;
}

.rp-notes__title {
  margin: 0 0 18px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.75rem;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.rp-notes__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 26px 22px;
  padding: 6px 4px 0;
}

.rp-note {
  --rp-note-tilt: -1.4deg;
  position: relative;
  padding: 22px 20px 20px;
  border-radius: 4px 4px 18px 4px;
  background: var(--sp-caramel-soft);
  color: var(--sp-ink);
  box-shadow:
    0 1px 1px rgba(var(--sp-shadow-rgb), 0.06),
    0 12px 22px -14px rgba(var(--sp-shadow-rgb), 0.35);
  transform: rotate(var(--rp-note-tilt));
  transition: transform var(--sp-dur) var(--sp-ease-pop);
}

.rp-note-wrap:nth-child(even) .rp-note {
  --rp-note-tilt: 1.1deg;
  background: color-mix(in srgb, var(--sp-caramel-soft) 55%, var(--sp-primary-soft));
}

.rp-note-wrap:nth-child(3n) .rp-note {
  --rp-note-tilt: -0.6deg;
  background: color-mix(in srgb, var(--sp-caramel-soft) 50%, var(--sp-secondary-soft));
}

@media (hover: hover) {
  .rp-note:hover {
    transform: rotate(0deg) translateY(-2px);
  }
}

.rp-note__tape {
  position: absolute;
  top: -11px;
  left: 50%;
  width: 78px;
  height: 22px;
  margin-left: -39px;
  background: color-mix(in srgb, var(--sp-cream) 68%, transparent);
  border-inline: 2px dotted color-mix(in srgb, var(--sp-ink) 8%, transparent);
  box-shadow: 0 1px 2px rgba(var(--sp-shadow-rgb), 0.1);
  transform: rotate(-3deg);
}

.rp-note-wrap:nth-child(even) .rp-note__tape {
  transform: rotate(4deg);
}

.rp-note__title {
  margin: 0 0 6px;
  font-family: var(--sp-font-hand);
  font-weight: 700;
  font-size: 1.6rem;
  line-height: 1.1;
  letter-spacing: 0;
}

.rp-note__text {
  font-size: 1rem;
  line-height: 1.6;
}

.rp-note__text :deep(p + p) {
  margin-top: 0.6em;
}

@media (prefers-reduced-motion: reduce) {
  .rp-note,
  .rp-note:hover {
    transform: rotate(var(--rp-note-tilt));
  }
}

/* ---- Editing ---- */
.rp-notes-edit {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.rp-note-edit {
  padding: 12px 12px 14px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  border: 1px solid var(--sp-line);
}

.rp-note-edit :deep(.v-field) {
  background: var(--sp-surface);
}

.rp-note-edit__head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.rp-notes-edit__add {
  display: flex;
  justify-content: flex-end;
}
</style>
