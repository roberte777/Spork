<template>
  <div
    class="mp-servings"
    :class="{ 'mp-servings--large': large }"
    role="group"
    :aria-label="$t('recipe.servings')"
  >
    <button
      type="button"
      class="mp-servings__btn"
      :disabled="yieldQuantity <= 1"
      :aria-label="$t('meal-plan.fewer-servings', { name })"
      @click="step(-1)"
    >
      <v-icon
        :icon="$globals.icons.minus"
        :size="large ? 18 : 16"
      />
    </button>
    <span class="mp-servings__value">
      <input
        v-if="editing"
        ref="inputRef"
        v-model="draft"
        class="mp-servings__input"
        type="text"
        inputmode="decimal"
        enterkeyhint="done"
        autocomplete="off"
        :aria-label="$t('meal-plan.servings-input-label', { name })"
        @keydown.enter.prevent.stop="commit(true)"
        @keydown.esc.prevent.stop="cancel"
        @blur="commit(false)"
      >
      <button
        v-else
        ref="valueRef"
        type="button"
        class="mp-servings__type"
        :aria-label="$t('meal-plan.servings-edit-label', { count: plainAmount, name })"
        @click="startEdit"
      >
        <SafeInlineHtml
          :key="yieldQuantity"
          class="mp-servings__num"
          :html="yieldDisplay"
        />
        <span class="mp-servings__unit">{{ $t("meal-plan.servings-unit", yieldQuantity === 1 ? 1 : 2) }}</span>
      </button>
      <span
        class="d-sr-only"
        aria-live="polite"
      >{{ $t("meal-plan.servings-edit-label", { count: plainAmount, name }) }}</span>
    </span>
    <button
      v-if="editing"
      type="button"
      class="mp-servings__btn"
      :aria-label="$t('recipe.reset-servings-count')"
      :title="$t('recipe.reset-servings-count')"
      @pointerdown.prevent
      @mousedown.prevent
      @click="reset"
    >
      <v-icon
        :icon="$globals.icons.undo"
        :size="large ? 18 : 16"
      />
    </button>
    <button
      type="button"
      class="mp-servings__btn"
      :aria-label="$t('meal-plan.more-servings', { name })"
      @click="step(1)"
    >
      <v-icon
        :icon="$globals.icons.createAlt"
        :size="large ? 18 : 16"
      />
    </button>
  </div>
</template>

<script setup lang="ts">
/**
 * A quiet inline stepper for how many servings a planned recipe makes. The model is the recipe
 * scale; the stepper shows and steps the servings it works out to, and the number ticks over with a
 * small bounce when it changes. Tapping the number lets you type an exact amount (2.5, 1 1/2):
 * Enter or leaving the field keeps it, Escape puts the old amount back.
 */
import { calculateScaleFromYield, useScaledAmount } from "~/composables/recipes/use-scaled-amount";

const props = withDefaults(defineProps<{
  /** Servings the recipe makes at scale 1 */
  recipeServings: number;
  /** Recipe name, for the buttons' accessible names */
  name?: string;
  /** Bigger buttons, for dialogs */
  large?: boolean;
}>(), {
  name: "",
  large: false,
});

const scale = defineModel<number>({ required: true });

const servings = computed(() => props.recipeServings || 1);
const amount = computed(() => useScaledAmount(servings.value, scale.value));
const yieldQuantity = computed(() => amount.value.scaledAmount);
const yieldDisplay = computed(() => amount.value.scaledAmountDisplay || "0");
const plainAmount = computed(() => formatPlain(yieldQuantity.value));

function setServings(value: number | null) {
  if (value === null) return;
  const newScale = calculateScaleFromYield(value, servings.value);
  if (newScale !== null) {
    scale.value = newScale;
  }
}

function step(delta: number) {
  // step to the next whole serving, so 1½ goes to 2 or 1 rather than 2½ or ½
  const current = yieldQuantity.value;
  setServings(delta > 0 ? Math.floor(current) + 1 : Math.ceil(current) - 1);
}

// ---- Typing an exact amount ----
const editing = ref(false);
const draft = ref("");
const inputRef = ref<HTMLInputElement | null>(null);
const valueRef = ref<HTMLButtonElement | null>(null);

async function startEdit() {
  draft.value = plainAmount.value;
  editing.value = true;
  await nextTick();
  inputRef.value?.focus();
  inputRef.value?.select();
}

function finish(refocus: boolean) {
  editing.value = false;
  if (refocus) {
    nextTick(() => valueRef.value?.focus());
  }
}

function commit(refocus: boolean) {
  if (!editing.value) return;
  setServings(parseServings(draft.value));
  finish(refocus);
}

function cancel() {
  if (!editing.value) return;
  finish(true);
}

function reset() {
  scale.value = 1;
  finish(true);
}
</script>

<script lang="ts">
/** A number without trailing zeros, for the input and accessible names (2.5, not 2.500) */
function formatPlain(value: number) {
  return String(Number(value.toFixed(3)));
}

