<template>
  <section
    class="sp-set"
    :class="{ 'sp-set--flush': flush }"
    :aria-labelledby="hasHeading ? headingId : undefined"
  >
    <header
      v-if="hasHeading"
      class="sp-set__head"
    >
      <span
        v-if="icon"
        class="sp-icon-tile sp-set__icon"
        :class="tint ? `sp-icon-tile--${tint}` : undefined"
      >
        <v-icon
          :icon="icon"
          size="20"
        />
      </span>
      <div class="sp-set__heading">
        <component
          :is="`h${level}`"
          :id="headingId"
          class="sp-set__title"
        >
          <slot name="title">
            {{ title }}
          </slot>
        </component>
        <p
          v-if="description || $slots.description"
          class="sp-set__desc"
        >
          <slot name="description">
            {{ description }}
          </slot>
        </p>
      </div>
      <div
        v-if="$slots.aside"
        class="sp-set__aside"
      >
        <slot name="aside" />
      </div>
    </header>
    <div class="sp-set__body">
      <slot />
    </div>
    <footer
      v-if="$slots.actions"
      class="sp-set__actions"
      :class="{ 'sp-set__actions--sticky': stickyActions }"
    >
      <slot name="actions" />
    </footer>
  </section>
</template>

<script setup lang="ts">
/**
 * A back-office section: a paper card with an icon tile, a heading and a one-line description,
 * a body, and an optional footer for the section's actions. On phones a sticky footer stays in
 * reach while the section is on screen.
 */
type Tint = "blush" | "matcha" | "caramel" | "lavender" | "foam";

const props = withDefaults(defineProps<{
  title?: string;
  description?: string;
  icon?: string;
  /** Colour of the icon tile; blush when not given */
  tint?: Tint | "";
  /** Heading level; the page title is h1, so sections default to h2 */
  level?: 2 | 3 | 4;
  /** Body without padding, for tables and lists that run edge to edge */
  flush?: boolean;
  /** Keep the actions footer in reach on phones */
  stickyActions?: boolean;
}>(), {
  title: "",
  description: "",
  icon: "",
  tint: "",
  level: 2,
  flush: false,
  stickyActions: false,
});

const slots = useSlots();
const headingId = useId();
const hasHeading = computed(() => !!props.title || !!slots.title);
</script>

<style scoped>
.sp-set {
  position: relative;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-lg);
  box-shadow: var(--sp-shadow-sm);
}

.sp-set + .sp-set {
  margin-top: 20px;
}

.sp-set__head {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 20px 22px 4px;
}

.sp-set__icon {
  margin-top: 2px;
}

.sp-set__heading {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-set__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.25rem;
  line-height: 1.25;
  letter-spacing: -0.01em;
  margin: 0;
}

.sp-set__desc {
  margin-top: 4px;
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
}

.sp-set__aside {
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
}

.sp-set__body {
  padding: 12px 22px 20px;
}

.sp-set--flush .sp-set__body {
  padding: 12px 0 0;
}

.sp-set__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding: 14px 22px 18px;
  border-top: 2px dashed var(--sp-line);
}

@media (max-width: 599.98px) {
  /* Phones: icon and title share a line, the description runs the full width below */
  .sp-set__head {
    display: grid;
    grid-template-columns: auto 1fr auto;
    align-items: center;
    column-gap: 12px;
    padding: 16px 16px 2px;
  }

  .sp-set__heading {
    display: contents;
  }

  .sp-set__icon {
    width: 34px;
    height: 34px;
    border-radius: 12px;
    margin-top: 0;
  }

  .sp-set__title {
    font-size: 1.15rem;
  }

  .sp-set__desc {
    grid-column: 1 / -1;
    margin-top: 8px;
  }

  .sp-set__aside {
    grid-row: 1;
    grid-column: 3;
  }

  .sp-set__body {
    padding: 10px 16px 16px;
  }

  .sp-set__actions {
    padding: 12px 16px 16px;
  }

  .sp-set__actions :deep(.v-btn) {
    flex: 1 1 auto;
  }
}

/* On phones the footer floats above the tab bar while the section is on screen */
@media (max-width: 959.98px) {
  .sp-set__actions--sticky {
    position: sticky;
    bottom: calc(var(--sp-bottom-inset) + 10px);
    z-index: 2;
    margin: 0 10px 10px;
    padding: 10px;
    border: 1px solid var(--sp-line);
    border-radius: var(--sp-radius-pill);
    background: var(--sp-glass);
    backdrop-filter: blur(14px) saturate(1.3);
    -webkit-backdrop-filter: blur(14px) saturate(1.3);
    box-shadow: var(--sp-shadow-md);
  }
}
</style>

<style>
/* Phones: focusing or jumping to a field keeps it clear of a floating save bar and the tab bar */
@media (max-width: 959.98px) {
  html:has(.sp-set__actions--sticky) {
    scroll-padding-bottom: calc(var(--sp-bottom-inset) + 84px);
  }
}
</style>
