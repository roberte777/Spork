<template>
  <div
    class="sp-page-title mt-4"
    :class="{ 'sp-page-title--start': align === 'start' }"
  >
    <section class="sp-page-title__head">
      <div
        v-if="$slots.header"
        class="sp-page-title__art"
      >
        <slot name="header" />
      </div>
      <span
        v-if="eyebrow"
        class="sp-eyebrow sp-page-title__eyebrow"
      >{{ eyebrow }}</span>
      <h2 class="sp-page-title__title">
        <slot name="title">
          {{ title }}
        </slot>
      </h2>
      <BaseSquiggle
        v-if="squiggle"
        class="sp-page-title__squiggle"
        :width="squiggleWidth"
      />
      <p
        v-if="$slots.default"
        class="sp-page-title__subtitle"
      >
        <slot />
      </p>
    </section>
    <section
      v-if="$slots.content"
      class="d-flex"
    >
      <slot name="content" />
    </section>
    <hr
      v-if="divider"
      class="sp-rule-dashed my-5"
    >
  </div>
</template>

<script setup lang="ts">
/**
 * A page heading: optional art (header slot), a handwritten eyebrow, the title in the display
 * face with the squiggle drawing itself in underneath, and a short description (default slot).
 */
withDefaults(defineProps<{
  divider?: boolean;
  /** Handwritten label above the title, e.g. "this week" */
  eyebrow?: string;
  title?: string;
  squiggle?: boolean;
  squiggleWidth?: number;
  /** "start" lines everything up on the left, for pages whose content is a list or grid */
  align?: "center" | "start";
}>(), {
  divider: false,
  eyebrow: "",
  title: "",
  squiggle: true,
  squiggleWidth: 112,
  align: "center",
});
</script>

<style scoped>
.sp-page-title__head {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.sp-page-title--start .sp-page-title__head {
  align-items: flex-start;
  text-align: start;
}

.sp-page-title--start .sp-page-title__art {
  justify-content: flex-start;
}

.sp-page-title__art {
  position: relative;
  isolation: isolate;
  display: flex;
  justify-content: center;
  width: 100%;
  margin-bottom: 10px;
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

/* A soft blob behind page illustrations */
.sp-page-title__art:has(> .v-img, > img)::before {
  content: "";
  position: absolute;
  left: 50%;
  top: 50%;
  width: 128px;
  height: 112px;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  background: var(--sp-primary-soft);
  opacity: 0.75;
  transform: translate(-50%, -46%) rotate(-6deg);
  z-index: -1;
}

.sp-page-title__eyebrow {
  margin-bottom: 2px;
}

.sp-page-title__title {
  /* No browser heading margin: eyebrow, title and squiggle read as one group */
  margin: 0 0 4px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.6rem, 1.2rem + 1.4vw, 2.1rem);
  letter-spacing: -0.02em;
  line-height: 1.12;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sp-page-title__squiggle {
  margin-top: -2px;
  color: var(--sp-primary);
}

.sp-page-title__subtitle {
  max-width: 60ch;
  margin-top: 10px;
  font-size: 1rem;
  line-height: 1.55;
  color: var(--sp-ink-muted);
}
</style>
