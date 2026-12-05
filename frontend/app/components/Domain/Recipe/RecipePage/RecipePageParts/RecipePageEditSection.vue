<template>
  <section
    class="rp-edit-section sp-paper"
    :aria-labelledby="headingId"
  >
    <header class="rp-edit-section__head">
      <span
        class="sp-icon-tile"
        :class="tint === 'blush' ? '' : `sp-icon-tile--${tint}`"
      >
        <v-icon
          :icon="icon"
          size="20"
        />
      </span>
      <div class="rp-edit-section__titles">
        <h2
          :id="headingId"
          class="rp-edit-section__title"
        >
          {{ title }}
        </h2>
        <p
          v-if="hint"
          class="rp-edit-section__hint"
        >
          {{ hint }}
        </p>
      </div>
    </header>
    <div class="rp-edit-section__body">
      <slot />
    </div>
  </section>
</template>

<script setup lang="ts">
/** One section of the recipe editor: a paper card with an icon, a heading and a short hint. */
withDefaults(defineProps<{
  title: string;
  icon: string;
  hint?: string;
  tint?: "blush" | "matcha" | "caramel" | "lavender" | "foam";
}>(), {
  hint: "",
  tint: "blush",
});

const headingId = useId();
</script>

<style scoped>
.rp-edit-section {
  padding: 22px 24px 24px;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

@media (max-width: 599.98px) {
  .rp-edit-section {
    padding: 18px 16px 20px;
    border-radius: var(--sp-radius-lg);
  }
}

.rp-edit-section__head {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding-bottom: 16px;
  margin-bottom: 18px;
  border-bottom: 2px dashed var(--sp-line);
}

.rp-edit-section__titles {
  min-width: 0;
}

.rp-edit-section__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.4rem;
  line-height: 1.2;
  letter-spacing: -0.01em;
}

.rp-edit-section__hint {
  margin-top: 2px;
  font-size: 0.9375rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}
</style>
