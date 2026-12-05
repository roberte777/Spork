<template>
  <section
    class="sl-section"
    :class="{ 'sl-section--bag': bag, 'sl-section--closed': !open }"
  >
    <div class="sl-section__head">
      <button
        type="button"
        class="sl-section__toggle"
        :aria-expanded="open"
        @click="open = !open"
      >
        <span
          v-if="bag"
          class="sp-icon-tile sp-icon-tile--matcha sl-section__tile"
          aria-hidden="true"
        >
          <BaseDoodle
            name="tote"
            :size="24"
            tint="none"
          />
        </span>
        <span
          v-else
          class="sl-section__label"
          :class="{ 'sl-section__label--plain': !color }"
        >
          <span
            class="sl-section__dot"
            :style="color ? { background: color } : undefined"
            aria-hidden="true"
          />
          {{ title }}
        </span>
        <span
          v-if="bag"
          class="sl-section__bag-title"
        >{{ title }}</span>
        <span class="sl-section__count">{{ count }}</span>
        <v-icon
          class="sl-section__chevron"
          :icon="$globals.icons.chevronDown"
          size="20"
        />
      </button>
      <div
        v-if="$slots.actions"
        class="sl-section__actions"
      >
        <slot name="actions" />
      </div>
    </div>
    <Transition name="sl-fold">
      <div
        v-show="open"
        class="sl-section__body"
      >
        <slot />
      </div>
    </Transition>
  </section>
</template>

<script setup lang="ts">
/**
 * A group on the shopping list: one label's items (with the label's colour as a dot), or the
 * "in the bag" group of ticked items. Both fold away from their header.
 */
withDefaults(defineProps<{
  title: string;
  count: number;
  /** The label's colour */
  color?: string | null;
  /** The ticked-off items group */
  bag?: boolean;
}>(), {
  color: null,
  bag: false,
});

const open = defineModel<boolean>("open", { default: true });
</script>

<style scoped>
.sl-section {
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-lg);
  box-shadow: var(--sp-shadow-sm);
}

.sl-section--bag {
  background: color-mix(in srgb, var(--sp-surface) 60%, transparent);
  border-style: dashed;
  border-width: 2px;
  border-color: var(--sp-line-strong);
  box-shadow: none;
}

.sl-section__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  padding: 6px 8px 6px 6px;
}

.sl-section__toggle {
  flex: 1 1 auto;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  min-height: 44px;
  padding: 4px 8px;
  border: 0;
  border-radius: var(--sp-radius-md);
  background: transparent;
  color: var(--sp-ink);
  font: inherit;
  text-align: start;
  cursor: pointer;
}

.sl-section__toggle:focus-visible {
  outline: none;
  box-shadow: var(--sp-focus-ring);
}

@media (hover: hover) {
  .sl-section__toggle:hover .sl-section__chevron {
    color: var(--sp-primary);
  }
}

.sl-section__label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  padding: 4px 14px 4px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-weight: 800;
  font-size: 0.9375rem;
  line-height: 1.3;
  transform: rotate(-1deg);
  box-shadow:
    0 0 0 2px var(--sp-surface),
    var(--sp-shadow-xs);
}

.sl-section__dot {
  flex: none;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--sp-ink-faint);
  box-shadow: inset 0 0 0 1.5px rgba(var(--sp-shadow-rgb), 0.18);
}

.sl-section__label--plain {
  color: var(--sp-ink-muted);
}

.sl-section__tile {
  width: 36px;
  height: 36px;
  border-radius: 12px;
}

.sl-section__bag-title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.1rem;
}

.sl-section__count {
  display: inline-grid;
  place-items: center;
  min-width: 24px;
  height: 24px;
  padding: 0 7px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  color: var(--sp-ink-muted);
  font-size: 0.8125rem;
  font-weight: 800;
}

.sl-section__chevron {
  margin-inline-start: auto;
  color: var(--sp-ink-muted);
  transition:
    transform var(--sp-dur) var(--sp-ease-pop),
    color var(--sp-dur-fast) var(--sp-ease-out);
}

.sl-section--closed .sl-section__chevron {
  transform: rotate(-90deg);
}

.sl-section__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 2px;
}

.sl-section__body {
  padding: 0 6px 6px;
}

.sl-fold-enter-active {
  animation: sp-rise-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-fold-leave-active {
  transition: opacity var(--sp-dur-fast) var(--sp-ease-out);
}

.sl-fold-leave-to {
  opacity: 0;
}
</style>
