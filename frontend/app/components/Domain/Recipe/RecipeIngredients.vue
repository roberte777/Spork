<template>
  <div
    v-if="value && value.length > 0"
    class="rp-ings"
    :class="{ 'rp-ings--cook': isCookMode }"
  >
    <header
      v-if="!isCookMode"
      class="rp-ings__head"
    >
      <div class="rp-ings__titles">
        <span class="sp-eyebrow rp-ings__eyebrow">{{ $t("recipe-page.you-will-need") }}</span>
        <h2 class="rp-ings__title">
          {{ $t("recipe.ingredients") }}
        </h2>
      </div>
      <AppButtonCopy
        :copy-text="ingredientCopyText"
        :icon="false"
        btn-class="rp-ings__copy"
        :title="$t('recipe-page.copy-ingredients')"
      />
    </header>
    <slot name="controls" />

    <div
      ref="listEl"
      class="rp-ings__sections"
    >
      <section
        v-for="section in sections"
        :key="section.key"
        class="rp-ings__section"
      >
        <h3
          v-if="section.title"
          class="rp-ings__section-title"
        >
          {{ section.title }}
        </h3>
        <ul class="rp-ings__list">
          <li
            v-for="{ ingredient, index } in section.items"
            :key="'ingredient' + index"
            class="rp-ing ingredient-list-item"
            :class="{ 'rp-ing--checked': isChecked(index) }"
            @click="onRowClick($event, index)"
          >
            <RecipePageCheckbox
              :model-value="isChecked(index)"
              :label="ingredientLabel(ingredient)"
              :large="isCookMode"
              class="rp-ing__check"
              @update:model-value="setChecked(index, $event)"
            />
            <div
              :ref="el => setTextEl(index, el)"
              class="rp-ing__text"
            >
              <RecipeIngredientListItem
                :ingredient="ingredient"
                :scale="scale"
                show-substitutions
              />
              <svg
                v-if="isChecked(index) && strikes[index]"
                class="rp-ing__strike"
                :class="{ 'rp-ing__strike--draw': drawing[index] }"
                :width="strikes[index].width"
                :height="strikes[index].height"
                :viewBox="`0 0 ${strikes[index].width} ${strikes[index].height}`"
                aria-hidden="true"
                focusable="false"
              >
                <path
                  v-for="(d, line) in strikes[index].paths"
                  :key="line"
                  :d="d"
                  pathLength="1"
                  :style="{ '--line': line }"
                />
              </svg>
            </div>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import RecipeIngredientListItem from "./RecipeIngredientListItem.vue";
import { useResizeObserver, useSessionStorage } from "@vueuse/core";
import type { ComponentPublicInstance } from "vue";
import RecipePageCheckbox from "./RecipePage/RecipePageParts/RecipePageCheckbox.vue";
import { useIngredientTextParser } from "~/composables/recipes";
import { stripCheckboxGlyphs } from "~/lib/recipe/ingredient-text";
import type { RecipeIngredient } from "~/lib/api/types/recipe";

interface Props {
  value?: RecipeIngredient[];
  scale?: number;
  isCookMode?: boolean;
  storageKey?: string;
}
const props = withDefaults(defineProps<Props>(), {
  value: () => [],
  scale: 1,
  isCookMode: false,
  storageKey: undefined,
});

const { parseIngredientText } = useIngredientTextParser();

function validateTitle(title?: string | null) {
  return !(title === undefined || title === "" || title === null);
}

function ingredientLabel(ingredient: RecipeIngredient) {
  return stripCheckboxGlyphs(parseIngredientText(ingredient, props.scale, false));
}

const transientChecked = ref<Record<string, boolean>>({});
const sessionChecked = props.storageKey
  ? useSessionStorage<Record<string, boolean>>(props.storageKey, {})
  : null;

/** Ingredients grouped under their section titles ("For the sauce"), keeping each one's index */
const sections = computed(() => {
  const out: { key: string; title: string; items: { ingredient: RecipeIngredient; index: number }[] }[] = [];
  props.value.forEach((ingredient, index) => {
    if (validateTitle(ingredient.title) || out.length === 0) {
      out.push({ key: `section-${index}`, title: ingredient.title || "", items: [] });
    }
    out[out.length - 1]!.items.push({ ingredient, index });
  });
  return out;
});

