<template>
  <div class="sp-cform">
    <header class="sp-cform__head">
      <h2 class="sp-cform__title">
        {{ title }}
      </h2>
      <p
        v-if="lead"
        class="sp-cform__lead"
      >
        {{ lead }}
      </p>
      <div
        v-if="$slots.notes"
        class="sp-cform__notes"
      >
        <slot name="notes" />
      </div>
    </header>

    <div
      v-if="$slots.default"
      class="sp-cform__fields"
    >
      <slot />
    </div>

    <fieldset
      v-if="$slots.options"
      class="sp-cform__options"
    >
      <legend class="sp-cform__legend">
        {{ optionsTitle || $t("recipe.create-options") }}
      </legend>
      <div class="sp-cform__option-grid">
        <slot name="options" />
      </div>
    </fieldset>

    <div
      v-if="$slots.actions"
      class="sp-cform__actions"
    >
      <slot name="actions" />
    </div>

    <nav
      v-if="$slots.links"
      class="sp-cform__links"
      :aria-label="$t('recipe.create-other-ways')"
    >
      <slot name="links" />
    </nav>

    <slot name="after" />
  </div>
</template>

<script setup lang="ts">
/**
 * The shared layout of the create and import forms: a title and one short lead line, the fields,
 * the options as a group of labelled switches, the main action, and quiet links to other methods.
 *
 *   <RecipeCreateForm :title="…" :lead="…">
 *     <v-text-field … />
 *     <template #options><RecipeCreateOption v-model="x" :label="…" :hint="…" /></template>
 *     <template #actions><BaseButton … /></template>
 *     <template #links><NuxtLink …>…</NuxtLink></template>
 *   </RecipeCreateForm>
 */
defineProps<{
  title: string;
  lead?: string;
  /** Heading above the options; "Options" by default */
  optionsTitle?: string;
}>();
</script>

<style scoped>
.sp-cform {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding: 4px 8px 6px;
}

@media (min-width: 600px) {
  .sp-cform {
    padding: 4px 14px 8px;
  }
}

.sp-cform__head {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-right: 64px;
}

.sp-cform__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.5rem;
  line-height: 1.2;
  letter-spacing: -0.01em;
}

.sp-cform__lead {
  max-width: 60ch;
  font-size: 1.0625rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
}

.sp-cform__notes {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-width: 62ch;
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
}

.sp-cform__fields {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* Options: a quiet inset panel of switches, two columns when there is room */
.sp-cform__options {
  margin: 0;
  padding: 14px 16px 10px;
  border: 0;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

/* An "off" switch track on the foam panel: give it the card's surface so it stands out */
.sp-cform__options :deep(.v-switch--inset .v-selection-control:not(.v-selection-control--dirty) .v-switch__track) {
  background: var(--sp-surface);
}

.sp-cform__legend {
  float: left;
  width: 100%;
  margin-bottom: 4px;
  padding: 0;
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-cform__option-grid {
  clear: both;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 2px 24px;
}

@media (min-width: 760px) {
  .sp-cform__option-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.sp-cform__actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 16px;
}

/* The main action: full width on phones, a comfortable pill on wider screens */
.sp-cform__actions :deep(.v-btn) {
  min-width: 200px;
  height: 48px;
}

@media (max-width: 599.98px) {
  .sp-cform__actions :deep(.v-btn) {
    width: 100%;
  }
}

.sp-cform__links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 18px;
  padding-top: 14px;
  border-top: 2px dashed var(--sp-line);
}

.sp-cform__links :deep(a) {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 32px;
  font-size: 0.9375rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
  text-decoration: none;
  transition: color var(--sp-dur-fast) var(--sp-ease-out);
}

.sp-cform__links :deep(a:hover),
.sp-cform__links :deep(a:focus-visible) {
  color: var(--sp-primary);
}

.sp-cform__links :deep(a .v-icon) {
  transition: transform var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sp-cform__links :deep(a:hover .v-icon) {
    transform: translateX(3px);
  }
}
</style>