/**
 * Reads a typed amount of servings: "3", "2.5", "2,5", "1/2" or "1 1/2". Returns null when it
 * isn't a number.
 */
export function parseServings(text: string): number | null {
  const value = text.trim().replace(",", ".");
  if (!value) return null;

  const mixed = value.match(/^(\d+)\s+(\d+)\/(\d+)$/);
  if (mixed) {
    const [, whole, num, den] = mixed.map(Number) as [number, number, number, number];
    return den ? whole + num / den : null;
  }

  const fraction = value.match(/^(\d+)\/(\d+)$/);
  if (fraction) {
    const [, num, den] = fraction.map(Number) as [number, number, number];
    return den ? num / den : null;
  }

  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}
</script>

<style scoped>
.mp-servings {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  color: var(--sp-ink);
  font-size: 0.875rem;
  line-height: 1;
}

.mp-servings__btn {
  position: relative;
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--sp-ink-muted);
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    background-color var(--sp-dur-fast) var(--sp-ease-out),
    color var(--sp-dur-fast) var(--sp-ease-out);
}

/* a finger-sized tap target around the small circle */
.mp-servings__btn::before {
  content: "";
  position: absolute;
  inset: -9px;
}

.mp-servings__btn:not(:disabled):active {
  transform: scale(0.86);
}

@media (hover: hover) {
  .mp-servings__btn:not(:disabled):hover {
    background: var(--sp-surface);
    color: var(--sp-primary);
  }
}

.mp-servings__btn:disabled {
  opacity: 0.38;
  cursor: default;
}

.mp-servings__value {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0 2px;
  white-space: nowrap;
}

.mp-servings__type {
  display: inline-flex;
  align-items: baseline;
  gap: 3px;
  padding: 3px 6px;
  border: 0;
  border-radius: var(--sp-radius-pill);
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: text;
  text-decoration: underline dotted color-mix(in srgb, currentColor 35%, transparent);
  text-underline-offset: 4px;
  transition: background-color var(--sp-dur-fast) var(--sp-ease-out);
}

@media (hover: hover) {
  .mp-servings__type:hover {
    background: var(--sp-surface);
  }
}

.mp-servings__type:focus-visible,
.mp-servings__btn:focus-visible {
  outline: none;
  box-shadow: var(--sp-focus-ring);
}

.mp-servings__input {
  width: 4.2em;
  height: 26px;
  padding: 0 6px;
  border: 0;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  box-shadow: 0 0 0 2px var(--sp-primary);
  color: var(--sp-ink);
  font: inherit;
  font-weight: 800;
  text-align: center;
  outline: none;
  animation: sp-pop-in var(--sp-dur) var(--sp-ease-out);
}

.mp-servings--large .mp-servings__input {
  height: 36px;
  width: 5em;
}

.mp-servings__num {
  display: inline-block;
  min-width: 0.7em;
  text-align: center;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  animation: mp-tick var(--sp-dur-slow) var(--sp-ease-pop);
}

.mp-servings__unit {
  color: var(--sp-ink-muted);
  font-weight: 600;
  font-size: 0.8125rem;
}

.mp-servings--large {
  font-size: 1rem;
  padding: 4px;
}

.mp-servings--large .mp-servings__btn {
  width: 36px;
  height: 36px;
}

.mp-servings--large .mp-servings__btn::before {
  inset: -4px;
}

.mp-servings--large .mp-servings__unit {
  font-size: 0.9375rem;
}

@keyframes mp-tick {
  0% {
    opacity: 0;
    transform: translateY(-55%) scale(0.8);
  }
  60% {
    opacity: 1;
    transform: translateY(6%) scale(1.12);
  }
  100% {
    transform: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .mp-servings__type {
    display: inline-flex;
    align-items: baseline;
    gap: 3px;
    padding: 3px 6px;
    border: 0;
    border-radius: var(--sp-radius-pill);
    background: transparent;
    color: inherit;
    font: inherit;
    cursor: text;
    text-decoration: underline dotted color-mix(in srgb, currentColor 35%, transparent);
    text-underline-offset: 4px;
    transition: background-color var(--sp-dur-fast) var(--sp-ease-out);
  }

  @media (hover: hover) {
    .mp-servings__type:hover {
      background: var(--sp-surface);
    }
  }

  .mp-servings__type:focus-visible,
  .mp-servings__btn:focus-visible {
    outline: none;
    box-shadow: var(--sp-focus-ring);
  }

  .mp-servings__input {
    width: 4.2em;
    height: 26px;
    padding: 0 6px;
    border: 0;
    border-radius: var(--sp-radius-pill);
    background: var(--sp-surface);
    box-shadow: 0 0 0 2px var(--sp-primary);
    color: var(--sp-ink);
    font: inherit;
    font-weight: 800;
    text-align: center;
    outline: none;
    animation: sp-pop-in var(--sp-dur) var(--sp-ease-out);
  }

  .mp-servings--large .mp-servings__input {
    height: 36px;
    width: 5em;
  }

  .mp-servings__num {
    animation: sp-fade-in var(--sp-dur) var(--sp-ease-out);
  }
}
</style>