const ingredientCopyText = computed(() => {
  const components: string[] = [];
  props.value.forEach((ingredient) => {
    if (ingredient.title) {
      if (components.length) {
        components.push("");
      }

      components.push(`[${ingredient.title}]`);
    }

    components.push(ingredientLabel(ingredient));
  });

  return components.join("\n");
});

function toggleChecked(index: number) {
  setChecked(index, !isChecked(index));
}

/** A tap anywhere on the row ticks it, except on a link or button inside it */
function onRowClick(event: MouseEvent, index: number) {
  const target = event.target as HTMLElement | null;
  if (target?.closest("a, button, input, [role='button'], .v-overlay")) {
    return;
  }
  toggleChecked(index);
}

function checkedState() {
  return sessionChecked?.value ?? transientChecked.value;
}

function checkedKey(index: number) {
  const referenceId = props.value[index]?.referenceId;
  return referenceId ? `ref:${referenceId}` : `idx:${index}`;
}

function isChecked(index: number) {
  return !!checkedState()[checkedKey(index)];
}

function setChecked(index: number, value: boolean) {
  const state = checkedState();
  state[checkedKey(index)] = value;

  if (sessionChecked) {
    sessionChecked.value = { ...state };
  }
  else {
    transientChecked.value = { ...state };
  }

  if (value) {
    drawStrike(index);
  }
}

// ===============================================================
// The hand-drawn strike-through. Text can wrap, so each line of the ingredient gets its own
// wobbly stroke, measured from the rendered text.

interface Strike { width: number; height: number; paths: string[] }

const listEl = ref<HTMLElement | null>(null);
const textEls = new Map<number, HTMLElement>();
const strikes = ref<Record<number, Strike>>({});
/** Rows whose strike should draw itself in (just ticked) rather than appear already drawn */
const drawing = ref<Record<number, boolean>>({});

function setTextEl(index: number, el: Element | ComponentPublicInstance | null) {
  if (el instanceof HTMLElement) {
    textEls.set(index, el);
  }
  else {
    textEls.delete(index);
  }
}

// Small, repeatable wobble so a row's line looks the same every time it's drawn
function jitter(seed: number) {
  const x = Math.sin(seed * 12.9898) * 43758.5453;
  return x - Math.floor(x) - 0.5;
}

function wobblyLine(x1: number, x2: number, y: number, seed: number) {
  const start = x1 - 3;
  const length = x2 - x1 + 6;
  const segments = Math.max(2, Math.round(length / 56));
  const step = length / segments;
  let d = `M${start.toFixed(1)} ${(y + jitter(seed) * 1.6).toFixed(1)}`;
  for (let k = 1; k <= segments; k++) {
    const x = start + step * k;
    const bend = (k % 2 ? -1 : 1) * (1.6 + jitter(seed + k) * 1.2);
    d += ` Q${(x - step / 2).toFixed(1)} ${(y + bend).toFixed(1)} ${x.toFixed(1)} ${(y + jitter(seed + k * 7) * 1.4).toFixed(1)}`;
  }
  return d;
}

function measureStrike(index: number): Strike | null {
  const el = textEls.get(index);
  const content = el?.querySelector(".ingredient-item") ?? el;
  if (!el || !content) {
    return null;
  }

  const box = el.getBoundingClientRect();
  // Measure the text itself, not the boxes around it (a note is a full-width block)
  const rects: DOMRect[] = [];
  const range = document.createRange();
  if (typeof range.getClientRects !== "function") {
    return null;
  }
  const walker = document.createTreeWalker(content, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!node.textContent?.trim()) {
      continue;
    }
    range.selectNodeContents(node);
    rects.push(...Array.from(range.getClientRects()).filter(r => r.width > 1 && r.height > 4));
  }
  range.detach();

  // Merge the text's boxes into lines by their vertical middle
  const lines: { left: number; right: number; top: number; bottom: number }[] = [];
  for (const r of rects) {
    const middle = (r.top + r.bottom) / 2;
    const line = lines.find(l => middle > l.top && middle < l.bottom);
    if (line) {
      line.left = Math.min(line.left, r.left);
      line.right = Math.max(line.right, r.right);
    }
    else {
      lines.push({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
    }
  }

  const paths = lines.map((line, i) => wobblyLine(
    line.left - box.left,
    line.right - box.left,
    (line.top + line.bottom) / 2 - box.top + 1,
    index * 5 + i,
  ));

  return { width: Math.ceil(box.width), height: Math.ceil(box.height), paths };
}

function measureChecked() {
  const next: Record<number, Strike> = {};
  props.value.forEach((_, index) => {
    if (isChecked(index)) {
      const strike = measureStrike(index);
      if (strike) {
        next[index] = strike;
      }
    }
  });
  strikes.value = next;
}

function drawStrike(index: number) {
  drawing.value = { ...drawing.value, [index]: true };
  nextTick(() => {
    const strike = measureStrike(index);
    if (strike) {
      strikes.value = { ...strikes.value, [index]: strike };
    }
  });
}

onMounted(() => {
  nextTick(measureChecked);
  // Web fonts change line widths once they arrive
  document.fonts?.ready.then(() => measureChecked());
});

useResizeObserver(listEl, () => measureChecked());
watch(() => [props.value, props.scale], () => nextTick(measureChecked), { deep: true });
</script>

<style scoped>
.rp-ings__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.rp-ings__titles {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
}

.rp-ings__eyebrow {
  font-size: 1.3rem;
}

.rp-ings__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.75rem;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.rp-ings__head :deep(.rp-ings__copy) {
  flex: none;
  height: 38px;
  padding: 0 14px;
  background: var(--sp-foam);
  color: var(--sp-ink);
  font-size: 0.875rem;
  box-shadow: none;
}

.rp-ings__head :deep(.rp-ings__copy .v-icon) {
  margin-inline-end: 6px;
  font-size: 18px;
}

.rp-ings__section + .rp-ings__section {
  margin-top: 14px;
}

.rp-ings__section-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 8px 0 4px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
  line-height: 1.25;
  letter-spacing: -0.01em;
  color: var(--sp-ink);
}

.rp-ings__section-title::after {
  content: "";
  flex: 1;
  border-top: 2px dashed var(--sp-line);
  transform: translateY(2px);
}

.rp-ings__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.rp-ing {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  min-height: 48px;
  padding: 11px 4px 11px 2px;
  border-bottom: 1px dashed var(--sp-line);
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.rp-ings__list > .rp-ing:last-child {
  border-bottom: 0;
}

.rp-ing__check {
  margin-top: 1px;
}

.rp-ing__text {
  position: relative;
  flex: 1;
  min-width: 0;
  font-size: 1.0625rem;
}

.rp-ing__text :deep(.ingredient-item) {
  font-size: inherit;
  line-height: 1.5;
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

/* Amount first and a touch heavier, then the food, then any note in a quieter voice */
.rp-ing__text :deep(.ingredient-item__qty),
.rp-ing__text :deep(.ingredient-item__unit) {
  font-weight: 800;
}

.rp-ing__text :deep(.ingredient-item__name) {
  font-weight: 600;
}

.rp-ing__text :deep(.ingredient-item__name--plain) {
  font-weight: 500;
}

.rp-ing__text :deep(.ingredient-item__note) {
  margin-top: 1px;
  font-size: 0.9em;
  font-weight: 500;
  line-height: 1.45;
  color: var(--sp-ink-muted);
  opacity: 1;
}

/* Ticked: the text fades back and a wobbly line is drawn through it */
.rp-ing--checked .rp-ing__text :deep(.ingredient-item) {
  opacity: 0.5;
}

.rp-ing__strike {
  position: absolute;
  inset: 0 auto auto 0;
  overflow: visible;
  pointer-events: none;
}

.rp-ing__strike path {
  fill: none;
  stroke: var(--sp-secondary);
  stroke-width: 2.2;
  stroke-linecap: round;
}

.rp-ing__strike--draw path {
  stroke-dasharray: 1;
  animation: sp-draw 380ms var(--sp-ease-out) both;
  animation-delay: calc(140ms + var(--line, 0) * 160ms);
}

@media (hover: hover) {
  .rp-ing:hover .rp-ing__text :deep(.ingredient-item) {
    color: var(--sp-ink);
  }
}

/* Cook mode: bigger text and boxes, read from arm's length */
.rp-ings--cook .rp-ing {
  min-height: 56px;
  gap: 16px;
  padding-block: 13px;
}

.rp-ings--cook .rp-ing__text {
  font-size: 1.25rem;
}

.rp-ings--cook .rp-ing__check {
  margin-top: 0;
}

@media (max-width: 599.98px) {
  .rp-ing__text {
    font-size: 1.03rem;
  }

  .rp-ings--cook .rp-ing__text {
    font-size: 1.15rem;
  }
}
</style>

<style>
/* Ticked rows never reach paper: the print view lists the ingredients on its own */
@media print {
  .rp-ing__strike {
    display: none;
  }
}
</style>
